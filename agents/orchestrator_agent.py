import re
import base64
from pathlib import Path
from typing import TypedDict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from utils.prompt_loader import PromptLoader
from utils.config_loader import ConfigLoader
from utils.json_parser import extract_json

class OrchestratorState(TypedDict):
    query: str
    response: str | None

class OrchestratorAgent:
    def __init__(self):
        config = ConfigLoader()
        model_name = config.get("models", "orchestrator")
        
        self.llm = ChatAnthropic(
            model=model_name,
            anthropic_api_key=config.get_api_key(),
            max_tokens=8192,
            temperature=0.2
        )
        
        self.config = config
        self.prompt_loader = PromptLoader()
    
    def create_base_svg_template(self, query: str, style_spec: dict) -> str:
        """Create base SVG template directly from style specification."""
        prompt = self.prompt_loader.load(
            "create_base_svg.jinja",
            query=query,
            style_spec=style_spec
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return self._extract_svg(response.content)
    
    def _extract_svg(self, content: str) -> str:
        """Extract SVG content from LLM response."""
        svg_start = content.find('<svg')
        svg_end = content.rfind('</svg>') + 6
        
        if svg_start != -1 and svg_end > svg_start:
            return content[svg_start:svg_end]
        
        return content
    
    def extract_style_from_svg(self, svg_content: str) -> dict:
        prompt = self.prompt_loader.load(
            "extract_style.jinja",
            svg_content=svg_content
        )
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return extract_json(response.content)
    
    def plan_visualizations(self, state):
        style_guidelines = self.extract_style_from_svg(state["svg_draft"])
        state["style_guidelines"] = style_guidelines
        
        prompt = self.prompt_loader.load(
            "orchestrator_plan.jinja",
            query=state["query"],
            svg_draft=state["svg_draft"],
            style_guidelines=style_guidelines
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        tasks_data = extract_json(response.content)
        visualization_tasks = tasks_data if isinstance(tasks_data, list) else tasks_data.get("tasks", [])
        
        if len(visualization_tasks) < 4 or len(visualization_tasks) > 10:
            raise ValueError(
                f"Orchestrator must plan 4-10 elements, but planned {len(visualization_tasks)}. "
                "This violates the infographic quality constraint."
            )
        
        for task in visualization_tasks:
            task["style_guidelines"] = style_guidelines
        
        state["visualization_tasks"] = visualization_tasks
        return state
    
    def review_outputs(self, state):
        prompt = self.prompt_loader.load(
            "orchestrator_review.jinja",
            visualization_tasks=state["visualization_tasks"],
            subagent_results=state["subagent_results"],
            style_guidelines=state.get("style_guidelines", {})
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        review_data = extract_json(response.content)
        
        needs_refinement = review_data.get("needs_refinement", False)
        refinement_feedback = review_data.get("feedback", {})
        visual_consistency_scores = review_data.get("consistency_scores", {})
        cross_element_feedback = review_data.get("cross_element_feedback", {})
        
        max_rounds = self.config.get("app", "max_refinement_rounds")
        state["needs_refinement"] = needs_refinement and state["refinement_round"] < max_rounds
        state["refinement_feedback"] = refinement_feedback
        state["visual_consistency_scores"] = visual_consistency_scores
        state["cross_element_feedback"] = cross_element_feedback
        
        return state
    
    def create_gpt5_prompt(self, state):
        """Create the composition prompt for GPT-5 final image generation."""
        prompt = self.prompt_loader.load(
            "gpt5_composition.jinja",
            base_svg=state["svg_draft"],
            subagent_svgs=state["subagent_results"],
            style_guidelines=state.get("style_guidelines", {})
        )
        
        state["gpt5_prompt"] = prompt
        
        from utils.reference_tracker import generate_references_file
        ref_path = generate_references_file(state, output_dir="outputs/final")
        print(f"✓ References saved to: {ref_path}")
        print(f"✓ GPT-5 composition prompt created")
        
        return state
    
    def _extract_svg(self, content: str) -> str:
        svg_start = content.find('<svg')
        svg_end = content.rfind('</svg>') + 6
        
        if svg_start != -1 and svg_end > svg_start:
            return content[svg_start:svg_end]
        
        return content
    
    def quality_check(self, state):
        final_svg = state.get("final_svg", "")
        visual_scores = state.get("visual_consistency_scores", {})
        sources = state.get("sources", [])
        
        prompt = self.prompt_loader.load(
            "quality_final.jinja",
            final_svg=final_svg,
            visual_scores=visual_scores,
            citations_count=len(sources)
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        quality_data = extract_json(response.content)
        
        verdict = quality_data.get("overall_verdict", "ACCEPTABLE")
        critical_issues = quality_data.get("critical_issues", [])
        
        verdict_scores = {
            "PRODUCTION_READY": 1.0,
            "ACCEPTABLE": 0.75,
            "NEEDS_REVISION": 0.4
        }
        quality_score = verdict_scores.get(verdict, 0.75)
        
        state["quality_score"] = quality_score
        state["quality_warnings"] = critical_issues
        
        print(f"\n📊 Final Quality Assessment:")
        print(f"Overall Verdict: {verdict}")
        print()
        
        aspect_emojis = {
            "CLEAR": "✅", "UNCLEAR": "⚠️", "ABSENT": "❌",
            "READABLE": "✅", "DIFFICULT": "⚠️", "ILLEGIBLE": "❌",
            "PROPER": "✅", "TIGHT": "⚠️", "OVERLAPPING": "❌",
            "ADEQUATE": "⚠️", "COHESIVE": "✅", "MOSTLY_COHESIVE": "⚠️", "INCONSISTENT": "❌",
            "HARMONIOUS": "✅", "ACCEPTABLE": "⚠️", "CLASHING": "❌",
            "BALANCED": "✅", "UNBALANCED": "❌",
            "VALID": "✅", "MINOR_ISSUES": "⚠️", "INVALID": "❌",
            "EFFECTIVE": "✅", "INEFFECTIVE": "❌",
            "PROFESSIONAL": "✅", "NEEDS_WORK": "❌"
        }
        
        for key, value in quality_data.items():
            if key not in ["critical_issues", "overall_verdict"] and isinstance(value, str):
                emoji = aspect_emojis.get(value, "ℹ️")
                label = key.replace('_', ' ').title()
                print(f"  {emoji} {label}: {value}")
        
        if critical_issues:
            print("\n❌ Critical Issues:")
            for issue in critical_issues:
                print(f"  - {issue}")
        
        print()
        if verdict == "PRODUCTION_READY":
            print("✅ Infographic is production ready!")
        elif verdict == "ACCEPTABLE":
            print("✓ Quality acceptable for use")
        else:
            print("⚠️  Needs revision before production use")
        
        return state


def create_base_svg_node():
    orchestrator = OrchestratorAgent()
    
    def base_svg_node(state):
        query = state.get("query", "")
        style_spec = state.get("style_specification", {})
        
        svg_draft = orchestrator.create_base_svg_template(query, style_spec)
        
        output_dir = Path("outputs/svg_drafts")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
        svg_path = output_dir / f"{safe_query[:50]}_base.svg"
        with open(svg_path, "w") as f:
            f.write(svg_draft)
        
        state["svg_draft"] = svg_draft
        print(f"✓ Created base SVG template")
        
        return state
    
    return base_svg_node


def create_orchestrator_nodes():
    orchestrator = OrchestratorAgent()
    
    return {
        "plan": orchestrator.plan_visualizations,
        "review": orchestrator.review_outputs,
        "create_gpt5_prompt": orchestrator.create_gpt5_prompt,
        "quality_check": orchestrator.quality_check
    }

