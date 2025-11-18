"""
Organization Model
Represents customer organizations
"""
from sqlalchemy import Column, String, Boolean, Integer
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Organization(BaseModel):
    """Organization model for multi-tenancy"""

    __tablename__ = "organizations"

    # Basic Info
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, index=True, nullable=False)

    # Contact
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)

    # Subscription (simplified)
    plan = Column(String(50), default="starter", nullable=False)  # starter, professional, enterprise
    is_active = Column(Boolean, default=True, nullable=False)

    # Limits
    max_users = Column(Integer, default=5, nullable=False)
    max_sops = Column(Integer, default=50, nullable=False)

    # Gemini File Search Integration
    gemini_store_id = Column(String(500), nullable=True)  # Organization's Gemini File Search store ID

    # Deployment Mode Configuration
    deployment_mode = Column(
        String(50),
        default="online",
        nullable=False
    )  # online, offline
    rag_provider = Column(
        String(50),
        default="gemini",
        nullable=False
    )  # gemini, proprietary (for online), always proprietary for offline
    vector_store_type = Column(
        String(50),
        default="pinecone",
        nullable=False
    )  # pinecone (online), chromadb (offline)
    llm_provider = Column(
        String(50),
        default="claude",
        nullable=False
    )  # claude, gemini (online), ollama (offline)

    # Relationships with cascade delete
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    teams = relationship("Team", back_populates="organization", cascade="all, delete-orphan")
    sops = relationship("SOP", back_populates="organization", cascade="all, delete-orphan")
    bot_config = relationship("BotConfiguration", back_populates="organization", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Organization {self.name}>"
