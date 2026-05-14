import os
import time
from pathlib import Path

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from utils.config_loader import ConfigLoader
from utils.llm_factory import create_llm
from utils.prompt_loader import load_prompt
from utils.sources import extract_sources_from_messages
from utils.svg_utils import convert_svg_to_png, get_svg_from_last_ai_message, resolve_matplotlib_refs
from utils.tracer import extract_metrics_from_messages, serialize_messages_for_trace
from tools.analyze_svg_with_vision import analyze_svg_with_vision
from tools.execute_matplotlib_code import execute_matplotlib_code
from tools.get_icons_from_iconify_api import get_icons_from_iconify_api
from tools.search_for_dataset import search_for_dataset
from tools.search_web_for_factual_grounding import search_web_for_factual_grounding

TOOLS = [
    search_web_for_factual_grounding,
    search_for_dataset,
    execute_matplotlib_code,
    get_icons_from_iconify_api,
    analyze_svg_with_vision,
]


def execute(state):
    os.environ['INFOGRAPHIC_OUTPUT_DIR'] = state["output_dir"]
    config = ConfigLoader()
    task = state["task"]
    task_id = task["id"]

    try:
        max_iterations = config.get("agents", "subagent", "max_iterations", default=10)
        llm = create_llm("subagent", max_tokens=config.get("agents", "subagent", "max_tokens", default=16000))
        agent = create_agent(model=llm, tools=TOOLS)
        prompt = load_prompt("subagent/main.jinja", task=task, query=state["query"])
        recursion_limit = max_iterations * 2 + 1

        print(f"  [{task_id}] starting: {task.get('description', '')[:80]}", flush=True)
        start = time.time()
        messages = _invoke_agent(agent, [HumanMessage(content=prompt)], recursion_limit, task_id)
        elapsed = time.time() - start
        print(f"  [{task_id}] done in {elapsed:.0f}s", flush=True)

        svg_content = get_svg_from_last_ai_message(messages) or ""
        if svg_content:
            _save_svg(svg_content, state["output_dir"], task_id)

        return {
            "subagent_results": {task_id: svg_content},
            "subagent_metadata": {
                task_id: {
                    "status": "success" if svg_content else "failed",
                    "sources": extract_sources_from_messages(messages),
                    "metrics": extract_metrics_from_messages(messages, elapsed),
                    "conversation": serialize_messages_for_trace(messages),
                }
            },
        }
    except Exception as e:
        print(f"  Task {task_id} failed: {e}")
        return {
            "subagent_results": {task_id: ""},
            "subagent_metadata": {
                task_id: {"status": "failed", "error": str(e), "sources": [], "metrics": {}},
            },
        }


def _save_svg(svg_content, output_dir, task_id):
    svg_content = resolve_matplotlib_refs(svg_content)
    svg_path = Path(output_dir) / "elements" / "svg" / f"{task_id}.svg"
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(svg_content)
    png_path = Path(output_dir) / "elements" / "png" / f"{task_id}.png"
    png_path.parent.mkdir(parents=True, exist_ok=True)
    convert_svg_to_png(svg_content, str(png_path))


def _invoke_agent(agent, messages, recursion_limit, task_id="?"):
    all_messages = list(messages)
    step = 0
    for chunk in agent.stream({"messages": messages}, config={"recursion_limit": recursion_limit}):
        for _, node_state in chunk.items():
            step += 1
            new_msgs = node_state.get("messages", [])
            all_messages.extend(new_msgs)
            for msg in new_msgs:
                msg_type = type(msg).__name__
                if msg_type == 'AIMessage' and hasattr(msg, 'tool_calls') and msg.tool_calls:
                    print(f"  [{task_id}] step {step}: calling {', '.join(tc['name'] for tc in msg.tool_calls)}", flush=True)
                elif msg_type == 'ToolMessage':
                    status = "ok" if msg.status != "error" else "ERROR"
                    print(f"  [{task_id}] step {step}: tool result ({status}): {str(msg.content)[:80].replace(chr(10), ' ')}...", flush=True)
                elif msg_type == 'AIMessage' and msg.content:
                    content_len = len(str(msg.content))
                    has_svg = '<svg' in str(msg.content).lower()
                    print(f"  [{task_id}] step {step}: response ({content_len} chars{', has SVG' if has_svg else ''})", flush=True)
    return all_messages
