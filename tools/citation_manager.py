"""Manage citations and source tracking for infographic data."""

import re
from datetime import datetime


class CitationManager:
    """Extract, format, and generate SVG citations for data sources."""
    
    def extract_sources(self, web_search_results: list[dict] | None) -> list[dict]:
        """Extract source information from Tavily web search results."""
        if not web_search_results:
            return []
        
        sources = []
        for idx, result in enumerate(web_search_results):
            source = {
                "id": f"source_{idx + 1}",
                "title": result.get("title", "Untitled"),
                "url": result.get("url", ""),
                "snippet": result.get("snippet", ""),
                "domain": self._extract_domain(result.get("url", "")),
                "date_accessed": datetime.now().strftime("%Y-%m-%d")
            }
            sources.append(source)
        
        return sources
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain name from URL."""
        match = re.search(r'https?://(?:www\.)?([^/]+)', url)
        return match.group(1) if match else url
    
    def format_citation(self, source: dict, style: str = "footnote") -> str:
        """Format a source as a citation string."""
        if style == "footnote":
            # Format: [1] Title. Domain. Accessed: Date
            return f"[{source['id'].split('_')[1]}] {source['title']}. {source['domain']}. Accessed: {source['date_accessed']}"
        elif style == "inline":
            # Format: (Domain, Date)
            return f"({source['domain']}, {source['date_accessed']})"
        else:
            # Default format
            return f"{source['title']} - {source['url']}"
    
    def generate_citation_svg(self, citations: list[dict], width: int = 800, start_y: int = 50) -> str:
        """Generate an SVG element containing all citations."""
        if not citations:
            return ""
        
        svg_parts = [
            f'<g id="citations" transform="translate(50, {start_y})">',
            '<text x="0" y="0" font-family="Arial, sans-serif" font-size="14" font-weight="bold" fill="#333">Sources:</text>'
        ]
        
        y_offset = 20
        for citation in citations:
            formatted = self.format_citation(citation)
            # Wrap long citations
            wrapped_lines = self._wrap_text(formatted, width - 100, 11)
            
            for line in wrapped_lines:
                svg_parts.append(
                    f'<text x="0" y="{y_offset}" font-family="Arial, sans-serif" font-size="11" fill="#666">{self._escape_xml(line)}</text>'
                )
                y_offset += 15
        
        svg_parts.append('</g>')
        
        return '\n'.join(svg_parts)
    
    def _wrap_text(self, text: str, max_width: int, font_size: int) -> list[str]:
        """Simple text wrapping based on approximate character width."""
        chars_per_line = int(max_width / (font_size * 0.6))  # Rough estimate
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            if len(test_line) <= chars_per_line:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    def _escape_xml(self, text: str) -> str:
        """Escape special XML characters."""
        return (text
                .replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;')
                .replace("'", '&apos;'))
    
    def merge_sources(self, all_sources: list[list[dict]]) -> list[dict]:
        """Merge and deduplicate sources from multiple subagents."""
        seen_urls = set()
        unique_sources = []
        
        for source_list in all_sources:
            for source in source_list:
                if source['url'] not in seen_urls:
                    seen_urls.add(source['url'])
                    unique_sources.append(source)
        
        # Renumber sources
        for idx, source in enumerate(unique_sources):
            source['id'] = f"source_{idx + 1}"
        
        return unique_sources
