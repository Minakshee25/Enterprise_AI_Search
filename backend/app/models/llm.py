from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from app.config import settings

def get_llm():

    if settings.llm_provider == "ollama":
        return ChatOllama(
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            temperature=0,
        )

    if settings.llm_provider == "vllm":
        return ChatOpenAI(
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            temperature=0,
        )

    raise ValueError(
        f"Unknown LLM provider: "
        f"{settings.llm_provider}"
    )