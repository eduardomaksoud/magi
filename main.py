import os
import sys

from pathlib import Path
from utils.config_loader import ConfigLoader
from graphs.workflow import create_infographic_workflow
from graphs.state import create_initial_state, validate_state

def setup_langsmith(config: ConfigLoader):
    if config.get("langsmith", "tracing"):
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = config.get("langsmith", "endpoint")
        os.environ["LANGCHAIN_API_KEY"] = config.get("langsmith", "api_key")
        os.environ["LANGCHAIN_PROJECT"] = config.get("langsmith", "project")
        
def create_output_directories(query: str):
    safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
    query_dir = f"outputs/{safe_query[:50].replace(' ', '_')}"
    
    directories = [
        f"{query_dir}/elements",
        "data"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    return query_dir

def main():
    try:
        config = ConfigLoader()
        config.config
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Configuration error: {e}")
        return
    
    setup_langsmith(config)
    
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("Enter infographic topic: ")
    
    if not query.strip():
        print("❌ Please provide a topic for the infographic.")
        return
    
    query_dir = create_output_directories(query)
    graph = create_infographic_workflow()
    initial_state = create_initial_state(query, query_dir)

    is_valid, errors = validate_state(initial_state)
    if not is_valid:
        print(f"❌ Invalid initial state: {', '.join(errors)}")
        return
    
    try:
        for step in graph.stream(initial_state):
            for node_name, node_state in step.items():
                if node_name == "plan":
                    task_count = len(node_state.get("visualization_tasks", []))
                    print(f"✓ Planned {task_count} visualization elements")
                elif node_name == "execute_subagent":
                    print("  - Executing subagent task...")
                elif node_name == "synthesize":
                    print("🎨 Synthesizing infographic variations...")
                elif node_name == "judge":
                    print("⚖️  Evaluating candidates with LLM judge...")
        
        last_node = list(step.keys())[0] if step else None
        final_path = step.get(last_node, {}).get("final_image_path") if last_node else None
        
        if final_path:
            print(f"\n✅ Infographic saved to: {final_path}")
            
            ref_path = f"{query_dir}/references.md"
            if Path(ref_path).exists():
                print(f"📚 References: {ref_path}")
        else:
            print("\n❌ Failed to generate infographic")
            
    except Exception as e:
        print(f"\n❌ Error during execution: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
