"""
Query processing endpoints
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any, Optional
import logging
import json
import os

from app.models.schemas import QueryRequest, QueryResponse, FeedbackRequest
from app.services.rag import rag_service
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Process user query through RAG pipeline

    Args:
        request: Query request with user query and context

    Returns:
        Query response with answer, sources, and metadata

    Note:
        Super Admin can pass X-Organization-ID header to query knowledge for a specific organization.
    """
    try:
        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        logger.info(f"Received query from org {target_org_id}: {request.query[:100]}...")

        # Extract user context and options
        user_context = request.user_context.dict() if request.user_context else None
        options = request.options.dict() if request.options else None

        # Extract conversation history
        conversation_history = None
        if request.conversation_history:
            conversation_history = [msg.dict() for msg in request.conversation_history]

        # Add organization_id to user context for RAG filtering
        if user_context is None:
            user_context = {}
        user_context['organization_id'] = target_org_id

        # Process query through RAG pipeline
        response = await rag_service.process_query(
            query=request.query,
            user_context=user_context,
            options=options,
            images=request.images,
            conversation_history=conversation_history
        )

        return response

    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process query: {str(e)}"
        )


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Submit user feedback for a query response

    Args:
        request: Feedback request with query_id and ratings

    Returns:
        Success message
    """
    try:
        logger.info(
            f"Received feedback for query {request.query_id}: "
            f"helpful={request.helpful}, rating={request.rating}"
        )

        # TODO: Store feedback in database
        # For now, just log it
        feedback_data = {
            "query_id": request.query_id,
            "helpful": request.helpful,
            "rating": request.rating,
            "comment": request.comment
        }

        logger.info(f"Feedback data: {feedback_data}")

        return {
            "message": "Feedback received successfully",
            "query_id": request.query_id
        }

    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit feedback: {str(e)}"
        )


@router.get("/suggestions")
async def get_suggestions(
    q: str,
    current_user: User = Depends(get_current_user)
) -> List[str]:
    """
    Get query suggestions based on partial query

    Args:
        q: Partial query string

    Returns:
        List of suggested queries
    """
    try:
        if not q or len(q) < 2:
            return []

        logger.info(f"Getting suggestions for: {q}")

        suggestions = await rag_service.get_suggestions(q)

        return suggestions

    except Exception as e:
        logger.error(f"Error getting suggestions: {e}")
        # Return empty list on error - don't fail the request
        return []


@router.get("/teams")
async def get_teams(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get all teams with their quick actions

    Returns:
        Teams data with quick actions
    """
    try:
        # Determine the project root dynamically
        # This works across local, Docker, and Render environments
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        teams_file = os.path.join(current_dir, "team_quick_actions.json")

        # Fallback to alternative path if not found
        if not os.path.exists(teams_file):
            # Try parent directory (for Docker/Render where structure might differ)
            teams_file = os.path.join(os.path.dirname(current_dir), "team_quick_actions.json")

        if not os.path.exists(teams_file):
            logger.error(f"Teams file not found at: {teams_file}")
            raise HTTPException(
                status_code=404,
                detail="Teams configuration file not found"
            )

        logger.info(f"Loading teams from: {teams_file}")

        with open(teams_file, 'r') as f:
            teams_data = json.load(f)

        return teams_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading teams: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load teams: {str(e)}"
        )
