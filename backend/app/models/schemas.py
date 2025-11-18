"""
Pydantic models for request/response schemas
"""

from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime


# === Request Models ===

class UserContext(BaseModel):
    """User context information"""
    team: Optional[str] = Field(None, description="User's team name")
    role: Optional[str] = Field(None, description="User's role/access level")
    user_id: Optional[str] = Field(None, description="User identifier")


class QueryOptions(BaseModel):
    """Options for query processing"""
    include_diagrams: bool = Field(True, description="Generate diagrams if applicable")
    include_sources: bool = Field(True, description="Include source citations")
    include_suggestions: bool = Field(False, description="Include related suggestions")
    max_sources: int = Field(5, description="Maximum number of sources to return")


class ConversationMessage(BaseModel):
    """Message in conversation history"""
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")


class QueryRequest(BaseModel):
    """Main query request"""
    query: str = Field(..., description="User's question", min_length=0, max_length=2000)
    images: Optional[List[str]] = Field(None, description="Base64 encoded images")
    user_context: Optional[UserContext] = Field(None, description="User context")
    options: Optional[QueryOptions] = Field(default_factory=QueryOptions, description="Query options")
    conversation_history: Optional[List[ConversationMessage]] = Field(None, description="Previous conversation messages for context")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "How do I approve a POC process?",
                "images": None,
                "user_context": {
                    "team": "Finance",
                    "role": "finance_team"
                },
                "options": {
                    "include_diagrams": True,
                    "include_sources": True
                }
            }
        }


class FeedbackRequest(BaseModel):
    """User feedback submission"""
    query_id: str = Field(..., description="Query identifier")
    rating: str = Field(..., description="thumbs_up or thumbs_down")
    comment: Optional[str] = Field(None, description="Optional feedback comment")
    timestamp: datetime = Field(default_factory=datetime.now)


# === Response Models ===

class Source(BaseModel):
    """Source citation"""
    team: str = Field(..., description="Source team")
    document_id: str = Field(..., description="Document identifier")
    excerpt: str = Field(..., description="Relevant excerpt from source")
    relevance_score: float = Field(..., description="Relevance score (0-1)")


class DiagramOutput(BaseModel):
    """Diagram output"""
    type: str = Field(..., description="Diagram type (flowchart, sequence, etc.)")
    mermaid_code: str = Field(..., description="Mermaid.js code")


class TableOutput(BaseModel):
    """Table output"""
    headers: List[str] = Field(..., description="Table headers")
    rows: List[List[str]] = Field(..., description="Table rows")


class EnhancedOutputs(BaseModel):
    """Enhanced output formats"""
    diagram: Optional[DiagramOutput] = Field(None, description="Diagram output")
    table: Optional[TableOutput] = Field(None, description="Table output")


class QueryResponse(BaseModel):
    """Main query response"""
    query_id: str = Field(..., description="Unique query identifier")
    answer: str = Field(..., description="Generated answer")
    sources: List[Source] = Field(default_factory=list, description="Source citations")
    confidence: float = Field(..., description="Confidence score (0-1)")
    enhanced_outputs: Optional[EnhancedOutputs] = Field(None, description="Enhanced outputs")
    cached: bool = Field(False, description="Whether response was cached")
    response_time_ms: int = Field(..., description="Response time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_schema_extra = {
            "example": {
                "query_id": "abc123xyz",
                "answer": "To approve a POC process in Spinach, follow these steps...",
                "sources": [
                    {
                        "team": "Finance Team",
                        "document_id": "33fe155b95fd",
                        "excerpt": "Navigate to Finance → Bot Requests Page...",
                        "relevance_score": 0.92
                    }
                ],
                "confidence": 0.89,
                "cached": False,
                "response_time_ms": 2345
            }
        }


# === Team Quick Actions ===

class QuickAction(BaseModel):
    """Quick action button"""
    id: str = Field(..., description="Action identifier")
    label: str = Field(..., description="Display label")
    query: str = Field(..., description="Pre-defined query")
    icon: str = Field(..., description="Emoji icon")


class Team(BaseModel):
    """Team information with quick actions"""
    id: str = Field(..., description="Team identifier")
    name: str = Field(..., description="Team name")
    full_name: str = Field(..., description="Full team name")
    category: str = Field(..., description="Team category")
    description: str = Field(..., description="Team description")
    quick_actions: List[QuickAction] = Field(..., description="Quick action buttons")


class TeamsResponse(BaseModel):
    """Response containing all teams"""
    teams: List[Team] = Field(..., description="List of teams")


# === Suggestions ===

class SuggestionsResponse(BaseModel):
    """Query suggestions response"""
    suggestions: List[str] = Field(..., description="Suggested queries")


# === Health Check ===

class ServiceStatus(BaseModel):
    """Individual service status"""
    pinecone: str = Field(..., description="Pinecone connection status")
    redis: str = Field(..., description="Redis connection status")
    claude: str = Field(..., description="Claude API status")


class CacheStats(BaseModel):
    """Cache statistics"""
    hit_rate: float = Field(..., description="Cache hit rate (0-1)")
    total_queries: int = Field(..., description="Total queries processed")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Overall status (healthy/unhealthy)")
    services: ServiceStatus = Field(..., description="Service statuses")
    cache_stats: Optional[CacheStats] = Field(None, description="Cache statistics")
    timestamp: datetime = Field(default_factory=datetime.now)


# === Error Response ===

class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now)
