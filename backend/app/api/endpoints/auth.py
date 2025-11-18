"""
Authentication API endpoints
Handles user registration, login, token refresh, and logout
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.auth import (
    UserLogin,
    UserRegister,
    UserResponse,
    Token,
)
from app.schemas.user import User as UserSchema
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    """
    Register new user with organization

    Creates:
    - New organization
    - Admin user for the organization
    - Returns user info with access token

    Example:
    ```json
    {
        "email": "john@company.com",
        "password": "SecurePass123!",
        "full_name": "John Doe",
        "organization_name": "Company Inc",
        "organization_slug": "company-inc"
    }
    ```
    """
    return AuthService.register_user(db, user_data)


@router.post("/login", response_model=UserResponse)
def login(
    login_data: UserLogin,
    db: Session = Depends(get_db),
):
    """
    Login existing user

    Returns:
    - User information
    - Access token
    - Refresh token

    Example:
    ```json
    {
        "email": "john@company.com",
        "password": "SecurePass123!"
    }
    ```
    """
    return AuthService.login_user(db, login_data)


@router.post("/refresh", response_model=Token)
def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db),
):
    """
    Refresh access token using refresh token

    Pass refresh token to get a new access token

    Example:
    ```json
    {
        "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
    }
    ```
    """
    return AuthService.refresh_access_token(db, refresh_token)


@router.get("/me", response_model=UserSchema)
def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """
    Get current authenticated user information

    Requires:
    - Valid access token in Authorization header

    Returns:
    - User profile information
    """
    return current_user


@router.post("/logout")
def logout(
    current_user: User = Depends(get_current_user),
):
    """
    Logout current user

    Note: Since we're using JWT, logout is handled client-side
    by removing the token from storage. This endpoint is for
    future extensions (e.g., token blacklisting).

    Requires:
    - Valid access token in Authorization header
    """
    return {
        "message": "Successfully logged out",
        "user_id": current_user.id,
    }
