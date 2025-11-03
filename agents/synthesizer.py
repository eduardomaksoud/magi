"""Synthesizer agent that uses image generation to create final infographic."""

from tools.image_generator import generate_infographic_image
from utils.prompt_loader import PromptLoader


class Synthesizer:
    def __init__(self):
        self.prompt_loader = PromptLoader()
    
    def synthesize_final_infographic(self, state):
        """Create final infographic image using image generation tool."""
        query = state.get("query", "")
        base_svg = state.get("svg_draft", "")
        subagent_svgs = state.get("subagent_results", {})
        style_guidelines = state.get("style_guidelines", {})
        subagent_metadata = state.get("subagent_metadata", {})
        
        composition_prompt = self.prompt_loader.load(
            "synthesizer_prompt.jinja",
            query=query,
            base_svg=base_svg,
            subagent_svgs=subagent_svgs,
            style_guidelines=style_guidelines,
            subagent_metadata=subagent_metadata
        )
        
        output_dir = state.get("output_dir", "outputs/current")
        
        from utils.reference_tracker import generate_references_file
        ref_path = generate_references_file(state, output_dir=output_dir)
        print(f"✓ References saved to: {ref_path}")
        
        final_image_path = generate_infographic_image(
            composition_prompt, 
            query, 
            output_dir,
            base_svg,
            subagent_svgs
        )
        
        state["final_image_path"] = final_image_path
        print(f"✓ Final infographic generated")
        
        return state


def create_synthesizer_node():
    synthesizer = Synthesizer()
    return synthesizer.synthesize_final_infographic

