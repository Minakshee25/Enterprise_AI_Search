from dotenv import load_dotenv
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

# Export .env into os.environ so libraries that read env vars directly
# (LangSmith: LANGSMITH_TRACING / LANGSMITH_API_KEY / LANGSMITH_PROJECT) see them.
load_dotenv(".env")



class Settings(BaseSettings):
    database_url: str

    entra_tenant_id: str
    entra_api_client_id: str

    milvus_uri: str
    redis_url: str

    tavily_api_key: str | None = None

    # ollama_base_url: str = (
    #     "http://localhost:11434"
    # )

    llm_provider: str = "ollama"
    llm_model: str = "qwen2.5:3b"
    llm_base_url: str = "http://localhost:11434"
    llm_api_key: str = "dummy"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    embedding_model: str = "nomic-embed-text"
    embedding_base_url: str = "http://localhost:11434"


settings = Settings()