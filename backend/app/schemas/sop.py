"""
SOP schemas for request/response validation
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class SOPBase(BaseModel):
    """Base SOP schema"""
    title: str = Field(..., min_length=5, max_length=500)
    description: Optional[str] = None
    content: str = Field(..., min_length=10)


class SOPCreate(SOPBase):
    """SOP creation schema"""
    team_id: Optional[int] = None
    input_method: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SOPUpdate(BaseModel):
    """SOP update schema"""
    title: Optional[str] = Field(None, min_length=5, max_length=500)
    description: Optional[str] = None
    content: Optional[str] = Field(None, min_length=10)
    team_id: Optional[int] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SOP(SOPBase):
    """SOP response schema"""
    id: int
    organization_id: int
    team_id: Optional[int] = None
    creator_id: int
    status: str
    is_published_to_rag: bool
    quality_score: Optional[float] = None
    quality_scores: Optional[Dict[str, Any]] = None
    passed_quality_check: bool
    metadata: Optional[Dict[str, Any]] = Field(None, validation_alias="sop_metadata", serialization_alias="metadata")
    input_method: Optional[str] = None
    word_count: Optional[int] = None
    estimated_chunks: Optional[int] = None
    workflow_type: Optional[str] = None  # 'create', 'update', 'import'
    workflow_step: Optional[int] = None  # Current step index (0-4)
    workflow_completed: bool = False  # True when published to RAG
    created_at: datetime
    updated_at: datetime
    # Organization deployment info
    deployment_mode: Optional[str] = None
    rag_provider: Optional[str] = None
    organization_name: Optional[str] = None  # Organization/Instance name

    class Config:
        from_attributes = True
        populate_by_name = True
        arbitrary_types_allowed = True


class SOPChunkSchema(BaseModel):
    """SOP chunk schema"""
    id: int
    sop_id: int
    content: str
    chunk_index: int
    word_count: int
    pinecone_id: Optional[str] = None
    is_published: bool
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class SOPWithChunks(SOP):
    """SOP with chunks"""
    chunks: List[SOPChunkSchema] = []

    class Config:
        from_attributes = True
