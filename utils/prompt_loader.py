from jinja2 import Environment, FileSystemLoader, select_autoescape

from utils.config_loader import ConfigLoader

_env = Environment(
    loader=FileSystemLoader("prompts"),
    autoescape=select_autoescape(['html', 'xml']),
    trim_blocks=True,
    lstrip_blocks=True,
)


def load_prompt(template_name: str, **kwargs) -> str:
    config = ConfigLoader()
    return _env.get_template(template_name).render(config=config.config, **kwargs)
