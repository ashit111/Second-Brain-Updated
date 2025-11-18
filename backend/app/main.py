"""
FastAPI application for Second Brain Knowledge Bot
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import settings
from app.services.cache import cache_service
from app.utils.logging import setup_logging

# Setup logging
setup_logging(level="INFO")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    logger.info("Starting Second Brain Knowledge Bot API...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Claude Model: {settings.claude_model}")
    logger.info(f"Embedding Model: {settings.embedding_model}")
    logger.info(f"Pinecone Index: {settings.pinecone_index_name}")

    # Connect to cache (Redis or in-memory fallback)
    await cache_service.connect()
    if cache_service.use_memory_fallback:
        logger.info("Cache: Using in-memory fallback (cache cleared on restart)")
    else:
        logger.info("Cache: Connected to Redis successfully")

    logger.info("Second Brain Knowledge Bot API started successfully!")

    yield

    # Shutdown
    logger.info("Shutting down Second Brain Knowledge Bot API...")

    # Disconnect from Redis
    try:
        await cache_service.disconnect()
        logger.info("Disconnected from Redis")
    except Exception as e:
        logger.error(f"Error disconnecting from Redis: {e}")

    logger.info("Second Brain Knowledge Bot API shut down successfully!")


# Create FastAPI app
app = FastAPI(
    title="Second Brain Platform API - Knowledge Base Builder & Bot",
    description="Unified API for AI-powered knowledge base creation, validation, and intelligent querying with Second Brain",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Second Brain Knowledge Bot API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/api/docs"
    }


# Import and include routers
from app.routers import query, health, bot_config, organizations
from app.api.endpoints import auth, sops, input, ai, rag, user_management

# Second Brain Knowledge Bot routes (query & health)
app.include_router(query.router, prefix="/api/v1", tags=["query"])
app.include_router(health.router, prefix="/api/v1", tags=["health"])

# SOP Builder routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(user_management.router, prefix="/api/v1/users", tags=["User Management"])
app.include_router(sops.router, prefix="/api/v1/sops", tags=["SOPs"])
app.include_router(input.router, prefix="/api/v1/input", tags=["Input Processing"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["AI Generation"])
app.include_router(rag.router, prefix="/api/v1/rag", tags=["RAG Integration"])

# Multi-tenancy routes
app.include_router(bot_config.router, prefix="/api/v1", tags=["Bot Configuration"])
app.include_router(organizations.router, prefix="/api/v1", tags=["Organizations"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
