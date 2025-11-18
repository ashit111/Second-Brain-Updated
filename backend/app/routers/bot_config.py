"""
Bot Configuration API
Endpoints for managing bot configuration settings
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.models.bot_config import BotConfiguration
from app.schemas.bot_config import (
    BotConfigResponse,
    BotConfigUpdate,
    BotConfigReset,
)

router = APIRouter(prefix="/bot-config", tags=["Bot Configuration"])


@router.get("", response_model=BotConfigResponse)
def get_bot_configuration(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: int = Depends(get_organization_context),
):
    """
    Get bot configuration for an organization
    Accessible by: Admin, Super Admin
    Super Admin can pass X-Organization-ID header to view config for a specific organization.
    """
    # Check if user is admin or super_admin
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access bot configuration",
        )

    # Get bot config for the organization
    bot_config = (
        db.query(BotConfiguration)
        .filter(BotConfiguration.organization_id == organization_id)
        .first()
    )

    if not bot_config:
        # Create default config if it doesn't exist
        bot_config = BotConfiguration(
            organization_id=organization_id,
            base_prompt="You are a helpful AI assistant for SOP Management. Provide accurate and concise answers based on the knowledge base.",
            tone="professional",
            response_format="detailed",
            context_retention=True,
            sensitive_topics_filtering=True,
            max_tokens=2000,
            temperature=0.7,
            top_p=0.9,
            advanced_settings={},
        )
        db.add(bot_config)
        db.commit()
        db.refresh(bot_config)

    return bot_config


@router.put("", response_model=BotConfigResponse)
def update_bot_configuration(
    config_update: BotConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: int = Depends(get_organization_context),
):
    """
    Update bot configuration for an organization
    Accessible by: Admin, Super Admin
    Super Admin can pass X-Organization-ID header to update config for a specific organization.
    """
    # Check if user is admin or super_admin
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update bot configuration",
        )

    # Get existing config
    bot_config = (
        db.query(BotConfiguration)
        .filter(BotConfiguration.organization_id == organization_id)
        .first()
    )

    if not bot_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot configuration not found",
        )

    # Update fields
    update_data = config_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(bot_config, field, value)

    db.commit()
    db.refresh(bot_config)

    return bot_config


@router.post("/reset", response_model=BotConfigResponse)
def reset_bot_configuration(
    reset_data: BotConfigReset,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: int = Depends(get_organization_context),
):
    """
    Reset bot configuration to default values
    Accessible by: Admin, Super Admin
    Super Admin can pass X-Organization-ID header to reset config for a specific organization.
    """
    # Check if user is admin or super_admin
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can reset bot configuration",
        )

    if not reset_data.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm reset action",
        )

    # Get existing config
    bot_config = (
        db.query(BotConfiguration)
        .filter(BotConfiguration.organization_id == organization_id)
        .first()
    )

    if not bot_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bot configuration not found",
        )

    # Reset to defaults
    bot_config.base_prompt = "You are a helpful AI assistant for SOP Management. Provide accurate and concise answers based on the knowledge base."
    bot_config.tone = "professional"
    bot_config.response_format = "detailed"
    bot_config.context_retention = True
    bot_config.sensitive_topics_filtering = True
    bot_config.max_tokens = 2000
    bot_config.temperature = 0.7
    bot_config.top_p = 0.9
    bot_config.advanced_settings = {}

    db.commit()
    db.refresh(bot_config)

    return bot_config
