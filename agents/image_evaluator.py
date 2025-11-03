"""Image quality evaluator agent for PNG and SVG evaluation."""

import base64
from pathlib import Path
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from utils.config_loader import ConfigLoader
from utils.prompt_loader import PromptLoader
from utils.json_parser import extract_json


class ImageEvaluator:
    def __init__(self):
        config = ConfigLoader()
        model_name = config.get("models", "image_evaluator")
        self.llm = ChatAnthropic(
            model=model_name,
            anthropic_api_key=config.get_api_key(),
            max_tokens=2000,
            temperature=0
        )
        self.prompt_loader = PromptLoader()
    
    def evaluate_png(self, image_path: str) -> dict:
        """Evaluate the quality of the generated PNG from Stability AI."""
        with open(image_path, "rb") as img_file:
            image_data = base64.b64encode(img_file.read()).decode("utf-8")
        
        prompt = self.prompt_loader.load("evaluate_png.jinja")
        
        message_content = [
            {
                "type": "text",
                "text": prompt
            },
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": image_data
                }
            }
        ]
        
        response = self.llm.invoke([HumanMessage(content=message_content)])
        return extract_json(response.content)
    
    def evaluate_svg_viability(self, svg_content: str, original_image_path: str) -> dict:
        """Evaluate if the SVG draft is viable for subagent work."""
        with open(original_image_path, "rb") as img_file:
            image_data = base64.b64encode(img_file.read()).decode("utf-8")
        
        viability_prompt = self.prompt_loader.load(
            "svg_viability_check.jinja",
            svg_content=svg_content
        )
        
        message_content = [
            {
                "type": "text",
                "text": viability_prompt
            },
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": image_data
                }
            }
        ]
        
        response = self.llm.invoke([HumanMessage(content=message_content)])
        return extract_json(response.content)
    
    def evaluate_final_svg(self, svg_content: str, visualization_tasks: list) -> dict:
        """Evaluate the quality of the final composed SVG."""
        prompt = self.prompt_loader.load(
            "evaluate_final_svg.jinja",
            svg_content=svg_content,
            visualization_tasks=visualization_tasks
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return extract_json(response.content)


def create_png_evaluation_node():
    evaluator = ImageEvaluator()
    
    def evaluate_png_node(state):
        if not state.get("base_image_path"):
            raise ValueError("No base image path in state")
        
        evaluation_result = evaluator.evaluate_png(state["base_image_path"])
        
        verdict = evaluation_result.get("overall_verdict", "UNKNOWN")
        print(f"✓ PNG Quality: {verdict}")
        print(f"  Clarity: {evaluation_result.get('clarity', 'N/A')}, "
              f"Structure: {evaluation_result.get('structure', 'N/A')}, "
              f"Complexity: {evaluation_result.get('complexity', 'N/A')}")
        
        if evaluation_result.get("impossible_elements"):
            print(f"  ⚠️  Impossible elements: {', '.join(evaluation_result['impossible_elements'])}")
        
        if verdict == "REGENERATE":
            raise ValueError(f"PNG quality unacceptable: {', '.join(evaluation_result.get('critical_issues', []))}")
        
        return state
    
    return evaluate_png_node


def create_svg_viability_check_node():
    evaluator = ImageEvaluator()
    
    def svg_viability_check(state):
        if not state.get("svg_draft"):
            raise ValueError("No SVG draft in state")
        
        svg_content = state["svg_draft"]
        style_spec = state.get("style_specification", {})
        
        viability_prompt = evaluator.prompt_loader.load(
            "svg_viability_simple.jinja",
            svg_content=svg_content,
            style_spec=style_spec
        )
        
        response = evaluator.llm.invoke([HumanMessage(content=viability_prompt)])
        viability_result = extract_json(response.content)
        
        state["svg_viability_score"] = viability_result
        state["svg_viability_issues"] = viability_result.get("critical_issues", [])
        state["needs_svg_simplification"] = viability_result.get("simplification") in ["RECOMMENDED", "REQUIRED"]
        
        verdict = viability_result.get("overall_verdict", "UNKNOWN")
        print(f"✓ SVG Viability: {verdict}")
        print(f"  Fidelity: {viability_result.get('fidelity', 'N/A')}, "
              f"Structure: {viability_result.get('structure', 'N/A')}, "
              f"Workability: {viability_result.get('workability', 'N/A')}")
        
        if viability_result.get("critical_issues"):
            print(f"  ⚠️  Critical: {', '.join(viability_result['critical_issues'][:2])}")
        
        if viability_result.get("impossible_elements"):
            print(f"  ⚠️  Impossible elements: {', '.join(viability_result['impossible_elements'])}")
        
        return state
    
    return svg_viability_check


def create_final_svg_evaluation_node():
    evaluator = ImageEvaluator()
    
    def evaluate_final_svg_node(state):
        if not state.get("final_svg"):
            raise ValueError("No final SVG in state")
        
        evaluation_result = evaluator.evaluate_final_svg(
            state["final_svg"],
            state.get("visualization_tasks", [])
        )
        
        verdict = evaluation_result.get("overall_verdict", "UNKNOWN")
        print(f"\n📊 Final SVG Evaluation:")
        print(f"Overall Verdict: {verdict}\n")
        
        categories = [
            ("Visual Hierarchy", "visual_hierarchy"),
            ("Readability", "readability"),
            ("Element Spacing", "element_spacing"),
            ("Data Accuracy", "data_accuracy"),
            ("Visual Cohesion", "visual_cohesion"),
            ("Color Harmony", "color_harmony"),
            ("Layout Balance", "layout_balance"),
            ("Technical Validity", "technical_validity"),
            ("Message Effectiveness", "message_effectiveness"),
            ("Professional Quality", "professional_quality")
        ]
        
        for label, key in categories:
            value = evaluation_result.get(key, "N/A")
            status = "✅" if value in ["CLEAR", "READABLE", "PROPER", "ACCURATE", "COHESIVE", 
                                      "HARMONIOUS", "BALANCED", "VALID", "EFFECTIVE", "PROFESSIONAL"] else "❌"
            print(f"  {status} {label}: {value}")
        
        if evaluation_result.get("overlapping_elements"):
            print(f"\n  ⚠️  Overlapping elements detected: {', '.join(evaluation_result['overlapping_elements'])}")
        
        if evaluation_result.get("spacing_issues"):
            print(f"  ⚠️  Spacing issues: {', '.join(evaluation_result['spacing_issues'])}")
        
        if evaluation_result.get("critical_issues"):
            print(f"  ⚠️  Critical issues: {', '.join(evaluation_result['critical_issues'])}")
        
        state["final_quality_verdict"] = verdict
        state["final_quality_issues"] = evaluation_result.get("critical_issues", [])
        
        return state
    
    return evaluate_final_svg_node
