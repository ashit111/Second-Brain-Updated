"""
ChromaDB vector store service for offline mode
Provides local vector storage without requiring internet connection
"""

from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from app.core.config import settings
import logging
import json

logger = logging.getLogger(__name__)


class ChromaDBVectorStore:
    """Service for ChromaDB vector operations (offline mode)"""

    def __init__(self):
        """Initialize ChromaDB client"""
        self.persist_directory = settings.CHROMADB_PERSIST_DIRECTORY
        self.collection_name = settings.CHROMADB_COLLECTION_NAME
        self.client = None
        self.collection = None

    def connect(self):
        """Connect to ChromaDB and get/create collection"""
        try:
            # Initialize persistent ChromaDB client
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )

            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}  # Use cosine similarity
            )

            logger.info(f"✅ Connected to ChromaDB (offline mode) at {self.persist_directory}")
            logger.info(f"   Collection: {self.collection_name}, Documents: {self.collection.count()}")

        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB: {e}")
            raise

    async def upsert(
        self,
        vectors: List[List[float]],
        metadata_list: List[Dict],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Upsert vectors to ChromaDB

        Args:
            vectors: List of embedding vectors
            metadata_list: List of metadata dicts
            ids: Optional list of IDs (will be generated if not provided)

        Returns:
            List of vector IDs
        """
        if not self.collection:
            raise Exception("ChromaDB not connected. Call connect() first.")

        try:
            # Generate IDs if not provided
            if not ids:
                import uuid
                ids = [str(uuid.uuid4()) for _ in range(len(vectors))]

            # ChromaDB requires documents (text) for each vector
            # Extract text from metadata or use empty string
            documents = [
                meta.get("text", f"Document {i}")
                for i, meta in enumerate(metadata_list)
            ]

            # Convert metadata to JSON strings for ChromaDB storage
            # ChromaDB doesn't support nested dicts, so we store as JSON strings
            chroma_metadata = []
            for meta in metadata_list:
                # Keep only simple types, store complex ones as JSON
                simple_meta = {}
                for key, value in meta.items():
                    if isinstance(value, (str, int, float, bool)):
                        simple_meta[key] = value
                    else:
                        simple_meta[f"{key}_json"] = json.dumps(value)
                chroma_metadata.append(simple_meta)

            # Upsert to ChromaDB
            self.collection.upsert(
                ids=ids,
                embeddings=vectors,
                metadatas=chroma_metadata,
                documents=documents
            )

            logger.info(f"✅ Upserted {len(vectors)} vectors to ChromaDB")
            return ids

        except Exception as e:
            logger.error(f"Error upserting to ChromaDB: {e}")
            raise

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar vectors in ChromaDB

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            filter_dict: Metadata filters (e.g., {"team": "Engineering"})

        Returns:
            List of matched documents with scores and metadata
        """
        if not self.collection:
            raise Exception("ChromaDB not connected. Call connect() first.")

        try:
            # Build ChromaDB where filter
            where_filter = None
            if filter_dict:
                # Simple single-key filter for now
                where_filter = filter_dict

            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter if where_filter else None,
                include=["metadatas", "documents", "distances"]
            )

            # Transform ChromaDB results to match Pinecone format
            matches = []
            if results and results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    vector_id = results['ids'][0][i]
                    distance = results['distances'][0][i]
                    metadata = results['metadatas'][0][i]
                    document = results['documents'][0][i]

                    # Convert distance to similarity score (1 - cosine_distance)
                    # ChromaDB returns cosine distance (0-2), convert to similarity (0-1)
                    similarity_score = 1.0 - (distance / 2.0)

                    # Reconstruct complex metadata from JSON strings
                    reconstructed_meta = {}
                    for key, value in metadata.items():
                        if key.endswith('_json'):
                            original_key = key[:-5]  # Remove '_json' suffix
                            reconstructed_meta[original_key] = json.loads(value)
                        else:
                            reconstructed_meta[key] = value

                    # Add document text if not in metadata
                    if 'text' not in reconstructed_meta:
                        reconstructed_meta['text'] = document

                    matches.append({
                        "id": vector_id,
                        "score": similarity_score,
                        "metadata": reconstructed_meta
                    })

            logger.info(f"🔍 ChromaDB search returned {len(matches)} results")
            return matches

        except Exception as e:
            logger.error(f"Error searching ChromaDB: {e}")
            raise

    async def delete(self, ids: List[str]) -> bool:
        """
        Delete vectors by IDs

        Args:
            ids: List of vector IDs to delete

        Returns:
            True if successful
        """
        if not self.collection:
            raise Exception("ChromaDB not connected. Call connect() first.")

        try:
            self.collection.delete(ids=ids)
            logger.info(f"🗑️  Deleted {len(ids)} vectors from ChromaDB")
            return True

        except Exception as e:
            logger.error(f"Error deleting from ChromaDB: {e}")
            raise

    async def delete_by_filter(self, filter_dict: Dict) -> bool:
        """
        Delete vectors by metadata filter

        Args:
            filter_dict: Metadata filter (e.g., {"sop_id": 123})

        Returns:
            True if successful
        """
        if not self.collection:
            raise Exception("ChromaDB not connected. Call connect() first.")

        try:
            # Get all IDs matching the filter
            results = self.collection.get(
                where=filter_dict,
                include=[]  # We only need IDs
            )

            if results and results['ids']:
                ids_to_delete = results['ids']
                self.collection.delete(ids=ids_to_delete)
                logger.info(f"🗑️  Deleted {len(ids_to_delete)} vectors from ChromaDB with filter {filter_dict}")

            return True

        except Exception as e:
            logger.error(f"Error deleting by filter from ChromaDB: {e}")
            raise

    def get_stats(self) -> Dict:
        """
        Get ChromaDB collection statistics

        Returns:
            Stats dictionary
        """
        if not self.collection:
            return {"error": "Not connected"}

        try:
            count = self.collection.count()
            return {
                "collection_name": self.collection_name,
                "vector_count": count,
                "persist_directory": self.persist_directory
            }

        except Exception as e:
            logger.error(f"Error getting ChromaDB stats: {e}")
            return {"error": str(e)}

    async def health_check(self) -> bool:
        """
        Check ChromaDB health

        Returns:
            True if healthy, False otherwise
        """
        try:
            if not self.collection:
                return False

            # Simple ping by getting count
            _ = self.collection.count()
            return True

        except Exception as e:
            logger.error(f"ChromaDB health check failed: {e}")
            return False


# Singleton instance
chromadb_vector_store = ChromaDBVectorStore()
