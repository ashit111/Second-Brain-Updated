"""
Authentication middleware for Spinach Knowledge Bot
Token-based authentication for API endpoints
"""

from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer()


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> str:
    """
    Verify the bearer token from request headers

    Args:
        credentials: HTTP Authorization credentials

    Returns:
        The verified token string

    Raises:
        HTTPException: If token is invalid or missing
    """
    token = credentials.credentials

    if not token:
        logger.warning("Authentication attempt with missing token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if token != settings.access_token:
        logger.warning(f"Authentication attempt with invalid token: {token[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.debug("Token verified successfully")
    return token


async def get_current_token(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> str:
    """
    Dependency to get and verify current authentication token
    Use this in FastAPI route dependencies

    Args:
        credentials: HTTP Authorization credentials

    Returns:
        The verified token string

    Example:
        @router.get("/protected")
        async def protected_route(token: str = Depends(get_current_token)):
            return {"message": "Access granted"}
    """
    return await verify_token(credentials)
