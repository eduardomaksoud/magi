from langchain_core.tools import Tool
from tavily import TavilyClient

from utils.config_loader import ConfigLoader
from tools.tool_wrapper import standardize_tool_response, with_retry


@standardize_tool_response
@with_retry(max_attempts=3, delay=1.0)
def _search_web(search_query: str, max_results: int = 4):
    config = ConfigLoader()
    api_key = config.get("api", "tavily_api_key")
    if not api_key or api_key.startswith("your_"):
        raise ValueError("Tavily API key not configured. Set 'tavily_api_key' in config.toml under [api].")

    client = TavilyClient(api_key=api_key)
    response = client.search(query=search_query, max_results=max_results, include_answer=True)

    results = []
    for r in response.get("results", []):
        content = r.get("content", "")
        results.append({
            "title": r.get("title", ""),
            "content": content[:800] + ("..." if len(content) > 800 else ""),
            "source_url": r.get("url", ""),
        })

    return {"answer": response.get("answer", ""), "sources": results}


search_web_for_factual_grounding = Tool(
    name="search_web_for_factual_grounding",
    description="Search the web using Tavily to find factual information and ground visualizations in real data. Returns a summary answer and source list with URLs.",
    func=_search_web,
)
