"""
AI Generation API Endpoints
Handles SOP generation and quality validation with Claude Sonnet 4.5
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
import logging

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.models.sop import SOP
from app.models.input_source import InputSource
from app.services.ai_service import ai_service

router = APIRouter()
logger = logging.getLogger(__name__)


class GenerateSOPRequest(BaseModel):
    """Request model for SOP generation"""
    input_source_id: int = Field(..., description="ID of the input source (voice/PDF/URL/text)")
    title_hint: Optional[str] = Field(None, description="Optional title suggestion")
    additional_context: Optional[str] = Field(None, description="Additional context or requirements")


class ValidateSOPRequest(BaseModel):
    """Request model for SOP quality validation"""
    sop_id: int = Field(..., description="ID of the SOP to validate")


@router.post("/generate", response_model=dict, status_code=status.HTTP_201_CREATED)
def generate_sop(
    request: GenerateSOPRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Generate SOP from input source using Claude Sonnet 4.5

    Steps:
    1. Fetch input source (voice transcription, PDF text, URL content, etc.)
    2. Generate SOP using Claude with smart formatting
    3. Extract metadata (title, category, keywords, team)
    4. Create SOP record in database
    5. Return generated SOP with metadata

    Example:
    ```json
    {
        "input_source_id": 1,
        "title_hint": "Docker Deployment Guide",
        "additional_context": "Focus on production best practices"
    }
    ```

    Returns:
    ```json
    {
        "sop_id": 123,
        "title": "Docker Deployment Guide",
        "content": "# Docker Deployment Guide\n\n## Purpose...",
        "metadata": {
            "category": "DevOps",
            "keywords": ["docker", "deployment", "containers"],
            "team": "Engineering"
        },
        "word_count": 1200,
        "estimated_chunks": 2,
        "tokens_used": 3500
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Fetch organization for deployment mode check
        from app.models.organization import Organization
        organization = db.query(Organization).filter(Organization.id == target_org_id).first()

        # Fetch input source
        input_source = db.query(InputSource).filter(
            InputSource.id == request.input_source_id,
        ).first()

        if not input_source:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Input source {request.input_source_id} not found",
            )

        # Get content from input source
        input_content = input_source.raw_content or input_source.transcription

        if not input_content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Input source has no content",
            )

        # Generate SOP using Claude (or offline mode if applicable)
        generation_result = ai_service.generate_sop(
            input_content=input_content,
            title_hint=request.title_hint,
            additional_context=request.additional_context,
            organization=organization,
        )

        # CRITICAL DEBUG: Log the full generation result
        logger.info(f"=== GENERATE ENDPOINT DEBUG ===")
        logger.info(f"Organization: {organization.name if organization else 'None'} (ID: {organization.id if organization else 'N/A'})")
        logger.info(f"Deployment mode: {organization.deployment_mode if organization and hasattr(organization, 'deployment_mode') else 'N/A'}")
        logger.info(f"Generation result keys: {list(generation_result.keys())}")
        logger.info(f"Generated content length: {len(generation_result.get('content', ''))}")
        logger.info(f"Metadata from AI service: {generation_result.get('metadata')}")
        logger.info(f"Metadata type: {type(generation_result.get('metadata'))}")

        # Calculate word count and estimated chunks
        word_count = len(generation_result['content'].split())
        estimated_chunks = max(1, (word_count - 150 + 649) // 650)

        # Prepare metadata for RAG compatibility
        # Handle case where metadata might be None (e.g., offline mode error)
        result_metadata = generation_result.get('metadata') or {}
        logger.info(f"result_metadata after 'or {{}}': {result_metadata}")

        sop_metadata = {
            "team": result_metadata.get('team', 'General'),
            "category": result_metadata.get('category', 'General'),
            "keywords": result_metadata.get('keywords', []),
            "version": "1.0",
            "access_level": "team",
            "embedding_model": "all-MiniLM-L6-v2",
            "embedding_dimension": 384,
            "input_method": input_source.input_type,
        }
        logger.info(f"sop_metadata prepared for database: {sop_metadata}")

        # Create SOP record with workflow state
        sop = SOP(
            title=generation_result['title'],
            description=f"Generated from {input_source.input_type} input",
            content=generation_result['content'],
            organization_id=target_org_id,
            team_id=current_user.team_id,
            creator_id=current_user.id,
            status="draft",
            input_method=input_source.input_type,
            sop_metadata=sop_metadata,  # FIXED: Use sop_metadata (not metadata) - matches database column
            word_count=word_count,
            estimated_chunks=estimated_chunks,
            workflow_type="create",  # Track workflow type
            workflow_step=1,  # Currently at step 1 (AI Generation complete)
            workflow_completed=False,  # Not yet published to RAG
        )

        db.add(sop)
        db.commit()  # Commit first to get sop.id
        db.refresh(sop)

        # Link input source to SOP (after commit so sop.id exists)
        input_source.sop_id = sop.id
        db.commit()  # Commit the link

        return {
            "sop_id": sop.id,
            "title": sop.title,
            "content": sop.content,
            "metadata": sop.sop_metadata,  # FIXED: Use sop_metadata (not metadata)
            "word_count": word_count,
            "estimated_chunks": estimated_chunks,
            "tokens_used": generation_result.get('tokens_used'),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SOP generation failed: {str(e)}",
        )


@router.post("/validate", response_model=dict)
def validate_sop_quality(
    request: ValidateSOPRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Validate SOP quality using Claude Sonnet 4.5

    Performs 5-dimension quality scoring:
    1. Completeness (30%) - All sections present
    2. Clarity (25%) - Clear, unambiguous language
    3. Actionability (20%) - Specific, actionable steps
    4. Structure (15%) - Logical organization
    5. Grammar (10%) - Proper grammar and spelling

    Threshold: 90% (0.90) required to pass

    Example:
    ```json
    {
        "sop_id": 123
    }
    ```

    Returns:
    ```json
    {
        "overall": 0.92,
        "passed": true,
        "threshold": 0.90,
        "completeness": {
            "score": 0.90,
            "weight": 0.30,
            "feedback": "All major sections present..."
        },
        "clarity": {...},
        "actionability": {...},
        "structure": {...},
        "grammar": {...},
        "suggestions": ["Consider adding more examples..."]
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Fetch organization for deployment mode check
        from app.models.organization import Organization
        organization = db.query(Organization).filter(Organization.id == target_org_id).first()

        # Fetch SOP
        sop = db.query(SOP).filter(
            SOP.id == request.sop_id,
            SOP.organization_id == target_org_id,
        ).first()

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {request.sop_id} not found",
            )

        # Validate quality using Claude (or offline mode if applicable)
        quality_scores = ai_service.validate_quality(sop.content, organization=organization)

        # Update SOP with quality scores
        sop.quality_score = quality_scores['overall']
        sop.quality_scores = quality_scores
        sop.passed_quality_check = quality_scores['passed']

        # Update workflow step to indicate validation is complete
        if sop.workflow_step is not None and sop.workflow_step < 2:
            sop.workflow_step = 2

        # Auto-publish if quality is excellent (>= 95%)
        if quality_scores['overall'] >= 0.95 and sop.status == "draft":
            sop.status = "published"

        db.commit()
        db.refresh(sop)

        return quality_scores

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Quality validation failed: {str(e)}",
        )


@router.post("/regenerate/{sop_id}", response_model=dict)
def regenerate_sop(
    sop_id: int,
    additional_instructions: Optional[str] = Query(None, description="Additional instructions for regeneration"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Regenerate SOP with additional instructions

    Useful for:
    - Improving quality based on validation feedback
    - Adding missing sections
    - Changing tone or style
    - Incorporating new requirements

    Example:
    ```json
    {
        "additional_instructions": "Add more detailed safety warnings and include troubleshooting section"
    }
    ```
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Fetch organization for deployment mode check
        from app.models.organization import Organization
        organization = db.query(Organization).filter(Organization.id == target_org_id).first()

        # Fetch SOP
        sop = db.query(SOP).filter(
            SOP.id == sop_id,
            SOP.organization_id == target_org_id,
        ).first()

        if not sop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SOP {sop_id} not found",
            )

        # Get original input source
        input_source = db.query(InputSource).filter(
            InputSource.sop_id == sop_id,
        ).first()

        if not input_source:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No input source found for this SOP. Cannot regenerate.",
            )

        # Regenerate using original content + current SOP + instructions
        input_content = input_source.raw_content or input_source.transcription

        # CRITICAL DEBUG: Log what we're sending to AI
        logger.info(f"=== REGENERATE SOP {sop_id} - DEBUG ===")
        logger.info(f"Input content length: {len(input_content) if input_content else 0}")
        logger.info(f"Existing SOP content length: {len(sop.content) if sop.content else 0}")
        logger.info(f"Additional instructions: {additional_instructions}")
        logger.info(f"Existing SOP preview: {sop.content[:200] if sop.content else 'EMPTY'}...")

        # Generate improved version using regeneration mode (or offline mode if applicable)
        # Pass existing_sop_content to trigger the IMPROVEMENT mode (not recreation)
        generation_result = ai_service.generate_sop(
            input_content=input_content,  # Original source for context
            title_hint=sop.title,
            additional_context=additional_instructions,
            existing_sop_content=sop.content,  # Current SOP to improve
            organization=organization,
        )

        logger.info(f"AI returned content length: {len(generation_result.get('content', ''))}")

        # CRITICAL: Validate AI generated content before saving
        new_content = generation_result.get('content', '').strip()
        if not new_content or len(new_content) < 100:
            logger.error(f"AI regeneration failed for SOP {sop_id}: empty or too short content (length={len(new_content)})")
            logger.error(f"Input length: {len(input_content)}, Instructions: {additional_instructions}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI regeneration failed: generated content is empty or too short ({len(new_content)} chars). Please try again."
            )

        # Update SOP content ONLY (don't update chunks yet)
        # Chunks will be updated during incremental vector sync
        sop.content = new_content
        sop.word_count = len(new_content.split())
        sop.estimated_chunks = max(1, (sop.word_count - 150 + 649) // 650)

        # Reset quality scores (needs revalidation)
        sop.quality_score = None
        sop.quality_scores = None
        sop.passed_quality_check = False

        # NOTE: We do NOT update sop_chunks table here
        # The incremental update will detect changes by comparing:
        # - Fresh chunks generated from new sop.content
        # - vs Old chunks in sop_chunks table
        # This allows proper change detection

        db.commit()
        db.refresh(sop)

        logger.info(f"SOP {sop_id} regenerated. Content updated but chunks kept for change detection.")

        return {
            "sop_id": sop.id,
            "title": sop.title,
            "content": sop.content,
            "word_count": sop.word_count,
            "message": "SOP regenerated successfully. Please validate quality again.",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SOP regeneration failed: {str(e)}",
        )
