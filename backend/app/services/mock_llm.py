"""
Mock LLM service for offline mode testing
Generates basic responses without requiring internet or Ollama
"""

from typing import List, Dict, Optional
import logging
import random

logger = logging.getLogger(__name__)


class MockLLMService:
    """Mock LLM service for testing offline mode without internet"""

    def __init__(self):
        """Initialize Mock LLM"""
        self.model = "mock-llm-v1"

    def _build_answer_from_context(
        self,
        query: str,
        retrieved_chunks: List[Dict]
    ) -> str:
        """
        Build a basic answer from retrieved chunks

        Args:
            query: User query
            retrieved_chunks: Retrieved chunks from vector search

        Returns:
            Generated answer
        """
        if not retrieved_chunks:
            return (
                "I don't have enough information to answer this question. "
                "Please check if the relevant SOP has been published."
            )

        # Extract text from top chunks
        context_texts = []
        sources = []

        for i, chunk in enumerate(retrieved_chunks[:3]):  # Use top 3 chunks
            metadata = chunk.get("metadata", {})
            text = metadata.get("chunk_text", metadata.get("text", ""))
            sop_title = metadata.get("sop_title", "Unknown SOP")
            score = chunk.get("score", 0)

            if text:
                context_texts.append(text[:300])  # Use first 300 chars
                sources.append(f"{sop_title} ({score:.2%} relevance)")

        if not context_texts:
            return "I found relevant documents but couldn't extract the information."

        # Build simple answer
        answer_parts = [
            f"Based on the available SOPs, here's what I found:\n"
        ]

        # Add context from chunks
        for i, text in enumerate(context_texts, 1):
            answer_parts.append(f"\n{i}. {text.strip()}")
            if not text.strip().endswith('.'):
                answer_parts.append("...")

        # Add sources
        answer_parts.append("\n\nSources:")
        for source in sources:
            answer_parts.append(f"\n- {source}")

        # Add helpful note
        answer_parts.append(
            "\n\nNote: This is a basic offline response. "
            "For more detailed answers, please use online mode."
        )

        return "".join(answer_parts)

    async def generate_response(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        user_context: Optional[Dict] = None,
        images: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Generate mock response

        Args:
            query: User query
            retrieved_chunks: Retrieved chunks from vector search
            user_context: User context
            images: List of base64 encoded images (ignored)
            conversation_history: Previous conversation messages (ignored)

        Returns:
            Response dict with answer and metadata
        """
        try:
            logger.info(f"[Mock LLM] Generating response for query: {query[:50]}...")
            logger.info(f"[Mock LLM] Retrieved {len(retrieved_chunks)} chunks")

            # Generate basic answer
            answer = self._build_answer_from_context(query, retrieved_chunks)

            # Calculate simple confidence based on top chunk score
            confidence = 0.6  # Base confidence for mock
            if retrieved_chunks:
                top_score = retrieved_chunks[0].get("score", 0)
                confidence = min(0.5 + (top_score * 0.3), 0.85)

            # Mock token usage
            tokens_used = len(query.split()) + len(answer.split())

            logger.info(f"[Mock LLM] Generated answer ({len(answer)} chars, confidence: {confidence:.2f})")

            return {
                "answer": answer,
                "confidence": confidence,
                "model": self.model,
                "tokens_used": tokens_used
            }

        except Exception as e:
            logger.error(f"[Mock LLM] Error generating response: {e}")
            raise

    async def health_check(self) -> bool:
        """
        Mock health check (always returns True)

        Returns:
            True (always healthy)
        """
        logger.info("[Mock LLM] Health check: OK")
        return True


# Singleton instance
mock_llm_service = MockLLMService()
