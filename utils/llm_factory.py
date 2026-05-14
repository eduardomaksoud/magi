from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from utils.config_loader import ConfigLoader


def create_llm(agent_type: str, max_tokens: int = 4096, temperature: float = 0.3):
    config = ConfigLoader()
    provider = config.get("agents", agent_type, "provider")
    model_name = config.get("agents", agent_type, "model")

    if not provider or not model_name:
        raise ValueError(
            f"Agent '{agent_type}' not configured. "
            f"Add [agents.{agent_type}] section with 'provider' and 'model' to config.toml"
        )

    if provider == "openai":
        api_key = config.get_api_key("openai")
        timeout = config.get("agents", agent_type, "timeout", default=600)
        if "o3" in model_name or "o1" in model_name:
            return ChatOpenAI(model=model_name, openai_api_key=api_key, max_tokens=max_tokens, timeout=timeout)
        return ChatOpenAI(model=model_name, openai_api_key=api_key, max_tokens=max_tokens, temperature=temperature, timeout=timeout)

    elif provider == "anthropic":
        api_key = config.get_api_key("anthropic")
        return ChatAnthropic(model=model_name, anthropic_api_key=api_key, max_tokens=max_tokens, temperature=temperature)

    elif provider == "google":
        api_key = config.get_api_key("google")
        return ChatGoogleGenerativeAI(model=model_name, google_api_key=api_key, max_output_tokens=max_tokens, temperature=temperature)

    else:
        raise ValueError(f"Unknown provider '{provider}' for agent '{agent_type}'. Use 'openai', 'anthropic', or 'google'")
