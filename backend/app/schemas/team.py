"""
Team schemas for request/response validation
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class TeamBase(BaseModel):
    """Base team schema"""
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None


class TeamCreate(TeamBase):
    """Team creation schema"""
    organization_id: int


class TeamUpdate(BaseModel):
    """Team update schema"""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None


class Team(TeamBase):
    """Team response schema"""
    id: int
    organization_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
