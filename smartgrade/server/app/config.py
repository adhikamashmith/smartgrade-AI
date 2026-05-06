from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration loaded from environment variables"""
    
    # MongoDB
    mongo_uri: str = "mongodb://localhost:27017"
    database_name: str = "smartgrade_db"
    
    # Google Gemini API
    gemini_api_key: str
    
    # JWT Configuration
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days
    
    # ChromaDB
    chroma_persist_directory: str = "./chroma_db"
    
    # Server
    port: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
