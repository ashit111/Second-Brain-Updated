"""
User Management schemas for RBAC
"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_serializer


class CreateAdminRequest(BaseModel):
    """Request schema for Super Admin to create Admin"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    organization_id: int

    class Config:
        json_schema_extra = {
            "example": {
                "email": "admin@company.com",
                "password": "SecurePass123!",
                "full_name": "Admin User",
                "organization_id": 1
            }
        }


class CreateUserRequest(BaseModel):
    """Request schema for Admin to create User"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    mobile_number: Optional[str] = Field(None, max_length=20)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@company.com",
                "password": "SecurePass123!",
                "full_name": "Regular User",
                "mobile_number": "+1234567890"
            }
        }


class UserListResponse(BaseModel):
    """Response schema for listing users"""
    id: int
    email: str
    full_name: str
    mobile_number: Optional[str] = None
    role: str
    is_active: bool
    organization_id: int
    created_at: datetime

    @field_serializer('created_at')
    def serialize_created_at(self, value: datetime) -> str:
        """Serialize datetime to ISO format string"""
        return value.isoformat() if value else ""

    class Config:
        from_attributes = True


class UsersListResponse(BaseModel):
    """Response schema for paginated user list"""
    total: int
    users: List[UserListResponse]
