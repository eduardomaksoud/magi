from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from typing import Optional, List
import requests
from tools.tool_wrapper import standardize_tool_response, with_retry

@standardize_tool_response
@with_retry(max_attempts=3, delay=0.5)
def fetch_icons_from_iconify_api(
    icon_names: List[str],
    size_pixels: int = 50,
    hex_color: str = "#333333",
    icon_collection: str = "bi"
):
    icons_by_prefix = {}
    
    for icon_name in icon_names:
        # Handle full icon identifier (e.g., "mdi:home") or construct from parts
        if ":" in icon_name:
            prefix, name = icon_name.split(":", 1)
        else:
            prefix = icon_collection
            name = icon_name
        
        if prefix not in icons_by_prefix:
            icons_by_prefix[prefix] = []
        icons_by_prefix[prefix].append((icon_name, name))
    
    # Fetch icons in batches per prefix
    results = {}
    
    for prefix, icons_list in icons_by_prefix.items():
        # Sort icon names alphabetically for better caching
        icons_list.sort(key=lambda x: x[1])
        
        # Extract just the names for the API call
        icon_names_only = [name for _, name in icons_list]
        icon_names_str = ",".join(icon_names_only)
        
        # Use JSON API for batch requests
        api_url = f"https://api.iconify.design/{prefix}.json"
        params = {"icons": icon_names_str}
        
        try:
            response = requests.get(api_url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                
                # Convert each icon to SVG
                for original_name, api_name in icons_list:
                    if api_name in data.get("icons", {}):
                        icon_data = data["icons"][api_name]
                        width = icon_data.get("width", data.get("width", 24))
                        height = icon_data.get("height", data.get("height", 24))
                        body = icon_data.get("body", "")
                        
                        # Replace currentColor with specified color
                        color_value = hex_color.replace('#', '')
                        body = body.replace('currentColor', f'#{color_value}')
                        
                        # Build SVG
                        svg = f'<svg width="{size_pixels}" height="{size_pixels}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">{body}</svg>'
                        results[original_name] = svg
                    else:
                        # Icon not found in response
                        results[original_name] = f'<svg width="{size_pixels}" height="{size_pixels}"><text x="5" y="{size_pixels//2}" font-size="10" fill="{hex_color}">Not found</text></svg>'
            else:
                # API error - create fallback for all icons in this prefix
                for original_name, _ in icons_list:
                    results[original_name] = f'<svg width="{size_pixels}" height="{size_pixels}"><text x="5" y="{size_pixels//2}" font-size="10" fill="{hex_color}">Error {response.status_code}</text></svg>'
                    
        except Exception as e:
            # Exception - create fallback for all icons in this prefix
            for original_name, _ in icons_list:
                results[original_name] = f'<svg width="{size_pixels}" height="{size_pixels}"><text x="5" y="{size_pixels//2}" font-size="8" fill="{hex_color}">Error</text></svg>'
    
    return results


class IconifyAPIInput(BaseModel):
    icon_names: List[str] = Field(
        description="List of icon names to fetch in one batch request (e.g., ['home', 'star', 'calendar'] or ['bi:house-fill', 'mdi:home', 'mdi:star']). Can mix collections - each prefix will be batched separately."
    )
    size_pixels: int = Field(
        default=50,
        description="Icon size in pixels for both width and height"
    )
    hex_color: str = Field(
        default="#333333",
        description="Icon fill color in hexadecimal format including # prefix (e.g., '#FF0000' for red)"
    )
    icon_collection: Optional[str] = Field(
        default="bi",
        description="Default Iconify collection identifier for names without prefix: 'bi' (Bootstrap Icons), 'mdi' (Material Design Icons), 'fa6-solid' (FontAwesome Solid), 'material-symbols' (Google Material Symbols)"
    )


get_icons_from_iconify_api = StructuredTool.from_function(
    func=fetch_icons_from_iconify_api,
    name="get_icons_from_iconify_api",
    description="Fetch multiple scalable vector icons from Iconify API in a single batch request. Provide a list of icon names to fetch them all at once. Returns a dictionary mapping icon names to SVG markup.",
    args_schema=IconifyAPIInput
)

__all__ = ["get_icons_from_iconify_api"]
