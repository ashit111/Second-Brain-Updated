"""
Embeddings Service
Generates 384-dimensional embeddings using sentence-transformers (all-MiniLM-L6-v2)
Compatible with RAG product requirements
"""
from typing import List, Dict, Any
import numpy as np
from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)


class EmbeddingsService:
    """
    Service for generating text embeddings using sentence-transformers

    Model: all-MiniLM-L6-v2
    Dimensions: 384
    Max sequence length: 256 tokens
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        logger.info("Initializing embeddings service with all-MiniLM-L6-v2")

        # Load model (384-dimensional embeddings)
        self.model_name = "all-MiniLM-L6-v2"
        self.embedding_dimension = 384
        self.max_seq_length = 256

        try:
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Embeddings model loaded: {self.model_name}")
            logger.info(f"Embedding dimension: {self.embedding_dimension}")
            logger.info(f"Max sequence length: {self.max_seq_length}")
        except Exception as e:
            logger.error(f"Failed to load embeddings model: {str(e)}")
            raise

        self._initialized = True

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text

        Args:
            text: Input text to embed

        Returns:
            List of 384 floats representing the embedding vector

        Example:
            >>> embedding = embeddings_service.generate_embedding("This is a test")
            >>> len(embedding)
            384
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        try:
            # Generate embedding
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,  # Normalize for cosine similarity
            )

            # Convert to list for JSON serialization
            embedding_list = embedding.tolist()

            # Validate dimension
            if len(embedding_list) != self.embedding_dimension:
                raise ValueError(
                    f"Expected {self.embedding_dimension} dimensions, "
                    f"got {len(embedding_list)}"
                )

            return embedding_list

        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}")
            raise

    def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = False,
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts (batch processing)

        Args:
            texts: List of input texts
            batch_size: Number of texts to process at once (default: 32)
            show_progress: Show progress bar (default: False)

        Returns:
            List of embedding vectors (each 384-dimensional)

        Example:
            >>> texts = ["First text", "Second text", "Third text"]
            >>> embeddings = embeddings_service.generate_embeddings_batch(texts)
            >>> len(embeddings)
            3
            >>> len(embeddings[0])
            384
        """
        if not texts:
            raise ValueError("Texts list cannot be empty")

        # Filter out empty texts
        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            raise ValueError("All texts are empty")

        try:
            # Generate embeddings in batch
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=show_progress,
            )

            # Convert to list of lists
            embeddings_list = embeddings.tolist()

            # Validate dimensions
            for i, emb in enumerate(embeddings_list):
                if len(emb) != self.embedding_dimension:
                    raise ValueError(
                        f"Embedding {i}: Expected {self.embedding_dimension} dimensions, "
                        f"got {len(emb)}"
                    )

            logger.info(f"Generated {len(embeddings_list)} embeddings successfully")
            return embeddings_list

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {str(e)}")
            raise

    def cosine_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float],
    ) -> float:
        """
        Calculate cosine similarity between two embeddings

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score (0 to 1, where 1 is most similar)

        Example:
            >>> emb1 = embeddings_service.generate_embedding("cat")
            >>> emb2 = embeddings_service.generate_embedding("kitten")
            >>> similarity = embeddings_service.cosine_similarity(emb1, emb2)
            >>> similarity > 0.7  # Should be high similarity
            True
        """
        if len(embedding1) != self.embedding_dimension:
            raise ValueError(f"embedding1 must have {self.embedding_dimension} dimensions")

        if len(embedding2) != self.embedding_dimension:
            raise ValueError(f"embedding2 must have {self.embedding_dimension} dimensions")

        # Convert to numpy arrays
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        # Calculate cosine similarity
        # Since embeddings are already normalized, dot product = cosine similarity
        similarity = np.dot(vec1, vec2)

        return float(similarity)

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the embeddings model

        Returns:
            Dictionary with model metadata
        """
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "max_sequence_length": self.max_seq_length,
            "normalization": "L2 (for cosine similarity)",
            "framework": "sentence-transformers",
            "base_model": "MiniLM-L6",
        }


# Singleton instance - lazy initialization
# Will be created only when first accessed (when USE_GEMINI_FILE_SEARCH=false)
embeddings_service = None

def get_embeddings_service():
    """Get or create the embeddings service singleton"""
    global embeddings_service
    if embeddings_service is None:
        embeddings_service = EmbeddingsService()
    return embeddings_service
