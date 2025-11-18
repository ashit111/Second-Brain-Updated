"""
SOP CRUD Service
Handles all SOP operations: create, read, update, delete, list
"""
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from fastapi import HTTPException, status

from app.models.sop import SOP
from app.models.user import User
from app.models.organization import Organization
from app.schemas.sop import SOPCreate, SOPUpdate


class SOPService:
    """SOP CRUD operations"""

    @staticmethod
    def create_sop(
        db: Session,
        sop_data: SOPCreate,
        current_user: User,
        organization_id: Optional[int] = None,
    ) -> SOP:
        """
        Create new SOP

        Args:
            db: Database session
            sop_data: SOP creation data
            current_user: Authenticated user
            organization_id: Optional organization ID (for super admin context switching)

        Returns:
            Created SOP object
        """
        # Determine which organization to use
        # Super admin can specify organization_id via X-Organization-ID header
        # Regular users always use their own organization
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Estimate word count
        word_count = len(sop_data.content.split())

        # Estimate chunks (800 words per chunk with 150 overlap)
        # Formula: ceil((word_count - 150) / (800 - 150))
        estimated_chunks = max(1, (word_count - 150 + 649) // 650)

        sop = SOP(
            title=sop_data.title,
            description=sop_data.description,
            content=sop_data.content,
            organization_id=target_org_id,
            team_id=sop_data.team_id or current_user.team_id,
            creator_id=current_user.id,
            status="draft",
            input_method=sop_data.input_method,
            metadata=sop_data.metadata or {},
            word_count=word_count,
            estimated_chunks=estimated_chunks,
        )

        db.add(sop)
        db.commit()
        db.refresh(sop)

        return sop

    @staticmethod
    def get_sop(
        db: Session,
        sop_id: int,
        current_user: User,
        organization_id: Optional[int] = None,
    ) -> Optional[SOP]:
        """
        Get SOP by ID

        Args:
            db: Database session
            sop_id: SOP ID
            current_user: Authenticated user
            organization_id: Optional organization context (for super admin)

        Returns:
            SOP object or None

        Raises:
            HTTPException: If SOP not found or access denied
        """
        sop = db.query(SOP).filter(SOP.id == sop_id).first()

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP with id {sop_id} not found",
            )

        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Check access - user must be in same organization (or super admin with header)
        if sop.organization_id != target_org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this SOP",
            )

        return sop

    @staticmethod
    def list_sops(
        db: Session,
        organization_id: Optional[int],
        team_id: Optional[int] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[List[SOP], int]:
        """
        List SOPs with filtering and pagination

        Args:
            db: Database session
            organization_id: Organization ID to filter SOPs (None = all organizations for super admin)
            team_id: Filter by team ID
            status: Filter by status (draft, published, archived)
            search: Search in title and description
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            Tuple of (SOPs list, total count)
        """
        query = db.query(SOP)

        # Filter by organization only if specified
        if organization_id is not None:
            query = query.filter(SOP.organization_id == organization_id)

        # Filter by team if specified
        if team_id:
            query = query.filter(SOP.team_id == team_id)

        # Filter by status if specified
        if status:
            query = query.filter(SOP.status == status)

        # Search in title and description
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    SOP.title.ilike(search_term),
                    SOP.description.ilike(search_term),
                )
            )

        # Get total count
        total = query.count()

        # Apply pagination and order by created_at desc
        sops = query.order_by(SOP.created_at.desc()).offset(skip).limit(limit).all()

        # Populate deployment mode, rag provider, and organization name
        for sop in sops:
            org = db.query(Organization).filter(Organization.id == sop.organization_id).first()
            if org:
                sop.deployment_mode = org.deployment_mode
                sop.rag_provider = org.rag_provider
                sop.organization_name = org.name

        return sops, total

    @staticmethod
    def update_sop(
        db: Session,
        sop_id: int,
        sop_data: SOPUpdate,
        current_user: User,
    ) -> SOP:
        """
        Update SOP

        Args:
            db: Database session
            sop_id: SOP ID
            sop_data: SOP update data
            current_user: Authenticated user

        Returns:
            Updated SOP object

        Raises:
            HTTPException: If SOP not found or access denied
        """
        sop = SOPService.get_sop(db, sop_id, current_user)

        # Update fields if provided
        if sop_data.title is not None:
            sop.title = sop_data.title

        if sop_data.description is not None:
            sop.description = sop_data.description

        if sop_data.content is not None:
            sop.content = sop_data.content
            # Recalculate word count and estimated chunks
            sop.word_count = len(sop_data.content.split())
            sop.estimated_chunks = max(1, (sop.word_count - 150 + 649) // 650)

        if sop_data.team_id is not None:
            sop.team_id = sop_data.team_id

        if sop_data.status is not None:
            sop.status = sop_data.status

        if sop_data.metadata is not None:
            sop.metadata = sop_data.metadata

        db.commit()
        db.refresh(sop)

        return sop

    @staticmethod
    def delete_sop(
        db: Session,
        sop_id: int,
        current_user: User,
    ) -> None:
        """
        Delete SOP

        Args:
            db: Database session
            sop_id: SOP ID
            current_user: Authenticated user

        Raises:
            HTTPException: If SOP not found or access denied
        """
        sop = SOPService.get_sop(db, sop_id, current_user)

        # Check if user is super_admin, admin or creator
        if current_user.role not in ["super_admin", "admin"] and sop.creator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only super admin, admin or SOP creator can delete SOPs",
            )

        db.delete(sop)
        db.commit()

    @staticmethod
    def get_sop_stats(
        db: Session,
        organization_id: Optional[int],
    ) -> dict:
        """
        Get SOP statistics for an organization

        Args:
            db: Database session
            organization_id: Organization ID to get stats for (None = all organizations for super admin)

        Returns:
            Dictionary with statistics
        """
        query = db.query(SOP)

        # Filter by organization only if specified
        if organization_id is not None:
            query = query.filter(SOP.organization_id == organization_id)

        total_sops = query.count()
        draft_sops = query.filter(SOP.status == "draft").count()
        published_sops = query.filter(SOP.status == "published").count()
        archived_sops = query.filter(SOP.status == "archived").count()
        published_to_rag = query.filter(SOP.is_published_to_rag == True).count()

        # Average quality score
        sops_with_quality = query.filter(SOP.quality_score.isnot(None)).all()
        avg_quality = (
            sum(sop.quality_score for sop in sops_with_quality) / len(sops_with_quality)
            if sops_with_quality
            else 0
        )

        return {
            "total_sops": total_sops,
            "draft": draft_sops,
            "published": published_sops,
            "archived": archived_sops,
            "published_to_rag": published_to_rag,
            "avg_quality_score": round(avg_quality * 100, 0),
        }
