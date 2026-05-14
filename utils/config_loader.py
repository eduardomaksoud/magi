from pathlib import Path
from typing import Any

import toml


class ConfigLoader:
    _overrides: dict[str, Any] = {}

    def __init__(self, config_path: str = "config.toml"):
        self.config_path = Path(config_path)
        self._config = None

    @classmethod
    def set_override(cls, *keys: str, value: Any):
        key_path = ".".join(keys)
        cls._overrides[key_path] = value

    @classmethod
    def clear_overrides(cls):
        cls._overrides = {}

    @property
    def config(self) -> dict[str, Any]:
        if self._config is None:
            if not self.config_path.exists():
                raise FileNotFoundError(
                    f"Configuration file not found: {self.config_path}\n"
                    f"Please copy config.example.toml to config.toml and add your API key."
                )
            self._config = toml.load(self.config_path)
        return self._config

    def get(self, *keys: str, default: Any = None) -> Any:
        key_path = ".".join(keys)
        if key_path in self._overrides:
            return self._overrides[key_path]
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key, default)
            else:
                return default
        return value

    def get_api_key(self, provider: str | None = None) -> str:
        if provider is None:
            provider = self.get("provider", "active")

        if provider == "openai":
            api_key = self.get("api", "openai_api_key")
            if not api_key or api_key.startswith("your_"):
                raise ValueError("OpenAI API key not configured. Please add your OpenAI API key to config.toml")
        elif provider == "anthropic":
            api_key = self.get("api", "anthropic_api_key")
            if not api_key or api_key.startswith("your_"):
                raise ValueError("Anthropic API key not configured. Please add your Anthropic API key to config.toml")
        elif provider == "google":
            api_key = self.get("api", "google_api_key")
            if not api_key or api_key.startswith("your_"):
                raise ValueError("Google API key not configured. Please add your Google API key to config.toml")
        else:
            raise ValueError(f"Unknown provider: {provider}")

        return api_key
