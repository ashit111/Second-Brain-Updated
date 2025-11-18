"""
Bot Configuration Model
Stores bot behavior settings per organization/instance
"""
from sqlalchemy import Column, Integer, String, Boolean, Float, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class BotConfiguration(BaseModel):
    """Bot configuration settings per organization"""

    __tablename__ = "bot_configurations"

    # Foreign Keys
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, unique=True)

    # Base Prompt
    base_prompt = Column(Text, nullable=False, default="You are a helpful AI assistant for SOP Management. Provide accurate and concise answers based on the knowledge base.")

    # Personality & Tone
    tone = Column(String(50), default="professional", nullable=False)  # professional, friendly, formal, casual, technical
    response_format = Column(String(50), default="detailed", nullable=False)  # concise, detailed, step-by-step

    # Behavior Settings
    context_retention = Column(Boolean, default=True, nullable=False)
    sensitive_topics_filtering = Column(Boolean, default=True, nullable=False)

    # AI Model Parameters
    max_tokens = Column(Integer, default=2000, nullable=False)
    temperature = Column(Float, default=0.7, nullable=False)
    top_p = Column(Float, default=0.9, nullable=False)

    # Additional Settings (JSON for flexibility)
    advanced_settings = Column(JSON, default={})

    # Relationships
    organization = relationship("Organization", back_populates="bot_config")

    def __repr__(self):
        return f"<BotConfiguration org_id={self.organization_id}>"
