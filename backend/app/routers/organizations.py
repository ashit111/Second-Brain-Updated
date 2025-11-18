"""
Organization/Instance Management API
Endpoints for managing organizations (Super Admin only)
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
import re

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import get_password_hash
from app.models.user import User
from app.models.organization import Organization
from app.models.sop import SOP
from app.models.bot_config import BotConfiguration
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
    OrganizationListResponse,
    OrganizationActivate,
    DeploymentSettings,
    FeatureAvailability,
    OrganizationWithFeatures,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


def require_super_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require super admin access"""
    if current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super admins can access this endpoint",
        )
    return current_user


def create_slug(name: str) -> str:
    """Create URL-friendly slug from organization name"""
    slug = name.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    return slug


@router.get("", response_model=OrganizationListResponse)
def list_organizations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    List all client organizations with statistics
    Super Admin only

    Note: Excludes the Super Admin's own organization from the list,
    as this page is for managing client organizations only.
    """
    # Exclude Super Admin's own organization from the list
    # Only show client organizations
    query = db.query(Organization).filter(
        Organization.id != current_user.organization_id
    )

    # Get total count (excluding super admin's org)
    total = query.count()

    # Get organizations with pagination
    orgs = query.offset(skip).limit(limit).all()

    # Enrich with counts and admin info
    org_responses = []
    for org in orgs:
        # Get counts
        user_count = db.query(func.count(User.id)).filter(User.organization_id == org.id).scalar()
        sop_count = db.query(func.count(SOP.id)).filter(SOP.organization_id == org.id).scalar()

        # Get admin user (only role='admin', not super_admin)
        admin_user = db.query(User).filter(
            User.organization_id == org.id,
            User.role == "admin"
        ).first()

        org_dict = {
            **org.__dict__,
            "user_count": user_count,
            "sop_count": sop_count,
            "admin_name": admin_user.full_name if admin_user else None,
            "admin_email": admin_user.email if admin_user else None,
        }
        org_responses.append(OrganizationResponse(**org_dict))

    return OrganizationListResponse(
        organizations=org_responses,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    org_data: OrganizationCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Create new organization with admin user
    Super Admin only
    """
    # Check if organization name already exists
    existing = db.query(Organization).filter(Organization.name == org_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization with this name already exists",
        )

    # Check if admin email already exists
    existing_user = db.query(User).filter(User.email == org_data.admin_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists",
        )

    # Create slug
    slug = create_slug(org_data.name)
    counter = 1
    original_slug = slug
    while db.query(Organization).filter(Organization.slug == slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1

    # Create organization
    org = Organization(
        name=org_data.name,
        slug=slug,
        email=org_data.email,
        phone=org_data.phone,
        plan=org_data.plan,
        is_active=org_data.is_active,
        max_users=org_data.max_users,
        max_sops=org_data.max_sops,
        # Deployment mode settings
        deployment_mode=org_data.deployment_mode,
        rag_provider=org_data.rag_provider,
        vector_store_type=org_data.vector_store_type,
        llm_provider=org_data.llm_provider,
    )
    db.add(org)
    db.flush()

    # Create admin user
    admin = User(
        email=org_data.admin_email,
        full_name=org_data.admin_name,
        hashed_password=get_password_hash(org_data.admin_password),
        organization_id=org.id,
        role="admin",
        is_active=True,
        is_verified=True,
    )
    db.add(admin)

    # Create default bot configuration
    bot_config = BotConfiguration(
        organization_id=org.id,
        base_prompt="You are a helpful AI assistant for SOP Management. Provide accurate and concise answers based on the knowledge base.",
        tone="professional",
        response_format="detailed",
    )
    db.add(bot_config)

    db.commit()
    db.refresh(org)

    # Return with admin info
    return OrganizationResponse(
        **org.__dict__,
        user_count=1,
        sop_count=0,
        admin_name=admin.full_name,
        admin_email=admin.email,
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    org_id: int,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Get organization by ID with statistics
    Super Admin only
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Get counts
    user_count = db.query(func.count(User.id)).filter(User.organization_id == org.id).scalar()
    sop_count = db.query(func.count(SOP.id)).filter(SOP.organization_id == org.id).scalar()

    # Get admin user (only role='admin', not super_admin)
    admin_user = db.query(User).filter(
        User.organization_id == org.id,
        User.role == "admin"
    ).first()

    return OrganizationResponse(
        **org.__dict__,
        user_count=user_count,
        sop_count=sop_count,
        admin_name=admin_user.full_name if admin_user else None,
        admin_email=admin_user.email if admin_user else None,
    )


@router.put("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    org_id: int,
    org_update: OrganizationUpdate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Update organization
    Super Admin only
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Update fields
    update_data = org_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(org, field, value)

    db.commit()
    db.refresh(org)

    # Get counts
    user_count = db.query(func.count(User.id)).filter(User.organization_id == org.id).scalar()
    sop_count = db.query(func.count(SOP.id)).filter(SOP.organization_id == org.id).scalar()

    # Get admin user (only role='admin', not super_admin)
    admin_user = db.query(User).filter(
        User.organization_id == org.id,
        User.role == "admin"
    ).first()

    return OrganizationResponse(
        **org.__dict__,
        user_count=user_count,
        sop_count=sop_count,
        admin_name=admin_user.full_name if admin_user else None,
        admin_email=admin_user.email if admin_user else None,
    )


@router.patch("/{org_id}/activate", response_model=OrganizationResponse)
def activate_organization(
    org_id: int,
    activate_data: OrganizationActivate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Activate or deactivate organization
    Super Admin only
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    org.is_active = activate_data.is_active
    db.commit()
    db.refresh(org)

    # Get counts
    user_count = db.query(func.count(User.id)).filter(User.organization_id == org.id).scalar()
    sop_count = db.query(func.count(SOP.id)).filter(SOP.organization_id == org.id).scalar()

    # Get admin user (only role='admin', not super_admin)
    admin_user = db.query(User).filter(
        User.organization_id == org.id,
        User.role == "admin"
    ).first()

    return OrganizationResponse(
        **org.__dict__,
        user_count=user_count,
        sop_count=sop_count,
        admin_name=admin_user.full_name if admin_user else None,
        admin_email=admin_user.email if admin_user else None,
    )


@router.delete("/{org_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(
    org_id: int,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Delete organization and all associated data
    Super Admin only
    WARNING: This is a destructive action
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Delete organization (cascade will handle related data)
    db.delete(org)
    db.commit()

    return None


def get_feature_availability(org: Organization) -> FeatureAvailability:
    """
    Determine feature availability based on deployment mode

    NOTE: For offline mode with Ollama not installed, we use Mock LLM temporarily.
    This will be replaced with actual Ollama once admin access is available.
    """
    deployment_mode = org.deployment_mode
    rag_provider = org.rag_provider
    vector_store_type = org.vector_store_type
    llm_provider = org.llm_provider

    # Determine feature availability
    can_update = True
    supports_offline = False
    llm_name = ""
    vector_store_name = ""
    mode_description = ""

    if deployment_mode == "online" and rag_provider == "gemini":
        # Online + Gemini File Search
        can_update = False  # Gemini doesn't support updates
        llm_name = "Gemini 2.5 Flash"
        vector_store_name = "Gemini File Search (Managed)"
        mode_description = "Fully managed by Google Cloud. Create and ingest only, no update support."

    elif deployment_mode == "online" and rag_provider == "proprietary":
        # Online + Proprietary (Pinecone + Claude)
        can_update = True
        llm_name = "Claude Sonnet 4.5"
        vector_store_name = "Pinecone (Cloud)"
        mode_description = "Full CRUD support with Pinecone vector storage and Claude AI."

    elif deployment_mode == "offline" and rag_provider == "proprietary":
        # Offline + Proprietary (ChromaDB + Ollama/Mock)
        can_update = True
        supports_offline = True
        vector_store_name = "ChromaDB (Local)"

        # Check if Ollama is actually available or using mock
        # For now, we note that Mock LLM is used temporarily
        llm_name = "Mock LLM (Ollama pending - see admin notes)"
        mode_description = "Local vector storage with ChromaDB. Using Mock LLM temporarily until Ollama is installed (requires admin access). Full offline capability once Ollama is set up."

    return FeatureAvailability(
        can_create=True,
        can_ingest=True,
        can_update=can_update,
        can_query=True,
        supports_offline=supports_offline,
        llm_name=llm_name,
        vector_store_name=vector_store_name,
        mode_description=mode_description,
    )


@router.get("/{org_id}/deployment-settings", response_model=DeploymentSettings)
def get_deployment_settings(
    org_id: int,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Get deployment mode settings for an organization
    Super Admin only
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    return DeploymentSettings(
        deployment_mode=org.deployment_mode,
        rag_provider=org.rag_provider,
        vector_store_type=org.vector_store_type,
        llm_provider=org.llm_provider,
    )


@router.put("/{org_id}/deployment-settings", response_model=DeploymentSettings)
def update_deployment_settings(
    org_id: int,
    settings: DeploymentSettings,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Update deployment mode settings for an organization
    Super Admin only

    WARNING: Changing deployment modes may require re-ingesting SOPs
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Validate combination
    if settings.deployment_mode == "online":
        if settings.vector_store_type == "chromadb":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ChromaDB is only for offline mode. Use Pinecone for online mode.",
            )
    elif settings.deployment_mode == "offline":
        if settings.vector_store_type == "pinecone":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Pinecone requires internet. Use ChromaDB for offline mode.",
            )
        if settings.llm_provider in ["gemini", "claude"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gemini and Claude require internet. Use Ollama for offline mode.",
            )

    # Update settings
    org.deployment_mode = settings.deployment_mode
    org.rag_provider = settings.rag_provider
    org.vector_store_type = settings.vector_store_type
    org.llm_provider = settings.llm_provider

    db.commit()
    db.refresh(org)

    return DeploymentSettings(
        deployment_mode=org.deployment_mode,
        rag_provider=org.rag_provider,
        vector_store_type=org.vector_store_type,
        llm_provider=org.llm_provider,
    )


@router.get("/{org_id}/features", response_model=FeatureAvailability)
def get_organization_features(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get feature availability for an organization based on deployment mode
    Available to all authenticated users in the organization
    """
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Check if user belongs to this organization (unless super admin)
    if current_user.role != "super_admin" and current_user.organization_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this organization",
        )

    return get_feature_availability(org)
