"""Main entry point for the LangGraph multi-agent infographic system."""

import os
from pathlib import Path
from utils.config_loader import ConfigLoader
from graphs.workflow import create_infographic_workflow
from agents.state import InfographicState
import sys


def create_output_directories():
    directories = [
        "outputs/base_images",
        "outputs/svg_drafts",
        "outputs/subagent_svgs",
        "outputs/final",
        "data"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)


def setup_langsmith(config: ConfigLoader):
    if config.get("langsmith", "tracing", default=False):
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = config.get("langsmith", "endpoint", default="https://api.smith.langchain.com")
        os.environ["LANGCHAIN_API_KEY"] = config.get("langsmith", "api_key", default="")
        os.environ["LANGCHAIN_PROJECT"] = config.get("langsmith", "project", default="infographic-multi-agent")
        print("✅ LangSmith tracing enabled")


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
        "base_image_path": None,
        "svg_draft": None,
        "visualization_tasks": None,
        "subagent_results": None,
        "refinement_round": 0,
        "refinement_feedback": None,
        "needs_refinement": False,
        "final_svg": None,
        "final_svg_path": None,
        "visual_consistency_scores": None,
        "style_guidelines": None,
        "cross_element_feedback": None,
        "sources": [],
        "quality_score": None,
        "quality_warnings": None,
        "svg_viability_score": {},
        "svg_viability_issues": [],
        "needs_svg_simplification": False,
        "final_quality_verdict": None,
        "final_quality_issues": None
    }
    
    try:
        for step in graph.stream(initial_state):
            for node_name, node_state in step.items():
                if node_name == "generate_base_image":
                    print("✓ Generated base template")
                elif node_name == "evaluate_png":
                    pass  # PNG evaluation prints its own output
                elif node_name == "png_to_svg":
                    print("✓ Converted to SVG draft")
                elif node_name == "orchestrator_plan":
                    task_count = len(node_state.get("visualization_tasks", []))
                    print(f"✓ Planned {task_count} visualization elements")
                elif node_name == "execute_subagent":
                    print("  - Executing subagent task...")
                elif node_name == "orchestrator_compose":
                    print("✓ Composing final infographic")
                elif node_name == "quality_check":
                    pass
        
        last_node = list(step.keys())[0] if step else None
        final_path = step.get(last_node, {}).get("final_svg_path") if last_node else None
        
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

