"""
User Model
Handles authentication and user management
"""
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class User(BaseModel):
    """User model with authentication support"""

    __tablename__ = "users"

    # Basic Info
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    mobile_number = Column(String(20), nullable=True)
    hashed_password = Column(String(255), nullable=False)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)

    # Organization & Team
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    # Role (RBAC: super_admin, admin, user)
    role = Column(String(50), default="user", nullable=False)  # super_admin, admin, user

    # Relationships
    organization = relationship("Organization", back_populates="users")
    team = relationship("Team", back_populates="members")
    sops_created = relationship("SOP", back_populates="creator", foreign_keys="SOP.creator_id")

    def __repr__(self):
        return f"<User {self.email}>"
