"""Factory for creating LLM instances based on configured provider."""

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from utils.config_loader import ConfigLoader


def create_llm(agent_type: str, max_tokens: int = 4096, temperature: float = 0.3):
    """
    Create an LLM instance based on the active provider in config.
    
    Args:
        agent_type: Type of agent (style_interpreter, orchestrator, subagent)
        max_tokens: Maximum tokens for response
        temperature: Sampling temperature
    
    Returns:
        Configured LLM instance (ChatOpenAI or ChatAnthropic)
    """
    config = ConfigLoader()
    provider = config.get("provider", "active")
    
    if provider == "openai":
        models_config = config.config["models"]["openai"]
        model_name = models_config.get(agent_type)
        api_key = config.get("api", "openai_api_key")
        
        # Reasoning models (o1, o3) don't support temperature
        if "o3" in model_name or "o1" in model_name:
            return ChatOpenAI(
                model=model_name,
                openai_api_key=api_key,
                max_tokens=max_tokens
            )
        else:
            return ChatOpenAI(
                model=model_name,
                openai_api_key=api_key,
                max_tokens=max_tokens,
                temperature=temperature
            )
    
    elif provider == "anthropic":
        models_config = config.config["models"]["anthropic"]
        model_name = models_config.get(agent_type)
        api_key = config.get("api", "anthropic_api_key")
        
        return ChatAnthropic(
            model=model_name,
            anthropic_api_key=api_key,
            max_tokens=max_tokens,
            temperature=temperature
        )
    
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'openai' or 'anthropic'")

