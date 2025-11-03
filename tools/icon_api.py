from langchain_core.tools import Tool

def create_icon(icon_type: str, size: int = 50, color: str = "#333333") -> str:
    icons = {
        "arrow_up": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 4L12 20M12 4L18 10M12 4L6 10" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        
        "arrow_down": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 20L12 4M12 20L18 14M12 20L6 14" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        
        "check": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M20 6L9 17L4 12" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        
        "circle": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="12" r="10" stroke="{color}" stroke-width="2"/></svg>',
        
        "square": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="4" y="4" width="16" height="16" stroke="{color}" stroke-width="2" rx="2"/></svg>',
        
        "star": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 2L14.09 8.26L21 9.27L16.5 13.14L18.18 20L12 16.77L5.82 20L7.5 13.14L3 9.27L9.91 8.26L12 2Z" stroke="{color}" fill="{color}" stroke-width="2" stroke-linejoin="round"/></svg>',
        
        "chart": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M3 3V21H21" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M7 16L11 12L14 15L20 9" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        
        "user": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="7" r="4" stroke="{color}" stroke-width="2"/><path d="M4 19C4 16.2386 6.23858 14 9 14H15C17.7614 14 20 16.2386 20 19V21H4V19Z" stroke="{color}" stroke-width="2"/></svg>',
        
        "info": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="12" r="10" stroke="{color}" stroke-width="2"/><path d="M12 16V12" stroke="{color}" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="8" r="1" fill="{color}"/></svg>',
        
        "warning": f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 2L2 20H22L12 2Z" stroke="{color}" stroke-width="2" stroke-linejoin="round"/><path d="M12 9V13" stroke="{color}" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="17" r="1" fill="{color}"/></svg>'
    }
    
    if icon_type in icons:
        return icons[icon_type]
    else:
        # Return a generic placeholder
        return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="4" y="4" width="16" height="16" stroke="{color}" stroke-width="2" stroke-dasharray="2 2"/><text x="12" y="14" text-anchor="middle" font-size="10" fill="{color}">?</text></svg>'

create_icon_tool = Tool(
    name="create_icon",
    description="Create simple SVG icons. Available types: arrow_up, arrow_down, check, circle, square, star, chart, user, info, warning. Specify icon_type, size (default 50), and color (default #333333).",
    func=lambda params: create_icon(**params) if isinstance(params, dict) else create_icon(params)
)
