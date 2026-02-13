from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    openai_api_key: str = ""
    llm_provider: str = "openai"
    chroma_persist_directory: str = "./chroma_db"
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    return Settings()
