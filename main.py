"""Main entry point for the LangGraph multi-agent infographic system."""

import os
from pathlib import Path
from utils.config_loader import ConfigLoader
from graphs.workflow import create_infographic_workflow
from agents.state import InfographicState
import sys


def setup_langsmith(config: ConfigLoader):
    if config.get("langsmith", "tracing"):
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = config.get("langsmith", "endpoint")
        os.environ["LANGCHAIN_API_KEY"] = config.get("langsmith", "api_key")
        os.environ["LANGCHAIN_PROJECT"] = config.get("langsmith", "project")
        print("✅ LangSmith tracing enabled")


def create_output_directories():
    directories = [
        "outputs/svg_drafts",
        "outputs/subagent_svgs",
        "outputs/final",
        "data"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)


def main():
    try:
        config = ConfigLoader()
        config.get_api_key()
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Configuration Error: {e}")
        print("\nPlease ensure config.toml exists with all required API keys.")
        return
    
    setup_langsmith(config)
    create_output_directories()
    
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("Enter infographic topic: ")
    
    if not query.strip():
        print("❌ Please provide a topic for the infographic.")
        return
    
    print(f"\n🚀 Creating infographic for: {query}")
    print("This may take a few minutes...\n")
    
    graph = create_infographic_workflow()
    
    initial_state: InfographicState = {
        "query": query,
        "style_specification": None,
        "svg_draft": None,
        "visualization_tasks": None,
        "subagent_results": None,
        "subagent_metadata": None,
        "refinement_round": 0,
        "refinement_feedback": None,
        "needs_refinement": False,
        "style_guidelines": None,
        "cross_element_feedback": None,
        "sources": [],
        "visual_consistency_scores": None,
        "svg_viability_score": {},
        "svg_viability_issues": [],
        "needs_svg_simplification": False,
        "quality_score": None,
        "quality_warnings": None,
        "final_quality_verdict": None,
        "final_quality_issues": None,
        "gpt5_prompt": None,
        "final_image_path": None
    }
    
    try:
        for step in graph.stream(initial_state):
            for node_name, node_state in step.items():
                if node_name == "style_interpreter":
                    pass
                elif node_name == "create_base_svg":
                    pass
                elif node_name == "orchestrator_plan":
                    task_count = len(node_state.get("visualization_tasks", []))
                    print(f"✓ Planned {task_count} visualization elements")
                elif node_name == "execute_subagent":
                    print("  - Executing subagent task...")
                elif node_name == "orchestrator_review":
                    print("✓ Review complete")
                elif node_name == "create_gpt5_prompt":
                    pass
                elif node_name == "gpt5_generate":
                    pass
                elif node_name == "evaluate_final":
                    pass
                elif node_name == "quality_check":
                    pass
        
        last_node = list(step.keys())[0] if step else None
        final_path = step.get(last_node, {}).get("final_image_path") if last_node else None
        
        if final_path:
            print(f"\n✅ Infographic saved to: {final_path}")
        else:
            print("\n❌ Failed to generate infographic")
            
    except Exception as e:
        print(f"\n❌ Error during execution: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
