"""
Vector store service using Pinecone
"""

from typing import List, Dict, Optional
from pinecone import Pinecone
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Service for vector database operations"""

    def __init__(self):
        """Initialize Pinecone client"""
        self.pc = Pinecone(api_key=settings.pinecone_api_key)
        self.index = self.pc.Index(settings.pinecone_index_name)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = None,
        filter_dict: Optional[Dict] = None,
        namespace: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for similar vectors

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filter_dict: Metadata filters (e.g., {"team": "Finance"})
            namespace: Pinecone namespace for multi-tenancy (e.g., "org_4")

        Returns:
            List of matches with metadata
        """
        try:
            if top_k is None:
                top_k = settings.retrieval_top_k

            logger.info(f"Querying Pinecone: namespace={namespace}, top_k={top_k}, filter={filter_dict}")

            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                filter=filter_dict,
                namespace=namespace
            )

            matches = []
            for match in results.matches:
                matches.append({
                    "id": match.id,
                    "score": match.score,
                    "metadata": match.metadata
                })

            logger.info(f"Pinecone returned {len(matches)} matches from namespace {namespace}")

            return matches

        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            raise

    async def get_stats(self) -> Dict:
        """
        Get index statistics

        Returns:
            Index stats dict
        """
        try:
            stats = self.index.describe_index_stats()
            return {
                "total_vectors": stats.total_vector_count,
                "dimension": stats.dimension,
                "index_fullness": stats.index_fullness
            }
        except Exception as e:
            logger.error(f"Error getting vector store stats: {e}")
            raise

    async def health_check(self) -> bool:
        """
        Check if vector store is accessible

        Returns:
            True if healthy, False otherwise
        """
        try:
            stats = await self.get_stats()
            return stats["total_vectors"] > 0
        except Exception as e:
            logger.error(f"Vector store health check failed: {e}")
            return False


# Singleton instance
vector_store_service = VectorStoreService()
