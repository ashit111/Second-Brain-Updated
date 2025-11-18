"""
Authentication service for user registration, login, and token management
"""
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import re

from app.models.user import User
from app.models.organization import Organization
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    get_password_hash,
    verify_token,
)
from app.schemas.auth import UserLogin, UserRegister, UserResponse, Token


class AuthService:
    """Authentication service"""

    @staticmethod
    def create_slug(name: str) -> str:
        """Create URL-safe slug from organization name"""
        slug = name.lower()
        slug = re.sub(r'[^a-z0-9]+', '-', slug)
        slug = slug.strip('-')
        return slug

    @staticmethod
    def register_user(db: Session, user_data: UserRegister) -> UserResponse:
        """
        Register new user with organization

        Args:
            db: Database session
            user_data: User registration data

        Returns:
            UserResponse with access token

        Raises:
            HTTPException: If email already exists or organization slug is taken
        """
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # Create organization slug
        org_slug = user_data.organization_slug or AuthService.create_slug(
            user_data.organization_name
        )

        # Check if organization slug already exists
        existing_org = (
            db.query(Organization).filter(Organization.slug == org_slug).first()
        )
        if existing_org:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Organization slug '{org_slug}' is already taken",
            )

        # Create organization
        organization = Organization(
            name=user_data.organization_name,
            slug=org_slug,
            plan="starter",
            is_active=True,
            max_users=5,
            max_sops=50,
        )
        db.add(organization)
        db.commit()
        db.refresh(organization)

        # Create user
        user = User(
            email=user_data.email,
            full_name=user_data.full_name,
            hashed_password=get_password_hash(user_data.password),
            is_active=True,
            is_verified=False,
            organization_id=organization.id,
            role="admin",  # First user is admin
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # Generate tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)

        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            organization_id=user.organization_id,
            team_id=user.team_id,
            role=user.role,
            access_token=access_token,
            refresh_token=refresh_token,
        )

    @staticmethod
    def login_user(db: Session, login_data: UserLogin) -> UserResponse:
        """
        Authenticate user and return access token

        Args:
            db: Database session
            login_data: User login credentials

        Returns:
            UserResponse with access token

        Raises:
            HTTPException: If credentials are invalid
        """
        # Find user by email
        user = db.query(User).filter(User.email == login_data.email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        # Verify password
        if not verify_password(login_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        # Generate tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)

        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            organization_id=user.organization_id,
            team_id=user.team_id,
            role=user.role,
            access_token=access_token,
            refresh_token=refresh_token,
        )

    @staticmethod
    def refresh_access_token(db: Session, refresh_token: str) -> Token:
        """
        Generate new access token from refresh token

        Args:
            db: Database session
            refresh_token: Valid refresh token

        Returns:
            New access token

        Raises:
            HTTPException: If refresh token is invalid
        """
        # Verify refresh token
        payload = verify_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        # Verify user exists
        user = db.query(User).filter(User.id == int(user_id)).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        # Generate new access token
        new_access_token = create_access_token(subject=user.id)

        return Token(
            access_token=new_access_token,
            token_type="bearer",
        )

    @staticmethod
    def get_current_user_info(db: Session, user_id: int) -> Optional[User]:
        """
        Get user information by ID

        Args:
            db: Database session
            user_id: User ID

        Returns:
            User object or None
        """
        return db.query(User).filter(User.id == user_id).first()
