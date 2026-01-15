from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from utils.config_loader import ConfigLoader
class PromptLoader:
    def __init__(self, templates_dir: str = "prompts"):
        self.templates_dir = Path(templates_dir)
        self.config = ConfigLoader()
        self.env = Environment(
            loader=FileSystemLoader(self.templates_dir),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )
    
    def load(self, template_name: str, **kwargs) -> str:
        template = self.env.get_template(template_name)
        return template.render(config=self.config.config, **kwargs)
    
    def list_templates(self) -> list[str]:
        """List all available templates."""
        return [t.name for t in self.templates_dir.glob("*.jinja")]

