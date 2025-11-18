"""
SOP API Endpoints
Handles SOP CRUD operations with authentication
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.schemas.sop import SOP, SOPCreate, SOPUpdate
from app.services.sop_service import SOPService

router = APIRouter()


@router.post("", response_model=SOP, status_code=status.HTTP_201_CREATED)
def create_sop(
    sop_data: SOPCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Create new SOP

    Creates a draft SOP with estimated word count and chunks.
    Super Admin can pass X-Organization-ID header to create SOP for a specific organization.

    Example:
    ```json
    {
        "title": "Docker Deployment Guide",
        "description": "Complete guide for deploying apps with Docker",
        "content": "<h1>Docker Deployment</h1><p>Step 1: Install Docker...</p>",
        "team_id": 1,
        "input_method": "text"
    }
    ```
    """
    return SOPService.create_sop(db, sop_data, current_user, organization_id)


@router.get("/{sop_id}", response_model=SOP)
def get_sop(
    sop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Get SOP by ID

    Retrieves SOP details including metadata, quality scores, and RAG status.
    User must be in the same organization to access.
    Super Admin can pass X-Organization-ID header to access SOPs from any organization.
    """
    return SOPService.get_sop(db, sop_id, current_user, organization_id)


@router.get("", response_model=dict)
def list_sops(
    team_id: Optional[int] = Query(None, description="Filter by team ID"),
    status: Optional[str] = Query(None, description="Filter by status (draft, published, archived)"),
    search: Optional[str] = Query(None, description="Search in title and description"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of records"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: int = Depends(get_organization_context),
):
    """
    List SOPs with filtering and pagination

    Returns paginated list of SOPs with total count.
    Super Admin can pass X-Organization-ID header to view SOPs for a specific organization.

    Query parameters:
    - team_id: Filter by team
    - status: Filter by status (draft, published, archived)
    - search: Search in title and description
    - skip: Pagination offset
    - limit: Number of results (max 100)

    Returns:
    ```json
    {
        "sops": [...],
        "total": 42,
        "skip": 0,
        "limit": 100
    }
    ```
    """
    sops, total = SOPService.list_sops(
        db=db,
        organization_id=organization_id,
        team_id=team_id,
        status=status,
        search=search,
        skip=skip,
        limit=limit,
    )

    # Convert ORM objects to Pydantic models
    sops_data = [SOP.model_validate(sop) for sop in sops]

    return {
        "sops": sops_data,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.put("/{sop_id}", response_model=SOP)
def update_sop(
    sop_id: int,
    sop_data: SOPUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update SOP

    Updates SOP fields. Only provided fields will be updated.
    Word count and estimated chunks are recalculated if content changes.

    Example:
    ```json
    {
        "title": "Updated Docker Deployment Guide",
        "status": "published"
    }
    ```
    """
    return SOPService.update_sop(db, sop_id, sop_data, current_user)


@router.delete("/{sop_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sop(
    sop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete SOP

    Permanently deletes SOP and all associated chunks.
    Only admin or SOP creator can delete.
    """
    SOPService.delete_sop(db, sop_id, current_user)
    return None


@router.get("/stats/overview", response_model=dict)
def get_sop_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Get SOP statistics

    Returns statistics for current user's organization:
    - Total SOPs
    - Count by status (draft, published, archived)
    - Published to RAG count
    - Average quality score

    Super Admin can pass X-Organization-ID header to view stats for a specific organization.
    If Super Admin doesn't pass the header, returns stats for all organizations.

    Returns:
    ```json
    {
        "total_sops": 42,
        "draft": 10,
        "published": 30,
        "archived": 2,
        "published_to_rag": 28,
        "avg_quality_score": 0.92
    }
    ```
    """
    return SOPService.get_sop_stats(db, organization_id)
