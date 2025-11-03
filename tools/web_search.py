from tavily import TavilyClient
from langchain_core.tools import Tool
from utils.config_loader import ConfigLoader

def search_web(query: str, max_results: int = 5) -> list[dict]:
    config = ConfigLoader()
    api_key = config.get("api", "tavily_api_key")
    
    if not api_key or api_key == "tvly-your-tavily-api-key-here":
        raise ValueError(
            "Tavily API key is required but not configured. "
            "Please set 'tavily_api_key' in config.toml under [api] section."
        )
    
    client = TavilyClient(api_key=api_key)
    response = client.search(query=query, max_results=max_results)
    
    results = []
    for result in response.get("results", []):
        results.append({
            "title": result.get("title", ""),
            "content": result.get("content", ""),
            "url": result.get("url", "")
        })
    
    return results

search_web_tool = Tool(
    name="web_search",
    description="Search the web for information on a topic. Returns a list of relevant results with title, content snippet, and URL.",
    func=lambda query: search_web(query)
)
