"""
SOP Model
Core model for Standard Operating Procedures with RAG integration support
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, Float, Boolean, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class SOP(BaseModel):
    """
    SOP Model with RAG integration support

    CRITICAL: metadata field MUST match RAG product schema for seamless integration
    """

    __tablename__ = "sops"

    # Basic Info
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)  # Full HTML content from Tiptap editor

    # Organization & Team
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Status
    status = Column(String(50), default="draft", nullable=False)  # draft, published, archived
    is_published_to_rag = Column(Boolean, default=False, nullable=False)

    # Quality Validation (90% threshold)
    quality_score = Column(Float, nullable=True)  # Overall score 0.0-1.0
    quality_scores = Column(JSON, nullable=True)  # Detailed 5-dimension scores
    """
    quality_scores format:
    {
        "overall": 0.92,
        "completeness": {"score": 0.90, "weight": 0.30},
        "clarity": {"score": 0.95, "weight": 0.25},
        "actionability": {"score": 0.88, "weight": 0.20},
        "structure": {"score": 0.93, "weight": 0.15},
        "grammar": {"score": 0.94, "weight": 0.10}
    }
    """
    passed_quality_check = Column(Boolean, default=False, nullable=False)

    # RAG Integration Metadata
    # CRITICAL: This MUST match the RAG product schema exactly
    # Using 'sop_metadata' instead of 'metadata' (reserved by SQLAlchemy)
    sop_metadata = Column(JSON, nullable=True)
    """
    sop_metadata format (MUST match RAG product):
    {
        "team": "Engineering",
        "category": "Deployment",
        "keywords": ["docker", "kubernetes", "deployment"],
        "version": "1.0",
        "access_level": "team",
        "total_chunks": 5,
        "sop_id": 123,
        "organization_id": 1,
        "embedding_model": "all-MiniLM-L6-v2",
        "embedding_dimension": 384
    }
    """

    # Input Source Tracking
    input_method = Column(String(50), nullable=True)  # voice, pdf, word, url, text

    # RAG Publishing
    pinecone_ids = Column(JSON, nullable=True)  # List of Pinecone vector IDs for this SOP (legacy)
    rag_published_at = Column(JSON, nullable=True)  # Timestamp when published to RAG

    # Gemini File Search Integration
    gemini_store_id = Column(String(500), nullable=True)  # Gemini File Search store (corpus) ID
    gemini_file_ids = Column(JSON, nullable=True)  # Gemini file IDs {"pdf": "file_id", "chunks": ["id1"]}

    # Word Count (for chunking reference)
    word_count = Column(Integer, nullable=True)
    estimated_chunks = Column(Integer, nullable=True)

    # Workflow State Tracking
    workflow_type = Column(String(50), nullable=True)  # create, update, import
    workflow_step = Column(Integer, nullable=True)  # Current step index (0-4)
    workflow_completed = Column(Boolean, default=False, nullable=False)  # True when RAG published

    # Relationships
    organization = relationship("Organization", back_populates="sops")
    team = relationship("Team", back_populates="sops")
    creator = relationship("User", back_populates="sops_created", foreign_keys=[creator_id])
    input_sources = relationship("InputSource", back_populates="sop", cascade="all, delete-orphan")
    chunks = relationship("SOPChunk", back_populates="sop", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<SOP {self.title}>"
