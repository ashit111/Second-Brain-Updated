"""
Organization/Instance Management Schemas
Pydantic models for organization API
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class OrganizationBase(BaseModel):
    """Base organization schema"""
    name: str = Field(..., min_length=2, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    plan: str = Field(default="starter", pattern="^(starter|professional|enterprise)$")
    is_active: bool = True
    max_users: int = Field(default=5, ge=1, le=1000)
    max_sops: int = Field(default=50, ge=1, le=10000)

    # Deployment Mode Configuration
    deployment_mode: str = Field(default="online", pattern="^(online|offline)$")
    rag_provider: str = Field(default="gemini", pattern="^(gemini|proprietary)$")
    vector_store_type: str = Field(default="pinecone", pattern="^(pinecone|chromadb)$")
    llm_provider: str = Field(default="claude", pattern="^(gemini|claude|ollama)$")


class OrganizationCreate(OrganizationBase):
    """Schema for creating organization with admin user"""
    admin_name: str = Field(..., min_length=2, max_length=255)
    admin_email: EmailStr
    admin_password: str = Field(..., min_length=8, max_length=100)


class OrganizationUpdate(BaseModel):
    """Schema for updating organization (all fields optional)"""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    plan: Optional[str] = Field(None, pattern="^(starter|professional|enterprise)$")
    is_active: Optional[bool] = None
    max_users: Optional[int] = Field(None, ge=1, le=1000)
    max_sops: Optional[int] = Field(None, ge=1, le=10000)

    # Deployment Mode Configuration (optional for updates)
    deployment_mode: Optional[str] = Field(None, pattern="^(online|offline)$")
    rag_provider: Optional[str] = Field(None, pattern="^(gemini|proprietary)$")
    vector_store_type: Optional[str] = Field(None, pattern="^(pinecone|chromadb)$")
    llm_provider: Optional[str] = Field(None, pattern="^(gemini|claude|ollama)$")


class OrganizationResponse(OrganizationBase):
    """Schema for organization response"""
    id: int
    slug: str
    created_at: datetime
    updated_at: datetime
    user_count: Optional[int] = None
    sop_count: Optional[int] = None
    admin_name: Optional[str] = None
    admin_email: Optional[str] = None

    class Config:
        from_attributes = True


class OrganizationListResponse(BaseModel):
    """Schema for listing organizations"""
    organizations: list[OrganizationResponse]
    total: int
    skip: int
    limit: int


class OrganizationStats(BaseModel):
    """Schema for organization statistics"""
    id: int
    name: str
    user_count: int
    sop_count: int
    published_sop_count: int
    storage_used_mb: float
    is_active: bool


class OrganizationActivate(BaseModel):
    """Schema for activating/deactivating organization"""
    is_active: bool


class DeploymentSettings(BaseModel):
    """Schema for deployment mode configuration"""
    deployment_mode: str = Field(..., pattern="^(online|offline)$")
    rag_provider: str = Field(..., pattern="^(gemini|proprietary)$")
    vector_store_type: str = Field(..., pattern="^(pinecone|chromadb)$")
    llm_provider: str = Field(..., pattern="^(gemini|claude|ollama)$")


class FeatureAvailability(BaseModel):
    """Schema for feature availability based on deployment mode"""
    can_create: bool = True
    can_ingest: bool = True
    can_update: bool = True  # False for Gemini mode
    can_query: bool = True
    supports_offline: bool = False  # True for offline mode
    llm_name: str  # "Gemini 2.5 Flash", "Claude Sonnet 4.5", "Llama 3.2 3B (Ollama)" or "Mock LLM"
    vector_store_name: str  # "Gemini File Search", "Pinecone", "ChromaDB"
    mode_description: str  # Human-readable description


class OrganizationWithFeatures(OrganizationResponse):
    """Organization response with feature availability"""
    features: FeatureAvailability
