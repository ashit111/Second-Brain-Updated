"""
Pinecone Service
Manages vector storage and retrieval in Pinecone for RAG integration
"""
from typing import List, Dict, Any, Optional
import os
import logging
from pinecone import Pinecone, ServerlessSpec
import time

from app.config import settings

logger = logging.getLogger(__name__)


class PineconeService:
    """
    Service for managing vectors in Pinecone

    Configuration:
    - Index name: sop-embeddings (from environment)
    - Dimension: 384 (all-MiniLM-L6-v2)
    - Metric: cosine similarity
    - Cloud: AWS
    - Region: us-east-1 (default)

    Vector Format:
    - id: "sop_{sop_id}_chunk_{chunk_index}"
    - values: [384 floats]
    - metadata: {
        sop_id, sop_title, chunk_index, total_chunks,
        word_count, section_title, category, team, ...
      }
    """

    def __init__(self):
        """Initialize Pinecone connection (lazy - only connects when first used)"""
        # Use settings object which loads from .env file via Pydantic
        self.api_key = settings.pinecone_api_key
        self.environment = settings.pinecone_environment
        self.index_name = settings.pinecone_index_name

        # Don't fail on init if API key is missing - fail only when methods are called
        # This allows the service to be imported without requiring Pinecone for other deployment modes
        self.pc = None
        self.index = None
        self.dimension = settings.pinecone_dimension
        self.metric = "cosine"
        self._initialized = False

        logger.info(f"Pinecone service created (will initialize on first use)")

    def _ensure_initialized(self):
        """Ensure Pinecone is initialized before use (lazy initialization)"""
        if self._initialized:
            return

        if not self.api_key:
            raise ValueError(
                "PINECONE_API_KEY environment variable not set. "
                "This is required for online-proprietary deployment mode. "
                "If you're using online-gemini or offline mode, this shouldn't be called."
            )

        logger.info(f"Initializing Pinecone connection: index={self.index_name}")

        # Initialize Pinecone
        self.pc = Pinecone(api_key=self.api_key)

        # Get or create index
        self._ensure_index_exists()

        # Connect to index
        self.index = self.pc.Index(self.index_name)
        self._initialized = True
        logger.info(f"Connected to Pinecone index: {self.index_name}")

    def _ensure_index_exists(self):
        """Create index if it doesn't exist"""
        try:
            # Check if index exists
            existing_indexes = [index.name for index in self.pc.list_indexes()]

            if self.index_name not in existing_indexes:
                logger.info(f"Creating Pinecone index: {self.index_name}")

                # Create index with serverless spec
                self.pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric=self.metric,
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=self.environment,
                    ),
                )

                # Wait for index to be ready
                logger.info("Waiting for index to be ready...")
                time.sleep(10)  # Give it time to initialize

                logger.info(f"Index {self.index_name} created successfully")
            else:
                logger.info(f"Index {self.index_name} already exists")

        except Exception as e:
            logger.error(f"Failed to ensure index exists: {str(e)}")
            raise

    def upsert_vectors(
        self,
        vectors: List[Dict[str, Any]],
        namespace: Optional[str] = None,
        batch_size: int = 100,
    ) -> Dict[str, Any]:
        """
        Upsert vectors to Pinecone

        Args:
            vectors: List of vector dictionaries with 'id', 'values', 'metadata'
            namespace: Optional namespace for multi-tenancy (organization_id)
            batch_size: Number of vectors to upsert at once

        Returns:
            Dictionary with upsert statistics

        Example:
            >>> vectors = [
            ...     {
            ...         "id": "sop_123_chunk_0",
            ...         "values": [0.1, 0.2, ...],  # 384 floats
            ...         "metadata": {
            ...             "sop_id": 123,
            ...             "sop_title": "Docker Guide",
            ...             "chunk_index": 0,
            ...             "chunk_text": "Content here...",
            ...         }
            ...     }
            ... ]
            >>> result = pinecone_service.upsert_vectors(vectors, namespace="org_1")
        """
        self._ensure_initialized()  # Lazy init

        if not vectors:
            raise ValueError("Vectors list cannot be empty")

        try:
            total_upserted = 0
            failed_vectors = []

            # Process in batches
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i : i + batch_size]

                try:
                    # Validate batch
                    for vec in batch:
                        if "id" not in vec or "values" not in vec:
                            raise ValueError(
                                f"Vector missing required fields: {vec.get('id', 'unknown')}"
                            )

                        if len(vec["values"]) != self.dimension:
                            raise ValueError(
                                f"Vector {vec['id']}: Expected {self.dimension} dimensions, "
                                f"got {len(vec['values'])}"
                            )

                    # Upsert batch
                    response = self.index.upsert(
                        vectors=batch,
                        namespace=namespace,
                    )

                    total_upserted += response.upserted_count
                    logger.info(
                        f"Upserted batch {i // batch_size + 1}: "
                        f"{response.upserted_count} vectors"
                    )

                except Exception as e:
                    logger.error(f"Failed to upsert batch {i // batch_size + 1}: {str(e)}")
                    failed_vectors.extend([v["id"] for v in batch])

            return {
                "total_vectors": len(vectors),
                "upserted": total_upserted,
                "failed": len(failed_vectors),
                "failed_ids": failed_vectors,
                "namespace": namespace,
            }

        except Exception as e:
            logger.error(f"Failed to upsert vectors: {str(e)}")
            raise

    def query_vectors(
        self,
        query_vector: List[float],
        top_k: int = 10,
        namespace: Optional[str] = None,
        filter_metadata: Optional[Dict[str, Any]] = None,
        include_metadata: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Query similar vectors from Pinecone

        Args:
            query_vector: Query embedding (384 dimensions)
            top_k: Number of results to return
            namespace: Optional namespace to query
            filter_metadata: Optional metadata filters
            include_metadata: Include metadata in results

        Returns:
            List of matches with id, score, and metadata

        Example:
            >>> query_emb = embeddings_service.generate_embedding("How to deploy Docker?")
            >>> results = pinecone_service.query_vectors(
            ...     query_vector=query_emb,
            ...     top_k=5,
            ...     namespace="org_1",
            ...     filter_metadata={"category": "DevOps"}
            ... )
        """
        self._ensure_initialized()  # Lazy init

        if len(query_vector) != self.dimension:
            raise ValueError(
                f"Query vector must have {self.dimension} dimensions, "
                f"got {len(query_vector)}"
            )

        try:
            response = self.index.query(
                vector=query_vector,
                top_k=top_k,
                namespace=namespace,
                filter=filter_metadata,
                include_metadata=include_metadata,
            )

            # Format results
            matches = []
            for match in response.matches:
                matches.append(
                    {
                        "id": match.id,
                        "score": match.score,
                        "metadata": match.metadata if include_metadata else None,
                    }
                )

            logger.info(f"Query returned {len(matches)} matches")
            return matches

        except Exception as e:
            logger.error(f"Failed to query vectors: {str(e)}")
            raise

    def delete_vectors(
        self,
        vector_ids: Optional[List[str]] = None,
        namespace: Optional[str] = None,
        filter_metadata: Optional[Dict[str, Any]] = None,
        delete_all: bool = False,
    ) -> Dict[str, Any]:
        """
        Delete vectors from Pinecone

        Args:
            vector_ids: List of vector IDs to delete
            namespace: Namespace to delete from
            filter_metadata: Delete vectors matching filter
            delete_all: Delete all vectors in namespace (use with caution!)

        Returns:
            Dictionary with deletion statistics

        Example:
            >>> # Delete specific SOP chunks
            >>> pinecone_service.delete_vectors(
            ...     vector_ids=["sop_123_chunk_0", "sop_123_chunk_1"],
            ...     namespace="org_1"
            ... )
            >>> # Delete all chunks from SOP 123
            >>> pinecone_service.delete_vectors(
            ...     filter_metadata={"sop_id": 123},
            ...     namespace="org_1"
            ... )
        """
        self._ensure_initialized()  # Lazy init

        try:
            if delete_all and not namespace:
                raise ValueError(
                    "delete_all requires namespace to prevent accidental deletion"
                )

            if delete_all:
                logger.warning(f"Deleting all vectors in namespace: {namespace}")
                self.index.delete(delete_all=True, namespace=namespace)
                return {"deleted": "all", "namespace": namespace}

            elif vector_ids:
                logger.info(f"Deleting {len(vector_ids)} vectors")
                self.index.delete(ids=vector_ids, namespace=namespace)
                return {"deleted": len(vector_ids), "namespace": namespace}

            elif filter_metadata:
                logger.info(f"Deleting vectors matching filter: {filter_metadata}")
                self.index.delete(filter=filter_metadata, namespace=namespace)
                return {"deleted": "filtered", "filter": filter_metadata, "namespace": namespace}

            else:
                raise ValueError(
                    "Must specify vector_ids, filter_metadata, or delete_all=True"
                )

        except Exception as e:
            logger.error(f"Failed to delete vectors: {str(e)}")
            raise

    def get_index_stats(self, namespace: Optional[str] = None) -> Dict[str, Any]:
        """
        Get statistics about the index

        Args:
            namespace: Optional namespace to get stats for

        Returns:
            Dictionary with index statistics
        """
        self._ensure_initialized()  # Lazy init

        try:
            stats = self.index.describe_index_stats()

            if namespace:
                namespace_stats = stats.namespaces.get(namespace, {})
                return {
                    "namespace": namespace,
                    "vector_count": namespace_stats.get("vector_count", 0),
                }
            else:
                return {
                    "dimension": stats.dimension,
                    "total_vector_count": stats.total_vector_count,
                    "namespaces": {
                        ns: {"vector_count": data.vector_count}
                        for ns, data in stats.namespaces.items()
                    },
                }

        except Exception as e:
            logger.error(f"Failed to get index stats: {str(e)}")
            raise

    def verify_vectors_exist(
        self,
        vector_ids: List[str],
        namespace: Optional[str] = None,
    ) -> Dict[str, bool]:
        """
        Verify that vectors exist in Pinecone

        Args:
            vector_ids: List of vector IDs to check
            namespace: Namespace to check

        Returns:
            Dictionary mapping vector_id to exists (bool)

        Example:
            >>> verification = pinecone_service.verify_vectors_exist(
            ...     vector_ids=["sop_123_chunk_0", "sop_123_chunk_1"],
            ...     namespace="org_1"
            ... )
            >>> verification["sop_123_chunk_0"]
            True
        """
        self._ensure_initialized()  # Lazy init

        try:
            results = {}

            # Fetch vectors
            fetch_response = self.index.fetch(ids=vector_ids, namespace=namespace)

            # Check existence
            for vector_id in vector_ids:
                results[vector_id] = vector_id in fetch_response.vectors

            verified_count = sum(results.values())
            logger.info(
                f"Verified {verified_count}/{len(vector_ids)} vectors exist"
            )

            return results

        except Exception as e:
            logger.error(f"Failed to verify vectors: {str(e)}")
            raise

    def format_vector_id(self, sop_id: int, chunk_index: int) -> str:
        """
        Generate standard vector ID format

        Args:
            sop_id: SOP database ID
            chunk_index: Chunk index (0-based)

        Returns:
            Formatted vector ID: "sop_{sop_id}_chunk_{chunk_index}"
        """
        return f"sop_{sop_id}_chunk_{chunk_index}"


# Singleton instance (lazy initialization)
_pinecone_service_instance = None


def get_pinecone_service() -> PineconeService:
    """Get or create Pinecone service instance"""
    global _pinecone_service_instance
    if _pinecone_service_instance is None:
        _pinecone_service_instance = PineconeService()
    return _pinecone_service_instance
