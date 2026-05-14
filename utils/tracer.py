import json
from pathlib import Path

from utils.config_loader import ConfigLoader
from utils.svg_utils import normalize_message_content


def serialize_messages_for_trace(messages):
    trace = []
    for msg in messages:
        msg_type = type(msg).__name__
        entry = {"role": msg_type}
        if msg_type == "HumanMessage":
            entry["content"] = normalize_message_content(msg)
        elif msg_type == "AIMessage":
            content = normalize_message_content(msg)
            entry["content"] = "[SVG output]" if "<svg" in content.lower() else content
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                entry["tool_calls"] = [{"name": tc["name"], "args": tc["args"]} for tc in msg.tool_calls]
        elif msg_type == "ToolMessage":
            entry["tool_name"] = getattr(msg, "name", None)
            entry["status"] = getattr(msg, "status", "ok")
            entry["content"] = normalize_message_content(msg)
        trace.append(entry)
    return trace


def extract_metrics_from_messages(messages, elapsed_seconds):
    input_tokens = 0
    output_tokens = 0
    tool_calls_by_name = {}
    for msg in messages:
        if type(msg).__name__ != 'AIMessage':
            continue
        usage = getattr(msg, 'usage_metadata', None)
        if usage:
            if isinstance(usage, dict):
                input_tokens += usage.get('input_tokens', 0)
                output_tokens += usage.get('output_tokens', 0)
            else:
                input_tokens += getattr(usage, 'input_tokens', 0)
                output_tokens += getattr(usage, 'output_tokens', 0)
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            for tc in msg.tool_calls:
                name = tc.get('name', 'unknown')
                tool_calls_by_name[name] = tool_calls_by_name.get(name, 0) + 1
    return {
        "time_seconds": round(elapsed_seconds, 1),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "tool_calls": tool_calls_by_name,
        "total_tool_calls": sum(tool_calls_by_name.values()),
    }


def build_trace_step(node_name, node_state, timestamp):
    step = {"node": node_name, "timestamp": timestamp}

    if node_name == "plan":
        step["output"] = {
            "tasks": node_state.get("visualization_tasks", []),
            "plan_description": node_state.get("plan_description", ""),
        }

    elif node_name == "execute_subagent":
        meta = node_state.get("subagent_metadata", {})
        for task_id, info in meta.items():
            step["task_id"] = task_id
            step["output"] = {
                "status": info.get("status", "unknown"),
                "metrics": info.get("metrics", {}),
                "sources": info.get("sources", []),
                "conversation": info.get("conversation", []),
            }

    elif node_name == "synthesize":
        step["output"] = {
            "image_model": ConfigLoader().get("agents", "synthesizer", "image_model", default="gpt-image-1.5"),
            "num_candidates": len(node_state.get("candidate_paths", [])),
            "candidate_paths": node_state.get("candidate_paths", []),
            "synthesizer_usage": node_state.get("synthesizer_usage", {}),
        }

    elif node_name == "evaluate_candidates":
        step["output"] = {
            "evaluations": node_state.get("evaluations", []),
            "judge_usage": node_state.get("judge_usage", {}),
        }

    elif node_name == "select_best":
        judgment = node_state.get("judgment", {})
        step["output"] = {
            "best_indices": judgment.get("best_indices", []),
            "best_score": judgment.get("best_score", {}),
            "final_image_path": node_state.get("final_image_path"),
        }

    return step


def write_trace(trace, output_dir):
    path = Path(output_dir) / "trace.json"
    with open(path, 'w') as f:
        json.dump(trace, f, indent=2, default=str)
