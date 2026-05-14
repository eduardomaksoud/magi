import os
import json
import time
import argparse

from pathlib import Path
from utils.config_loader import ConfigLoader
from utils.tracer import build_trace_step, write_trace
from utils.sources import generate_sources_file
from graphs.workflow import create_infographic_workflow
from graphs.state import create_initial_state, validate_state, merge_dicts


def setup_langsmith(config: ConfigLoader):
    if config.get("langsmith", "tracing"):
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = config.get("langsmith", "endpoint")
        os.environ["LANGCHAIN_API_KEY"] = config.get("langsmith", "api_key")
        os.environ["LANGCHAIN_PROJECT"] = config.get("langsmith", "project")


def apply_suite(config: ConfigLoader, suite_name: str):
    suites = config.get("suites", default={})
    if not suites:
        raise ValueError("No suites configured. Add [suites.*] sections to config.toml")

    if suite_name is None:
        suite_name = next(iter(suites))

    suite_config = suites.get(suite_name)
    if not suite_config:
        raise ValueError(f"Suite '{suite_name}' not found. Available: {', '.join(suites.keys())}")

    for role in ["orchestrator", "subagent", "vision", "judge"]:
        role_config = suite_config.get(role, {})
        if "provider" in role_config:
            ConfigLoader.set_override("agents", role, "provider", value=role_config["provider"])
        if "model" in role_config:
            ConfigLoader.set_override("agents", role, "model", value=role_config["model"])

    synth_config = suite_config.get("synthesizer", {})
    if "image_model" in synth_config:
        ConfigLoader.set_override("agents", "synthesizer", "image_model", value=synth_config["image_model"])

    return suite_name


def _print_progress(node_name, node_state):
    if node_name == "plan":
        tasks = node_state.get("visualization_tasks", [])
        print(f"Planned {len(tasks)} visualization elements:", flush=True)
        for t in tasks:
            print(f"  - {t['id']}: {t.get('description', '')[:100]}", flush=True)

    elif node_name == "execute_subagent":
        for tid, info in node_state.get("subagent_metadata", {}).items():
            m = info.get("metrics", {})
            print(
                f"  Element '{tid}': {info.get('status', 'unknown')} | "
                f"{m.get('time_seconds', '?')}s | {m.get('total_tokens', 0):,} tokens | "
                f"{m.get('total_tool_calls', 0)} tool calls | {len(info.get('sources', []))} sources",
                flush=True,
            )

    elif node_name == "synthesize":
        print(f"Synthesized {len(node_state.get('candidate_paths', []))} candidate infographics", flush=True)

    elif node_name == "evaluate_candidates":
        for ev in node_state.get("evaluations", []):
            score = ev.get("score", {})
            print(f"  Candidate {ev.get('index', 0) + 1}: {score.get('total_score', '?')}/20 - {score.get('reasoning', '')[:80]}", flush=True)

    elif node_name == "select_best":
        judgment = node_state.get("judgment", {})
        best = judgment.get("best_indices", [])
        print(f"Selected candidate(s): {[i+1 for i in best]} (score: {judgment.get('best_score', {}).get('total_score', '?')}/20)", flush=True)


def _write_metrics(accumulated, output_dir):
    all_metadata = accumulated.get("subagent_metadata", {})
    if not all_metadata:
        return

    metrics_data = {}
    total_tokens = 0
    total_time = 0.0
    for tid, info in all_metadata.items():
        m = info.get("metrics", {})
        metrics_data[tid] = m
        total_tokens += m.get("total_tokens", 0)
        total_time = max(total_time, m.get("time_seconds", 0))

    synth_usage = accumulated.get("synthesizer_usage")
    judge_usage = accumulated.get("judge_usage")
    if synth_usage or judge_usage:
        metrics_data["_synthesis"] = {
            "synthesizer_usage": synth_usage or {},
            "judge_usage": judge_usage or {},
        }

    metrics_data["_totals"] = {
        "total_tokens": total_tokens,
        "wall_time_seconds": round(total_time, 1),
        "num_elements": len(all_metadata),
    }

    with open(Path(output_dir) / "metrics.json", 'w') as f:
        json.dump(metrics_data, f, indent=2)

    print(f"\nMetrics: {total_tokens:,} tokens | {total_time:.0f}s wall time | {len(all_metadata)} elements")


def run_pipeline(query: str, output_dir: str, suite_name: str = None) -> dict:
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    graph = create_infographic_workflow()
    initial_state = create_initial_state(query, output_dir)

    is_valid, errors = validate_state(initial_state)
    if not is_valid:
        raise ValueError(f"Invalid initial state: {', '.join(errors)}")

    pipeline_start = time.time()
    trace = {
        "pipeline": {"query": query, "suite": suite_name, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
        "steps": [],
    }

    accumulated = {}
    try:
        for step in graph.stream(initial_state):
            for node_name, node_state in step.items():
                timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                for key, value in node_state.items():
                    if key in accumulated and isinstance(accumulated[key], dict) and isinstance(value, dict):
                        accumulated[key] = merge_dicts(accumulated[key], value)
                    else:
                        accumulated[key] = value
                trace["steps"].append(build_trace_step(node_name, node_state, timestamp))
                _print_progress(node_name, node_state)

        final_path = accumulated.get("final_image_path")
        if final_path:
            print(f"Infographic saved to: {final_path}")
            print(f"Sources: {output_dir}/sources.md")
            print(f"Metrics: {output_dir}/metrics.json")
            print(f"Trace: {output_dir}/trace.json")
        else:
            print("\nFailed to generate infographic")
    finally:
        trace["pipeline"]["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        trace["pipeline"]["total_elapsed_seconds"] = round(time.time() - pipeline_start, 1)
        write_trace(trace, output_dir)
        generate_sources_file(accumulated, Path(output_dir))
        _write_metrics(accumulated, output_dir)

    return accumulated


def main():
    parser = argparse.ArgumentParser(description="Run the MAGI infographic pipeline")
    parser.add_argument("--suite", type=str, default=None,
                        help="Provider suite to use (e.g., 'anthropic', 'openai', 'google'). Defaults to first suite in config.")
    parser.add_argument("query", nargs="*", help="Infographic topic")
    args = parser.parse_args()

    try:
        config = ConfigLoader()
        config.config
    except (FileNotFoundError, ValueError) as e:
        print(f"Configuration error: {e}")
        return

    setup_langsmith(config)

    try:
        suite_name = apply_suite(config, args.suite)
        print(f"Using suite: {suite_name}")
    except ValueError as e:
        print(f"Suite error: {e}")
        return

    query = " ".join(args.query) if args.query else input("Enter infographic topic: ")
    if not query.strip():
        print("Please provide a topic for the infographic.")
        return

    safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
    output_dir = f"outputs/{suite_name}/{safe_query[:50].replace(' ', '_')}"

    try:
        run_pipeline(query, output_dir, suite_name)
    except Exception as e:
        print(f"\nError during execution: {e}")
        import traceback
        traceback.print_exc()
    finally:
        ConfigLoader.clear_overrides()


if __name__ == "__main__":
    main()
