from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False
    
    # Database Configuration
    database_url: str = "sqlite:///./llm_chat_agent.db"
    
    # ChromaDB Configuration
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_persist_directory: str = "./chroma_db"
    
    # Default LLM Configuration
    default_llm_provider: str = "azure_openai"
    default_llm_endpoint: Optional[str] = None
    default_llm_api_key: Optional[str] = None
    default_llm_model: str = "gpt-3.5-turbo"
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    
    class Config:
        env_file = ".env"

settings = Settings()