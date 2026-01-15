from pathlib import Path
from datetime import datetime
from tools.search_web_for_factual_grounding import get_collected_sources, clear_collected_sources


def collect_sources(state):
    output_dir = state.get("output_dir", "outputs/current")
    output_path = Path(output_dir)
    
    generate_sources_file(state, output_path)
    
    return state


def generate_sources_file(state: dict, output_path: Path):
    query = state.get("query", "")
    all_sources = get_collected_sources()
    
    sources_content = [
        f"# Sources for Infographic: {query}",
        f"\nGenerated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n",
        "---\n"
    ]
    
    if not all_sources:
        sources_content.append("No web sources were used.\n")
    else:
        # Group sources by task_id
        sources_by_task = {}
        for source in all_sources:
            task_id = source.get("task_id", "unknown")
            if task_id not in sources_by_task:
                sources_by_task[task_id] = []
            sources_by_task[task_id].append(source)
        
        # If sources are grouped by task, show them that way
        if len(sources_by_task) > 1 or (len(sources_by_task) == 1 and list(sources_by_task.keys())[0] != "unknown"):
            sources_content.append("## Sources by Element\n")
            for task_id, sources in sources_by_task.items():
                if task_id and task_id != "unknown":
                    sources_content.append(f"### {task_id}\n")
                else:
                    sources_content.append(f"### General Sources\n")
                
                for idx, source in enumerate(sources, 1):
                    title = source.get("title", "Untitled")
                    url = source.get("source_url", "")
                    content = source.get("content", "")
                    sources_content.append(f"{idx}. **{title}**")
                    sources_content.append(f"   - URL: {url}")
                    if content:
                        sources_content.append(f"   - Content: {content[:200]}...")
                    sources_content.append("")
        else:
            # Fallback to flat list if no task attribution
            sources_content.append("## Web Sources\n")
            for idx, source in enumerate(all_sources, 1):
                title = source.get("title", "Untitled")
                url = source.get("source_url", "")
                content = source.get("content", "")
                sources_content.append(f"{idx}. **{title}**")
                sources_content.append(f"   - URL: {url}")
                if content:
                    sources_content.append(f"   - Content: {content[:200]}...")
                sources_content.append("")
    
    sources_file_path = output_path / "sources.md"
    with open(sources_file_path, 'w') as f:
        f.write('\n'.join(sources_content))
    
    clear_collected_sources()
    
    print(f"📚 Sources saved to: {sources_file_path}")

