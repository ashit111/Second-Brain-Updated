"""
RAG Ingestion API Endpoints
Handles publishing SOPs to RAG system (Pinecone)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.models.sop import SOP
from app.services.rag_ingestion_service import rag_ingestion_service

router = APIRouter()


class PublishToRAGRequest(BaseModel):
    """Request model for publishing to RAG"""

    force: bool = False  # Skip quality check (use with caution)


@router.post("/publish/{sop_id}", response_model=dict, status_code=status.HTTP_200_OK)
async def publish_sop_to_rag(
    sop_id: int,
    request: Optional[PublishToRAGRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Publish SOP to RAG system (Pinecone)

    Complete automatic pipeline:
    1. Quality Check: Verify SOP passed validation (>= 90%)
    2. Chunking: Split into semantic chunks (800 words, 150 overlap)
    3. Embedding: Generate 384-dim embeddings with all-MiniLM-L6-v2
    4. Upload: Upsert vectors to Pinecone with metadata
    5. Verification: Confirm successful upload
    6. Database: Save SOPChunk records

    Requirements:
    - SOP must belong to user's organization
    - SOP must have passed quality check (>= 90%) unless force=True
    - SOP must have content

    Example:
    ```json
    POST /api/v1/rag/publish/123
    {
        "force": false
    }
    ```

    Returns:
    ```json
    {
        "status": "success",
        "sop_id": 123,
        "sop_title": "Docker Deployment Guide",
        "chunks_created": 5,
        "vectors_uploaded": 5,
        "vectors_verified": 5,
        "total_words": 3500,
        "average_chunk_size": 700,
        "quality_score": 0.92,
        "namespace": "org_1"
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Verify SOP belongs to target organization
        sop = (
            db.query(SOP)
            .filter(
                SOP.id == sop_id,
                SOP.organization_id == target_org_id,
            )
            .first()
        )

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found or access denied",
            )

        # Run ingestion pipeline
        force = request.force if request else False
        result = await rag_ingestion_service.ingest_sop(
            sop_id=sop_id,
            db=db,
            force=force,
        )

        return result

    except ValueError as e:
        # Business logic errors (quality check, etc.)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG ingestion failed: {str(e)}",
        )


@router.delete("/unpublish/{sop_id}", response_model=dict)
async def unpublish_sop_from_rag(
    sop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Remove SOP from RAG system

    Removes all vectors and chunks associated with the SOP:
    1. Delete vectors from Pinecone
    2. Delete SOPChunk records from database
    3. Update SOP publish status

    Example:
    ```json
    DELETE /api/v1/rag/unpublish/123
    ```

    Returns:
    ```json
    {
        "status": "removed",
        "sop_id": 123,
        "chunks_deleted": 5,
        "namespace": "org_1"
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Verify SOP belongs to target organization
        sop = (
            db.query(SOP)
            .filter(
                SOP.id == sop_id,
                SOP.organization_id == target_org_id,
            )
            .first()
        )

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found or access denied",
            )

        # Remove from RAG
        result = await rag_ingestion_service.remove_sop_from_rag(
            sop_id=sop_id,
            db=db,
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove SOP from RAG: {str(e)}",
        )


@router.put("/update/{sop_id}", response_model=dict)
async def update_sop_in_rag(
    sop_id: int,
    request: Optional[PublishToRAGRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Incrementally update SOP in RAG system (SAFE - preserves unchanged chunks)

    This is the CORRECT way to update SOPs after content changes.

    Instead of deleting all vectors and re-creating (risky), this endpoint:
    1. Compares old vs new chunks (by content hash)
    2. Deletes ONLY changed/deleted chunk vectors
    3. Generates embeddings ONLY for changed/new chunks
    4. Upserts ONLY changed/new chunks
    5. Keeps all unchanged chunks intact in vector store

    Benefits:
    - SAFE: If update fails, old vectors remain intact
    - EFFICIENT: Only processes changed chunks
    - NO DATA LOSS: Preserves unchanged chunks

    Use this when SOP content has been updated and you want to sync
    the changes to RAG without losing existing vectors.

    Example:
    ```json
    PUT /api/v1/rag/update/123
    {
        "force": false
    }
    ```

    Returns:
    ```json
    {
        "status": "success",
        "sop_id": 123,
        "method": "pinecone_incremental",
        "chunks_unchanged": 3,
        "chunks_updated": 2,
        "chunks_added": 1,
        "chunks_deleted": 0,
        "vectors_uploaded": 3,
        "namespace": "org_4"
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Verify SOP belongs to target organization
        sop = (
            db.query(SOP)
            .filter(
                SOP.id == sop_id,
                SOP.organization_id == target_org_id,
            )
            .first()
        )

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found or access denied",
            )

        # Run incremental update
        force = request.force if request else False
        result = await rag_ingestion_service.update_sop_in_rag(
            sop_id=sop_id,
            db=db,
            force=force,
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG incremental update failed: {str(e)}",
        )


@router.post("/republish/{sop_id}", response_model=dict)
async def republish_sop_to_rag(
    sop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Re-publish SOP to RAG (DESTRUCTIVE - deletes all vectors first)

    ⚠️ WARNING: This is a DESTRUCTIVE operation!

    This endpoint:
    1. Deletes ALL existing vectors for this SOP
    2. Deletes ALL SOPChunk records
    3. Runs full ingestion pipeline from scratch

    RISK: If re-ingestion fails (quality check, errors, etc.),
    you LOSE all existing vectors!

    ❌ DO NOT use this for content updates - use PUT /update/{sop_id} instead
    ✅ ONLY use this when you need to completely rebuild from scratch

    Example:
    ```json
    POST /api/v1/rag/republish/123
    ```

    Returns:
    Same format as /publish endpoint
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Verify SOP belongs to target organization
        sop = (
            db.query(SOP)
            .filter(
                SOP.id == sop_id,
                SOP.organization_id == target_org_id,
            )
            .first()
        )

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found or access denied",
            )

        # Remove from RAG (if exists)
        if sop.is_published_to_rag:
            await rag_ingestion_service.remove_sop_from_rag(sop_id=sop_id, db=db)

        # Re-publish
        result = await rag_ingestion_service.ingest_sop(
            sop_id=sop_id,
            db=db,
            force=False,  # Enforce quality check on republish
        )

        result["action"] = "republished"
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG republish failed: {str(e)}",
        )


@router.get("/status/{sop_id}", response_model=dict)
def get_rag_status(
    sop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Get RAG publication status for SOP

    Returns information about whether SOP is published to RAG,
    number of chunks, and readiness for publication.

    Example:
    ```json
    GET /api/v1/rag/status/123
    ```

    Returns:
    ```json
    {
        "sop_id": 123,
        "is_published": true,
        "chunks_count": 5,
        "ready_for_publish": true,
        "quality_score": 0.92,
        "passed_quality_check": true,
        "word_count": 3500,
        "estimated_chunks": 5
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Fetch SOP
        sop = (
            db.query(SOP)
            .filter(
                SOP.id == sop_id,
                SOP.organization_id == target_org_id,
            )
            .first()
        )

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found or access denied",
            )

        # Count chunks
        from app.models.sop_chunk import SOPChunk

        chunks_count = db.query(SOPChunk).filter(SOPChunk.sop_id == sop_id).count()

        # Determine readiness
        ready_for_publish = (
            sop.passed_quality_check
            and sop.quality_score is not None
            and sop.quality_score >= 0.90
            and bool(sop.content and sop.content.strip())
        )

        return {
            "sop_id": sop.id,
            "is_published": sop.is_published_to_rag,
            "chunks_count": chunks_count,
            "ready_for_publish": ready_for_publish,
            "quality_score": sop.quality_score,
            "passed_quality_check": sop.passed_quality_check,
            "word_count": sop.word_count,
            "estimated_chunks": sop.estimated_chunks,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get RAG status: {str(e)}",
        )
