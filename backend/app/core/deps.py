"""
FastAPI Dependencies
Reusable dependencies for authentication, database, etc.
"""
from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """
    Get current authenticated user from JWT token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Get current active user (additional validation)
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return current_user


def get_organization_context(
    x_organization_id: Optional[str] = Header(None, alias="X-Organization-ID"),
    current_user: User = Depends(get_current_user),
) -> Optional[int]:
    """
    Get organization context for Super Admin

    Super Admin can pass X-Organization-ID header to view data for a specific organization.
    If Super Admin doesn't pass the header, returns None (view all organizations).
    Regular users and admins always use their own organization_id.

    Returns:
        organization_id (Optional[int]): The organization ID to use for filtering data, or None for all
    """
    import logging
    logger = logging.getLogger(__name__)

    # Super Admin can switch context or view all
    if current_user.role == "super_admin":
        logger.info(f"[DEPS] Super admin request, X-Organization-ID header: {x_organization_id}")
        if x_organization_id:
            try:
                org_id = int(x_organization_id)
                logger.info(f"[DEPS] Returning organization_id: {org_id}")
                return org_id
            except (ValueError, TypeError):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid X-Organization-ID header value",
                )
        # Super admin with no header = view all organizations
        logger.info("[DEPS] No X-Organization-ID header, returning None")
        return None

    # Regular users and admins use their own organization
    logger.info(f"[DEPS] Non-super-admin, returning user org: {current_user.organization_id}")
    return current_user.organization_id
