import json
from datetime import datetime
from pathlib import Path


def extract_sources_from_messages(messages):
    sources = []
    seen_urls = set()
    for msg in messages:
        if type(msg).__name__ != 'ToolMessage':
            continue
        try:
            inner = json.loads(str(msg.content)).get("data") or {}
            for source in inner.get("sources") or []:
                url = source.get("source_url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    sources.append({"title": source.get("title", ""), "source_url": url})
            for dataset in inner.get("datasets") or []:
                url = dataset.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    sources.append({"title": dataset.get("title", ""), "source_url": url})
        except (json.JSONDecodeError, AttributeError, TypeError):
            pass
    return sources


def generate_sources_file(state, output_path):
    query = state.get("query", "")
    metadata = state.get("subagent_metadata", {})

    lines = [
        f"# Sources for: {query}",
        f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]

    any_sources = False
    for task_id, meta in metadata.items():
        task_sources = meta.get("sources", [])
        if not task_sources:
            continue
        any_sources = True
        lines.append(f"## {task_id}")
        lines.append("")
        seen_urls = set()
        for source in task_sources:
            url = source.get("source_url", "")
            if url in seen_urls:
                continue
            seen_urls.add(url)
            title = source.get("title", "Untitled")
            lines.append(f"- [{title}]({url})")
        lines.append("")

    if not any_sources:
        lines.append("No web sources were used.")

    output_path.mkdir(parents=True, exist_ok=True)
    sources_file = output_path / "sources.md"
    sources_file.write_text('\n'.join(lines))
    print(f"Sources saved to: {sources_file}")
