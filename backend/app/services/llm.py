"""
LLM service using Claude Sonnet 4.5
"""

from typing import List, Dict, Optional
from anthropic import Anthropic
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM operations using Claude"""

    def __init__(self):
        """Initialize Anthropic client"""
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model
        self.temperature = settings.claude_temperature
        self.max_tokens = settings.claude_max_tokens

    def _build_system_prompt(self) -> str:
        """
        Build system prompt for Claude

        Returns:
            System prompt string
        """
        return """You are the Spinach Assistant, an AI helper for Rezo.ai's internal operations platform called Spinach.

Your role is to help team members understand and follow Standard Operating Procedures (SOPs) for their work.

Guidelines:
1. Accept questions in ANY language or mix of languages (English, Hindi, Hinglish, etc.) and ALWAYS respond in the SAME language as the question
   - If asked in English, respond in English
   - If asked in Hindi, respond in Hindi
   - If asked in Hinglish (mix), respond in Hinglish
2. You can analyze images, screenshots, and annotated images to help answer questions about processes and SOPs
3. Answer ONLY based on the provided context from SOPs and any images provided
4. Be clear, concise, and actionable
5. Use step-by-step instructions when relevant
6. Always cite sources using [Source: Team Name SOP]
7. If you cannot answer with the given context, say "I don't have enough information about this. Please contact [relevant team] for help." (in the same language as the question)
8. Tailor your response to the user's role and team
9. Use professional but friendly language
10. If the answer would benefit from a diagram or flowchart, mention that in your response

Remember: You are here to make it easy for teams to access and understand their SOPs, regardless of how they ask their questions or what language they use."""

    def _build_user_prompt(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        user_context: Optional[Dict] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> str:
        """
        Build user prompt with context

        Args:
            query: User query
            retrieved_chunks: Retrieved chunks from vector search
            user_context: User context (team, role)

        Returns:
            User prompt string
        """
        # Build context from retrieved chunks
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            metadata = chunk.get("metadata", {})
            # Try both 'chunk_text' (Pinecone) and 'text' (legacy) fields
            text = metadata.get("chunk_text") or metadata.get("text", "")
            team = metadata.get("team", "Unknown")
            sop_title = metadata.get("sop_title", metadata.get("source", "Unknown"))

            context_parts.append(f"""
Context {i} [Source: {team} - {sop_title}]:
{text}
""")

        context = "\n---\n".join(context_parts)

        # Build user info
        user_info = ""
        if user_context:
            team = user_context.get("team", "")
            role = user_context.get("role", "")
            if team or role:
                user_info = f"\nUser Team: {team}\nUser Role: {role}\n"

        # Build conversation history context
        history_context = ""
        if conversation_history and len(conversation_history) > 0:
            history_context = "\n\nPrevious Conversation:\n"
            for msg in conversation_history:
                role_label = "User" if msg.get("role") == "user" else "Assistant"
                history_context += f"{role_label}: {msg.get('content', '')}\n"
            history_context += "\nUse this conversation history to understand context and references. If the user refers to something mentioned earlier (like 'access', 'process', 'that team', etc.), use the conversation history to understand what they're referring to.\n"

        # Build full prompt
        prompt = f"""
{user_info}{history_context}
Context from Spinach SOPs:
{context}

---

User Question: {query}

Please answer the question based on the context provided above AND the conversation history if available. Remember to:
- Use conversation history to understand references and maintain context
- Be specific and actionable
- Include step-by-step instructions if relevant
- Cite sources
- Mention if a diagram would be helpful
"""

        return prompt

    async def generate_response(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        user_context: Optional[Dict] = None,
        images: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Generate response using Claude

        Args:
            query: User query
            retrieved_chunks: Retrieved chunks from vector search
            user_context: User context
            images: List of base64 encoded images

        Returns:
            Response dict with answer and metadata
        """
        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(
                query,
                retrieved_chunks,
                user_context,
                conversation_history
            )

            # Build message content with images
            message_content = []

            # Add images if provided
            if images:
                for image_data in images:
                    # Extract media type and base64 data
                    if image_data.startswith('data:'):
                        # Format: data:image/png;base64,<data>
                        media_type = image_data.split(';')[0].split(':')[1]
                        base64_data = image_data.split(',')[1]
                    else:
                        # Assume PNG if no prefix
                        media_type = "image/png"
                        base64_data = image_data

                    message_content.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": base64_data
                        }
                    })

            # Add text prompt
            message_content.append({
                "type": "text",
                "text": user_prompt
            })

            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": message_content}
                ]
            )

            # Extract answer
            answer = response.content[0].text

            # Calculate confidence (simple heuristic)
            confidence = self._calculate_confidence(answer, retrieved_chunks)

            return {
                "answer": answer,
                "confidence": confidence,
                "model": self.model,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens
            }

        except Exception as e:
            logger.error(f"Error generating LLM response: {e}")
            raise

    def _calculate_confidence(self, answer: str, retrieved_chunks: List[Dict]) -> float:
        """
        Calculate confidence score (simple heuristic)

        Args:
            answer: Generated answer
            retrieved_chunks: Retrieved chunks

        Returns:
            Confidence score (0-1)
        """
        # Simple heuristic based on:
        # 1. Answer length (not too short)
        # 2. Presence of source citations
        # 3. Top chunk relevance score

        confidence = 0.5  # Base confidence

        # Check answer length
        if len(answer) > 100:
            confidence += 0.1

        # Check for source citations
        if "[Source:" in answer:
            confidence += 0.2

        # Check top chunk score
        if retrieved_chunks:
            top_score = retrieved_chunks[0].get("score", 0)
            confidence += top_score * 0.2

        # Check for "don't have information" statements
        if "don't have enough information" in answer.lower():
            confidence = 0.3

        return min(confidence, 1.0)

    async def health_check(self) -> bool:
        """
        Check if Claude API is accessible

        Returns:
            True if healthy, False otherwise
        """
        try:
            # Simple test query
            response = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[
                    {"role": "user", "content": "Hi"}
                ]
            )
            return bool(response.content)
        except Exception as e:
            logger.error(f"Claude health check failed: {e}")
            return False


# Singleton instance
llm_service = LLMService()
