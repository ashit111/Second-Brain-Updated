"""
Configuration management for Second Brain Knowledge Bot
Loads settings from environment variables
"""

from typing import List
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    app_name: str = "Second Brain Platform API"
    app_version: str = "2.0.0"
    version: str = "2.0.0"  # Alias for Knowledge Base Builder
    environment: str = "development"

    # API Keys
    anthropic_api_key: str
    pinecone_api_key: str
    openai_api_key: str = ""  # Optional for Whisper
    gemini_api_key: str = ""  # Google Gemini File Search

    # Authentication (Knowledge Bot)
    access_token: str  # Token for API authentication

    # Authentication (SOP Builder - JWT)
    secret_key: str = "your_super_secret_jwt_key_change_this_in_production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Database (SOP Builder)
    database_url: str = "sqlite:///./sop_builder.db"

    # Pinecone
    pinecone_index_name: str = "sop-embeddings"
    pinecone_environment: str = "us-east-1"
    pinecone_dimension: int = 384  # SOP Builder alias

    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_ttl: int = 3600  # 1 hour

    # LLM Settings (Claude)
    claude_model: str = "claude-sonnet-4-5-20250929"
    claude_temperature: float = 0.1
    claude_max_tokens: int = 2000

    # Embedding Settings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    embeddings_model: str = "all-MiniLM-L6-v2"  # SOP Builder alias
    embeddings_dimension: int = 384  # SOP Builder alias

    # SOP Builder Settings
    chunk_size_words: int = 300
    chunk_overlap_words: int = 50
    quality_threshold: float = 0.90
    api_v1_prefix: str = "/api/v1"

    # RAG Settings
    retrieval_top_k: int = 5
    semantic_cache_threshold: float = 0.95
    confidence_threshold: float = 0.6

    # Server Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    cors_allow_credentials: bool = True

    # AWS / Storage (SOP Builder)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket_name: str = ""
    use_local_storage: bool = True

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    # Monitoring (Optional)
    langsmith_api_key: str = ""
    langsmith_project: str = "second-brain-kb"

    # Gemini Settings
    gemini_model: str = "gemini-2.5-flash"
    use_gemini_file_search: bool = False  # Feature flag for Gemini File Search

    # Feature Flags
    enable_cache: bool = True
    enable_prompt_caching: bool = True
    enable_diagrams: bool = True
    enable_feedback: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins into a list"""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Convenience function
settings = get_settings()
