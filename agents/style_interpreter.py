"""Interpret visual style preferences from user queries."""

import re


def interpret_style_from_query(query: str) -> dict:
    """
    Analyze user query to determine desired visual style.
    Returns style preferences without making assumptions.
    """
    query_lower = query.lower()
    style_prefs = {}
    
    # Color style detection
    if any(word in query_lower for word in ["neon", "bright", "vibrant", "fluorescent"]):
        style_prefs["color_style"] = "vibrant"
    elif any(word in query_lower for word in ["muted", "pastel", "soft", "subtle"]):
        style_prefs["color_style"] = "muted"
    elif any(word in query_lower for word in ["dark", "black", "monochrome"]):
        style_prefs["color_style"] = "dark"
    
    # Visual style detection
    if any(word in query_lower for word in ["cartoon", "comic", "playful", "fun"]):
        style_prefs["visual_style"] = "cartoon"
    elif any(word in query_lower for word in ["professional", "business", "corporate"]):
        style_prefs["visual_style"] = "professional"
    elif any(word in query_lower for word in ["minimalist", "clean", "simple"]):
        style_prefs["visual_style"] = "minimalist"
    elif any(word in query_lower for word in ["detailed", "complex", "intricate"]):
        style_prefs["visual_style"] = "detailed"
    elif any(word in query_lower for word in ["retro", "vintage", "classic"]):
        style_prefs["visual_style"] = "retro"
    elif any(word in query_lower for word in ["modern", "contemporary", "sleek"]):
        style_prefs["visual_style"] = "modern"
    
    # Dimension preferences
    if any(word in query_lower for word in ["3d", "three dimensional", "depth"]):
        style_prefs["dimension"] = "3d"
    elif any(word in query_lower for word in ["flat", "2d"]):
        style_prefs["dimension"] = "flat"
    
    # Decoration level
    if any(word in query_lower for word in ["ornate", "decorative", "embellished"]):
        style_prefs["decoration"] = "high"
    elif any(word in query_lower for word in ["plain", "unadorned"]):
        style_prefs["decoration"] = "minimal"
    
    return style_prefs


def generate_style_prompt(query: str, style_prefs: dict) -> str:
    """
    Build Stability AI prompt based on query intent.
    No hardcoded styles - purely based on query analysis.
    """
    base_prompt = f"Create an infographic template for: {query}"
    
    if not style_prefs:
        return base_prompt
    
    style_additions = []
    
    if "color_style" in style_prefs:
        if style_prefs["color_style"] == "vibrant":
            style_additions.append("with vibrant, bright colors")
        elif style_prefs["color_style"] == "muted":
            style_additions.append("with muted, subtle colors")
        elif style_prefs["color_style"] == "dark":
            style_additions.append("with dark, monochromatic palette")
    
    if "visual_style" in style_prefs:
        style_additions.append(f"in a {style_prefs['visual_style']} style")
    
    if "dimension" in style_prefs:
        style_additions.append(f"using {style_prefs['dimension']} graphics")
    
    if "decoration" in style_prefs:
        if style_prefs["decoration"] == "high":
            style_additions.append("with decorative elements")
        elif style_prefs["decoration"] == "minimal":
            style_additions.append("with minimal decoration")
    
    if style_additions:
        return f"{base_prompt}, {', '.join(style_additions)}"
    
    return base_prompt


def generate_negative_prompt(style_prefs: dict) -> str | None:
    """
    Generate negative prompt only if query implies restrictions.
    """
    if not style_prefs:
        return None
    
    negatives = []
    
    # Only add negatives if there's a clear opposite preference
    if style_prefs.get("color_style") == "muted":
        negatives.append("neon colors, bright colors")
    elif style_prefs.get("color_style") == "vibrant":
        negatives.append("dull colors, grayscale")
    
    if style_prefs.get("visual_style") == "professional":
        negatives.append("cartoon, comic")
    elif style_prefs.get("visual_style") == "cartoon":
        negatives.append("photorealistic, corporate")
    
    if style_prefs.get("dimension") == "flat":
        negatives.append("3d effects, depth")
    elif style_prefs.get("dimension") == "3d":
        negatives.append("flat design")
    
    return ", ".join(negatives) if negatives else None
