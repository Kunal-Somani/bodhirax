from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    HOST: str = "127.0.0.1"   # local-first: never expose to network by default
    PORT: int = 8000
    DATABASE_PATH: str = "bodhirax.db"
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"

    # Concurrency limits per provider (semaphore bounds)
    CONCURRENCY_OLLAMA: int = 8
    CONCURRENCY_OPENAI: int = 3
    CONCURRENCY_ANTHROPIC: int = 3
    CONCURRENCY_GROQ: int = 5
    CONCURRENCY_HUGGINGFACE: int = 2


settings = Settings()