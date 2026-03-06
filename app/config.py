"""Configuration management for the Cyber Ireland Report Query System."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings."""
    
    # PDF Configuration
    PDF_PATH: str = "State-of-the-Cyber-Security-Sector-in-Ireland-2022-Report.pdf"
    
    # Embedding Configuration
    EMBEDDING_MODEL: str = "bge-large-en"  # Local model, no API key needed. Alternative: "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1024  # BGE-large-en dimension (1536 for OpenAI text-embedding-3-small)
    
    # Vector Database Configuration
    VECTOR_DB_TYPE: str = "chroma"  # chroma, weaviate, faiss
    CHROMA_DB_PATH: str = "./data/processed/chroma_db"
    COLLECTION_NAME: str = "cyber_ireland_2022"
    
    # LLM Configuration
    LLM_PROVIDER: str = "gemini"  # openai, anthropic, gemini, local
    LLM_MODEL: str = "gemini-2.5-flash"  # Options: "gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"
    LLM_TEMPERATURE: float = 0.0  # Deterministic reasoning
    LLM_MAX_TOKENS: int = 2000
    
    # API Keys (set via environment variables)
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    
    # Retrieval Configuration
    TOP_K_RETRIEVAL: int = 5
    RERANK_ENABLED: bool = False
    
    # Chunking Configuration
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "./logs"
    TRACE_FILE: str = "./logs/execution_traces.json"
    
    # FastAPI Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

# Set API keys from environment if not in .env
if not settings.OPENAI_API_KEY:
    settings.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not settings.ANTHROPIC_API_KEY:
    settings.ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not settings.GEMINI_API_KEY:
    settings.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyB5J2hU4bSF2qiw9ki2UIBwKAFM3Mk-ZTk")

