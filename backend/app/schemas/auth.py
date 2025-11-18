"""
Authentication schemas for request/response validation
"""
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    """JWT token response"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """JWT token payload"""
    sub: Optional[int] = None
    type: Optional[str] = None


class UserLogin(BaseModel):
    """User login request"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)


class UserRegister(BaseModel):
    """User registration request"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    organization_name: str = Field(..., min_length=2, max_length=255)
    organization_slug: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john@company.com",
                "password": "SecurePass123!",
                "full_name": "John Doe",
                "organization_name": "Company Inc",
                "organization_slug": "company-inc",
            }
        }


class UserResponse(BaseModel):
    """User response with token"""
    id: int
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    organization_id: int
    team_id: Optional[int] = None
    role: str
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"

    class Config:
        from_attributes = True
