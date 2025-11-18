"""
Bot Configuration Schemas
Pydantic models for bot configuration API
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class BotConfigBase(BaseModel):
    """Base bot configuration schema"""
    base_prompt: str = Field(..., min_length=10, max_length=5000)
    tone: str = Field(default="professional", pattern="^(professional|friendly|formal|casual|technical)$")
    response_format: str = Field(default="detailed", pattern="^(concise|detailed|step-by-step)$")
    context_retention: bool = True
    sensitive_topics_filtering: bool = True
    max_tokens: int = Field(default=2000, ge=100, le=4000)
    temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    advanced_settings: Dict[str, Any] = Field(default_factory=dict)


class BotConfigCreate(BotConfigBase):
    """Schema for creating bot configuration"""
    organization_id: int


class BotConfigUpdate(BaseModel):
    """Schema for updating bot configuration (all fields optional)"""
    base_prompt: Optional[str] = Field(None, min_length=10, max_length=5000)
    tone: Optional[str] = Field(None, pattern="^(professional|friendly|formal|casual|technical)$")
    response_format: Optional[str] = Field(None, pattern="^(concise|detailed|step-by-step)$")
    context_retention: Optional[bool] = None
    sensitive_topics_filtering: Optional[bool] = None
    max_tokens: Optional[int] = Field(None, ge=100, le=4000)
    temperature: Optional[float] = Field(None, ge=0.0, le=1.0)
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0)
    advanced_settings: Optional[Dict[str, Any]] = None


class BotConfigResponse(BotConfigBase):
    """Schema for bot configuration response"""
    id: int
    organization_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BotConfigReset(BaseModel):
    """Schema for resetting bot configuration to defaults"""
    confirm: bool = Field(..., description="Must be True to confirm reset")
