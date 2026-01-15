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

