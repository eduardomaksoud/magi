from langchain_core.tools import Tool
from tavily import TavilyClient

from utils.config_loader import ConfigLoader
from tools.tool_wrapper import standardize_tool_response, with_retry

_DATA_DOMAINS = [
    "data.gov", "github.com", "kaggle.com", "ourworldindata.org",
    "data.world", "datahub.io", "registry.opendata.aws",
    "databank.worldbank.org", "data.census.gov", "data.un.org",
    "datos.gob.es", "data.europa.eu",
]

_DIRECT_DOWNLOAD_EXTENSIONS = ('.csv', '.xlsx', '.xls', '.json', '.tsv')


@standardize_tool_response
@with_retry(max_attempts=3, delay=1.0)
def _search_dataset(search_query: str, max_results: int = 5):
    config = ConfigLoader()
    api_key = config.get("api", "tavily_api_key")
    if not api_key or api_key.startswith("your_"):
        raise ValueError("Tavily API key not configured. Set 'tavily_api_key' in config.toml under [api].")

    client = TavilyClient(api_key=api_key)
    response = client.search(
        query=f"{search_query} csv download dataset open data",
        max_results=max_results,
        include_domains=_DATA_DOMAINS,
    )

    results = []
    for r in response.get("results", []):
        url = r.get("url", "")
        content = r.get("content", "")
        is_direct = (
            any(url.endswith(ext) for ext in _DIRECT_DOWNLOAD_EXTENSIONS)
            or 'raw.githubusercontent.com' in url
            or '/download/' in url
        )
        results.append({
            "title": r.get("title", ""),
            "description": content[:500] + ("..." if len(content) > 500 else ""),
            "url": url,
            "is_direct_download": is_direct,
        })

    return {
        "datasets": results,
        "message": f"Found {len(results)} dataset sources. Use is_direct_download: true URLs directly with pd.read_csv(url).",
    }


search_for_dataset = Tool(
    name="search_for_dataset",
    description="Search for public datasets on the web. Returns dataset URLs that can be loaded with pd.read_csv(url) in matplotlib code. Example: 'US population by state over time'",
    func=_search_dataset,
)
