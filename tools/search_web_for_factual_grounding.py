from tavily import TavilyClient
from langchain_core.tools import Tool
from utils.config_loader import ConfigLoader
from tools.tool_wrapper import standardize_tool_response, with_retry

_collected_sources = []
_current_task_id = None

def set_current_task_id(task_id: str):
    """Set the current task ID for source attribution"""
    global _current_task_id
    _current_task_id = task_id

def get_current_task_id():
    """Get the current task ID"""
    return _current_task_id

def get_collected_sources():
    """Get all collected sources with their task attribution"""
    return _collected_sources.copy()

def clear_collected_sources():
    """Clear all collected sources"""
    _collected_sources.clear()
    global _current_task_id
    _current_task_id = None

@standardize_tool_response
@with_retry(max_attempts=3, delay=1.0)
def search_web_for_factual_information(search_query: str, max_results: int = 5):
    config = ConfigLoader()
    api_key = config.get("api", "tavily_api_key")
    
    if not api_key or api_key == "tvly-your-tavily-api-key-here":
        raise ValueError(
            "Tavily API key is required but not configured. "
            "Please set 'tavily_api_key' in config.toml under [api] section."
        )
    
    tavily_client = TavilyClient(api_key=api_key)
    search_response = tavily_client.search(query=search_query, max_results=max_results)
    
    formatted_results = []
    for result in search_response.get("results", []):
        source = {
            "title": result.get("title", ""),
            "content": result.get("content", ""),
            "source_url": result.get("url", ""),
            "task_id": _current_task_id
        }
        formatted_results.append(source)
        
        # Only add to collected sources if not already present (check by URL and task)
        if not any(s.get("source_url") == source["source_url"] and s.get("task_id") == source["task_id"] 
                   for s in _collected_sources):
            _collected_sources.append(source)
    
    return formatted_results


search_web_for_factual_grounding = Tool(
    name="search_web_for_factual_grounding",
    description="Search the web using Tavily API to find factual information, verify claims, and ground visualizations in real data. Returns list of relevant results with titles, content snippets, and source URLs.",
    func=lambda query: search_web_for_factual_information(query)
)
