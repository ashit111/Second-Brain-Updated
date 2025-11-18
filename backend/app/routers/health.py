"""
Health check endpoint
"""

from fastapi import APIRouter
from typing import Dict
import logging

from app.services.cache import cache_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check() -> Dict:
    """
    Health check endpoint

    Returns:
        Health status
    """
    # Check Redis connection
    redis_healthy = await cache_service.health_check()

    return {
        "status": "healthy",
        "service": "Second Brain Knowledge Bot API",
        "version": "1.0.0",
        "redis": "connected" if redis_healthy else "disconnected (caching disabled)"
    }
