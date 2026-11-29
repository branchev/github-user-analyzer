from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    github_api_base_url: str = 'https://api.github.com'
    github_api_token: SecretStr | None = None
    github_api_timeout: float = Field(default=10.0, gt=0)

    github_rate_limit: int = Field(default=60, gt=0)
    github_rate_limit_window: int = Field(default=3600, gt=0)

    cors_allowed_origins: list[str] = Field(
            default_factory=lambda: ['http://localhost:4200'],
        )

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        env_ignore_empty=True,
    )
