"""
InputSource Model
Tracks all input sources used to create an SOP
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class InputSource(BaseModel):
    """
    Input Source model for tracking voice, PDF, Word, URL, and text inputs
    """

    __tablename__ = "input_sources"

    # SOP Reference (nullable initially, linked after SOP creation)
    sop_id = Column(Integer, ForeignKey("sops.id"), nullable=True)

    # Input Type
    input_type = Column(String(50), nullable=False)  # voice, pdf, word, url, text

    # Source Data
    original_filename = Column(String(500), nullable=True)  # For files
    s3_key = Column(String(500), nullable=True)  # S3 path for uploaded files
    url = Column(Text, nullable=True)  # For URL input

    # Extracted Content
    raw_content = Column(Text, nullable=True)  # Raw extracted text
    transcription = Column(Text, nullable=True)  # For voice input (Whisper output)

    # Processing Metadata
    processing_status = Column(String(50), default="pending", nullable=False)  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)

    # File Metadata
    file_size = Column(Integer, nullable=True)  # In bytes
    file_type = Column(String(100), nullable=True)  # MIME type

    # Voice-specific Metadata
    audio_duration = Column(Integer, nullable=True)  # In seconds

    # URL-specific Metadata
    scraped_metadata = Column(JSON, nullable=True)
    """
    scraped_metadata format:
    {
        "title": "Page Title",
        "description": "Meta description",
        "author": "Author name",
        "published_date": "2024-01-15",
        "word_count": 1500
    }
    """

    # Relationships
    sop = relationship("SOP", back_populates="input_sources")

    def __repr__(self):
        return f"<InputSource {self.input_type} for SOP {self.sop_id}>"
