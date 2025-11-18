"""
Embedding generation service using sentence-transformers (local, no API key needed)
Works perfectly with Claude for RAG applications
"""

from typing import List
from sentence_transformers import SentenceTransformer
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating text embeddings using sentence-transformers (local)"""

    def __init__(self):
        """Initialize sentence-transformers model"""
        logger.info(f"Loading embedding model: {settings.embedding_model}")

        # Load the model (downloads on first use, then cached locally)
        self.model = SentenceTransformer(settings.embedding_model)
        self.dimension = settings.embedding_dimension

        logger.info(f"Embedding model loaded successfully. Dimension: {self.dimension}")

    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text

        Args:
            text: Input text

        Returns:
            Embedding vector
        """
        try:
            # Generate embedding using sentence-transformers
            embedding = self.model.encode(text, normalize_embeddings=True)
            return embedding.tolist()

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts (batched for efficiency)

        Args:
            texts: List of input texts

        Returns:
            List of embedding vectors
        """
        try:
            # Batch encoding is much faster than individual encoding
            embeddings = self.model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=True
            )
            return [emb.tolist() for emb in embeddings]

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise


# Singleton instance
embedding_service = EmbeddingService()
