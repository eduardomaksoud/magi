from typing import List, Optional

import requests
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from tools.tool_wrapper import standardize_tool_response, with_retry


class IconifyAPIInput(BaseModel):
    icon_names: List[str] = Field(
        description="List of icon names to fetch (e.g., ['home', 'star'] or ['bi:house-fill', 'mdi:home']). Can mix collections."
    )
    size_pixels: int = Field(default=50, description="Icon size in pixels")
    hex_color: str = Field(default="#333333", description="Icon fill color including # prefix (e.g. '#FF0000')")
    icon_collection: Optional[str] = Field(
        default="bi",
        description="Default collection for names without prefix: 'bi', 'mdi', 'fa6-solid', 'material-symbols'"
    )


@standardize_tool_response
@with_retry(max_attempts=3, delay=0.5)
def _fetch_icons(
    icon_names: List[str],
    size_pixels: int = 50,
    hex_color: str = "#333333",
    icon_collection: str = "bi",
):
    icons_by_prefix = {}
    for icon_name in icon_names:
        if ":" in icon_name:
            prefix, name = icon_name.split(":", 1)
        else:
            prefix, name = icon_collection, icon_name
        icons_by_prefix.setdefault(prefix, []).append((icon_name, name))

    results = {}
    fallback_svg = lambda msg: f'<svg width="{size_pixels}" height="{size_pixels}"><text x="5" y="{size_pixels//2}" font-size="8" fill="{hex_color}">{msg}</text></svg>'

    for prefix, icons_list in icons_by_prefix.items():
        icons_list.sort(key=lambda x: x[1])
        names_str = ",".join(name for _, name in icons_list)
        try:
            response = requests.get(f"https://api.iconify.design/{prefix}.json", params={"icons": names_str}, timeout=10)
            if response.status_code == 200:
                data = response.json()
                for original_name, api_name in icons_list:
                    if api_name in data.get("icons", {}):
                        icon_data = data["icons"][api_name]
                        w = icon_data.get("width", data.get("width", 24))
                        h = icon_data.get("height", data.get("height", 24))
                        body = icon_data.get("body", "").replace('currentColor', hex_color.replace('#', '#'))
                        results[original_name] = f'<svg width="{size_pixels}" height="{size_pixels}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">{body}</svg>'
                    else:
                        results[original_name] = fallback_svg("Not found")
            else:
                for original_name, _ in icons_list:
                    results[original_name] = fallback_svg(f"Error {response.status_code}")
        except Exception:
            for original_name, _ in icons_list:
                results[original_name] = fallback_svg("Error")

    return results


get_icons_from_iconify_api = StructuredTool.from_function(
    func=_fetch_icons,
    name="get_icons_from_iconify_api",
    description="Fetch multiple SVG icons from Iconify API in a single batch request. Returns a dict mapping icon names to SVG markup.",
    args_schema=IconifyAPIInput,
)
