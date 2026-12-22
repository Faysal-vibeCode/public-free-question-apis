"""Application configuration powered by Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables with OPENQUIZ_ prefix."""

    model_config = SettingsConfigDict(
        env_prefix="OPENQUIZ_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    default_provider: str = "auto"

    # OpenAI / OpenRouter / OpenAI-compatible
    openai_api_key: SecretStr | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # Local Ollama (OpenAI-compatible endpoint)
    ollama_base_url: str | None = None
    ollama_model: str = "llama3.2"

    # Anthropic Claude
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-3-5-sonnet-latest"

    # Google Gemini
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.5-flash"

    # Question bank, exports, fonts, and API CORS
    database_path: str = "openquizforge.db"
    export_base_dir: str | None = None
    pdf_font_path: str | None = None
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    def available_providers(self) -> list[str]:
        """Return configured providers; offline engine is always available."""
        providers = ["offline"]
        if self.openai_api_key and self.openai_api_key.get_secret_value():
            providers.append("openai")
        if self.ollama_base_url:
            providers.append("ollama")
        if self.anthropic_api_key and self.anthropic_api_key.get_secret_value():
            providers.append("anthropic")
        if self.gemini_api_key and self.gemini_api_key.get_secret_value():
            providers.append("gemini")
        return providers


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime Settings instance."""
    return Settings()
