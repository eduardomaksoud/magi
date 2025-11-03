"""Style interpreter agent that generates SVG template specifications from user queries."""

from langchain_core.messages import HumanMessage
from utils.llm_factory import create_llm
from utils.prompt_loader import PromptLoader
from utils.json_parser import extract_json


class StyleInterpreter:
    def __init__(self):
        self.llm = create_llm("style_interpreter", max_tokens=2048, temperature=0.7)
        
        self.prompt_loader = PromptLoader()
    
    def interpret_query(self, query: str) -> dict:
        prompt = self.prompt_loader.load(
            "style_interpreter.jinja",
            query=query
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return extract_json(response.content)


def create_style_interpreter_node():
    interpreter = StyleInterpreter()
    
    def style_interpreter_node(state):
        query = state.get("query", "")
        
        style_spec = interpreter.interpret_query(query)
        
        state["style_specification"] = style_spec
        
        print(f"✓ Style interpretation complete")
        print(f"  Style: {style_spec.get('visual_style', 'N/A')}")
        print(f"  Colors: {len(style_spec.get('color_palette', []))} colors")
        print(f"  Layout: {style_spec.get('layout_structure', {}).get('type', 'N/A')}")
        
        return state
    
    return style_interpreter_node