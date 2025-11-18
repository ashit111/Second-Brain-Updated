"""
Team Model
Organizes users within an organization
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Team(BaseModel):
    """Team model for organizing users"""

    __tablename__ = "teams"

    # Basic Info
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Organization
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # Relationships
    organization = relationship("Organization", back_populates="teams")
    members = relationship("User", back_populates="team")
    sops = relationship("SOP", back_populates="team")

    def __repr__(self):
        return f"<Team {self.name}>"
