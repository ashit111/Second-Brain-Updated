"""
Application Configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional, List


class Settings(BaseSettings):
    """Application settings"""

    # App Info
    APP_NAME: str = "SOP Builder"
    VERSION: str = "2.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    # File Storage
    USE_LOCAL_STORAGE: bool = True

    # AWS S3 (Optional - only needed if USE_LOCAL_STORAGE=false)
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    S3_BUCKET_NAME: Optional[str] = None

    # AI Services
    ANTHROPIC_API_KEY: str
    OPENAI_API_KEY: Optional[str] = None  # Optional - only needed for voice transcription
    CLAUDE_MODEL: str = "claude-sonnet-4-5-20250929"

    # Gemini File Search (Alternative RAG)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    USE_GEMINI_FILE_SEARCH: bool = False  # Feature flag

    # Ollama (Offline LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"  # Lightweight model for offline use
    OLLAMA_TIMEOUT: int = 120  # seconds

    # ChromaDB (Offline Vector Store)
    CHROMADB_PERSIST_DIRECTORY: str = "./chromadb_data"
    CHROMADB_COLLECTION_NAME: str = "sop_embeddings_offline"

    # Pinecone (RAG Integration - Optional, only needed for online-proprietary mode)
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "sop-embeddings"
    PINECONE_DIMENSION: int = 384  # Must match RAG product
    PINECONE_METRIC: str = "cosine"  # Must match RAG product
    PINECONE_NAMESPACE: str = "production"  # Must match RAG product

    # Embeddings (RAG Integration)
    EMBEDDINGS_MODEL: str = "all-MiniLM-L6-v2"  # Must match RAG product
    EMBEDDINGS_DIMENSION: int = 384  # Must match RAG product

    # Chunking (RAG Integration)
    CHUNK_SIZE_WORDS: int = 800  # Must match RAG product
    CHUNK_OVERLAP_WORDS: int = 150  # Must match RAG product
    MIN_CHUNK_SIZE: int = 100

    # Quality Validation
    QUALITY_THRESHOLD: float = 0.90  # 90% minimum quality score
    AUTO_PUBLISH_THRESHOLD: float = 0.95

    # File Upload Limits
    MAX_AUDIO_SIZE_MB: int = 25
    MAX_PDF_SIZE_MB: int = 50
    MAX_WORD_SIZE_MB: int = 50
    MAX_TEXT_LENGTH: int = 50000

    # Redis (Optional)
    REDIS_URL: Optional[str] = None
    REDIS_TTL: int = 3600

    # Knowledge Bot Settings
    ACCESS_TOKEN: Optional[str] = None
    CLAUDE_TEMPERATURE: float = 0.1
    CLAUDE_MAX_TOKENS: int = 2000
    EMBEDDING_MODEL: Optional[str] = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    RETRIEVAL_TOP_K: int = 5
    SEMANTIC_CACHE_THRESHOLD: float = 0.95
    CONFIDENCE_THRESHOLD: float = 0.6
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True

    # Feature Flags
    ENABLE_CACHE: bool = True
    ENABLE_PROMPT_CACHING: bool = True
    ENABLE_DIAGRAMS: bool = True
    ENABLE_FEEDBACK: bool = True

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173,http://localhost:5174"
    CORS_ALLOW_CREDENTIALS: bool = True
    ALLOWED_HOSTS: str = "localhost,127.0.0.1"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS_ORIGINS string into list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Allow extra fields from .env without validation errors


settings = Settings()
