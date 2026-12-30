"""Creates the LLM and embedding clients. This is the only file that knows the provider."""
import os
from functools import lru_cache

from langchain_core.rate_limiters import InMemoryRateLimiter

from agent import config

# The free tier allows about 15 requests a minute, so stay just below it.
limiter = InMemoryRateLimiter(requests_per_second=0.2, check_every_n_seconds=0.1, max_bucket_size=3)

# LangChain's Gemini class tries 6 times with no timeout by default. Two short attempts suit a live call.
LIMITS = {"timeout": 15, "max_retries": 2}


def chat_model(name):
    if config.setting("LLM_PROVIDER", "gemini") == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(model=name, temperature=0, rate_limiter=limiter, **LIMITS)
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=name, rate_limiter=limiter, api_key=config.setting("GOOGLE_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL") or None, **LIMITS)  # LLM_BASE_URL is used by the failure demo


@lru_cache
def structured_model(schema):
    """An LLM that answers in the given JSON format. If the main model fails, the backup model is tried."""
    names = [config.setting("LLM_MODEL", "gemini-3.5-flash-lite"), os.getenv("LLM_BACKUP_MODEL")]
    main, *backup = [chat_model(name).with_structured_output(schema, method="json_schema") for name in names if name]
    return main.with_fallbacks(backup) if backup else main


@lru_cache
def embedding_model():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    return GoogleGenerativeAIEmbeddings(
        model=config.setting("EMBEDDING_MODEL", "gemini-embedding-001"),
        google_api_key=config.setting("GOOGLE_API_KEY"))
