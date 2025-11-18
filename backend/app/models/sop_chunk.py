"""
SOPChunk Model
Stores chunked content with embeddings for RAG integration
CRITICAL: This MUST match RAG product format exactly
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, JSON, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class SOPChunk(BaseModel):
    """
    SOP Chunk model with embeddings for RAG integration

    CRITICAL: Embedding dimension MUST be 384 to match RAG product (all-MiniLM-L6-v2)
    CRITICAL: Metadata format MUST match RAG product schema
    """

    __tablename__ = "sop_chunks"

    # SOP Reference
    sop_id = Column(Integer, ForeignKey("sops.id"), nullable=False)

    # Chunk Content
    content = Column(Text, nullable=False)  # Chunked text (800 words, 150 overlap)
    chunk_index = Column(Integer, nullable=False)  # Position in sequence (0, 1, 2, ...)

    # Word Count
    word_count = Column(Integer, nullable=False)

    # Embedding Vector (384 dimensions - MUST match RAG product)
    # Using JSON for SQLite compatibility - stores as array of floats
    embedding = Column(JSON, nullable=True)  # 384-dimensional vector from all-MiniLM-L6-v2

    # Pinecone Integration
    pinecone_id = Column(String(255), unique=True, index=True, nullable=True)  # Unique ID in Pinecone
    pinecone_namespace = Column(String(100), default="production", nullable=False)  # MUST match RAG product

    # RAG Metadata (MUST match RAG product schema)
    # Using 'chunk_metadata' instead of 'metadata' (reserved by SQLAlchemy)
    chunk_metadata = Column(JSON, nullable=True)
    """
    chunk_metadata format (MUST match RAG product exactly):
    {
        "sop_id": 123,
        "sop_title": "Docker Deployment Guide",
        "chunk_index": 0,
        "total_chunks": 5,
        "team": "Engineering",
        "category": "Deployment",
        "keywords": ["docker", "kubernetes", "deployment"],
        "version": "1.0",
        "access_level": "team",
        "organization_id": 1,
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-15T10:30:00Z",
        "word_count": 800,
        "embedding_model": "all-MiniLM-L6-v2",
        "embedding_dimension": 384
    }
    """

    # Publishing Status
    is_published = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime, nullable=True)

    # Relationships
    sop = relationship("SOP", back_populates="chunks")

    def __repr__(self):
        return f"<SOPChunk {self.chunk_index} of SOP {self.sop_id}>"
