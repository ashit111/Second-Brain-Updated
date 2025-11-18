"""
Ollama LLM service for offline mode
Provides local LLM inference using Ollama with Llama 3.2
"""

from typing import List, Dict, Optional
import httpx
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class OllamaLLMService:
    """Service for Ollama LLM operations (offline mode)"""

    def __init__(self):
        """Initialize Ollama client"""
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT

    def _build_system_prompt(self) -> str:
        """
        Build system prompt for Ollama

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
2. Answer ONLY based on the provided context from SOPs
3. Be clear, concise, and actionable
4. Use step-by-step instructions when relevant
5. Always cite sources using [Source: Team Name SOP]
6. If you cannot answer with the given context, say "I don't have enough information about this. Please contact [relevant team] for help." (in the same language as the question)
7. Tailor your response to the user's role and team
8. Use professional but friendly language
9. If the answer would benefit from a diagram or flowchart, mention that in your response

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
            conversation_history: Previous conversation messages

        Returns:
            User prompt string
        """
        # Build context from retrieved chunks
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            metadata = chunk.get("metadata", {})
            text = metadata.get("text", "")
            team = metadata.get("team", "Unknown")
            source = metadata.get("source", "Unknown")

            context_parts.append(f"""
Context {i} [Source: {team} - {source}]:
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
            history_context += "\nUse this conversation history to understand context and references.\n"

        # Build full prompt
        prompt = f"""
{user_info}{history_context}
Context from Spinach SOPs:
{context}

---

User Question: {query}

Please answer the question based on the context provided above. Remember to:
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
        Generate response using Ollama

        Args:
            query: User query
            retrieved_chunks: Retrieved chunks from vector search
            user_context: User context
            images: List of base64 encoded images (not supported by Ollama text models)
            conversation_history: Previous conversation messages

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

            # Build messages for Ollama API
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            # Call Ollama API
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 2000,
                        }
                    }
                )

                if response.status_code != 200:
                    error_detail = response.text
                    logger.error(f"Ollama API error: {error_detail}")
                    raise Exception(f"Ollama API returned status {response.status_code}: {error_detail}")

                result = response.json()

            # Extract answer
            answer = result.get("message", {}).get("content", "")

            if not answer:
                raise Exception("Empty response from Ollama")

            # Calculate confidence (simple heuristic)
            confidence = self._calculate_confidence(answer, retrieved_chunks)

            # Get token usage if available
            eval_count = result.get("eval_count", 0)
            prompt_eval_count = result.get("prompt_eval_count", 0)
            total_tokens = eval_count + prompt_eval_count

            return {
                "answer": answer,
                "confidence": confidence,
                "model": self.model,
                "tokens_used": total_tokens
            }

        except httpx.ConnectError as e:
            logger.error(f"Cannot connect to Ollama at {self.base_url}. Is Ollama running?")
            raise Exception(
                f"Cannot connect to Ollama. Please ensure Ollama is installed and running. "
                f"Visit https://ollama.ai for installation instructions. Error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Error generating Ollama LLM response: {e}")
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
        Check if Ollama is accessible

        Returns:
            True if healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False


# Singleton instance
ollama_llm_service = OllamaLLMService()
