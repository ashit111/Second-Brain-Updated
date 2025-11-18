"""
RAG (Retrieval-Augmented Generation) orchestration service
Coordinates the complete query pipeline
Supports both Pinecone (legacy) and Gemini File Search
"""

from typing import Dict, Optional, List
import time
import uuid
import logging
from app.services.cache import cache_service
from app.services.llm import llm_service
from app.services.gemini_file_search_service import get_gemini_service
from app.config import settings

logger = logging.getLogger(__name__)

# Lazy imports for Pinecone/offline mode services (heavy models)
def _get_embedding_service():
    """Lazy import for embedding service (only needed for Pinecone/offline mode)"""
    from app.services.embeddings import embedding_service
    return embedding_service

def _get_vector_store_service():
    """Lazy import for vector store service (only needed for Pinecone/offline mode)"""
    from app.services.vector_store import vector_store_service
    return vector_store_service


class RAGService:
    """Service for orchestrating RAG pipeline"""

    def __init__(self):
        """Initialize RAG service"""
        # These are always loaded (lightweight)
        self.cache_service = cache_service
        self.llm_service = llm_service

        # These are lazy-loaded only when needed (for Pinecone/offline mode)
        self._embedding_service = None
        self._vector_store = None
        self._chromadb_store = None
        self._ollama_llm = None

    @property
    def embedding_service(self):
        """Lazy-load embedding service only when accessed (for offline/Pinecone mode)"""
        if self._embedding_service is None:
            logger.info("Lazy-loading embedding service for offline/Pinecone mode...")
            self._embedding_service = _get_embedding_service()
        return self._embedding_service

    @property
    def vector_store(self):
        """Lazy-load vector store service only when accessed (for offline/Pinecone mode)"""
        if self._vector_store is None:
            logger.info("Lazy-loading vector store service for offline/Pinecone mode...")
            self._vector_store = _get_vector_store_service()
        return self._vector_store

    @property
    def chromadb_store(self):
        """Lazy-load ChromaDB vector store service (for offline mode)"""
        if self._chromadb_store is None:
            logger.info("Lazy-loading ChromaDB vector store for offline mode...")
            from app.services.chromadb_store import chromadb_vector_store
            self._chromadb_store = chromadb_vector_store
            # Initialize connection
            self._chromadb_store.connect()
        return self._chromadb_store

    @property
    def ollama_llm(self):
        """Lazy-load Ollama LLM service (for offline mode)"""
        if self._ollama_llm is None:
            logger.info("Lazy-loading Ollama LLM service for offline mode...")
            from app.services.ollama_llm import ollama_llm_service
            self._ollama_llm = ollama_llm_service
        return self._ollama_llm

    async def process_query(
        self,
        query: str,
        user_context: Optional[Dict] = None,
        options: Optional[Dict] = None,
        images: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Process user query through complete RAG pipeline

        Args:
            query: User query string
            user_context: User context (team, role)
            options: Query options (enable_cache, filters)
            images: List of base64 encoded images

        Returns:
            Query response dict
        """
        start_time = time.time()
        query_id = str(uuid.uuid4())

        logger.info(f"Processing query [{query_id}]: {query[:100]}...")

        try:
            # Extract options
            enable_cache = options.get("enable_cache", True) if options else True
            metadata_filters = options.get("filters") if options else None
            top_k = options.get("top_k", settings.retrieval_top_k) if options else settings.retrieval_top_k

            # Step 1: Get organization deployment settings (before generating embeddings)
            # This allows us to skip embeddings for Gemini File Search mode
            deployment_mode = "online"  # Default
            rag_provider = "gemini"  # Default
            vector_store_type = "pinecone"  # Default
            llm_provider = "claude"  # Default

            if user_context and 'organization_id' in user_context:
                from app.models.organization import Organization
                from app.core.database import SessionLocal

                db = SessionLocal()
                try:
                    organization = db.query(Organization).filter(
                        Organization.id == user_context['organization_id']
                    ).first()

                    if organization:
                        deployment_mode = organization.deployment_mode or "online"
                        rag_provider = organization.rag_provider or "gemini"
                        vector_store_type = organization.vector_store_type or "pinecone"
                        llm_provider = organization.llm_provider or "claude"

                        logger.info(
                            f"[{query_id}] Organization settings: "
                            f"deployment={deployment_mode}, rag={rag_provider}, "
                            f"vector_store={vector_store_type}, llm={llm_provider}"
                        )
                finally:
                    db.close()

            # Step 2: Generate embeddings only if needed (not for Gemini File Search)
            query_embedding = None
            cached_response = None

            if deployment_mode == "online" and rag_provider == "gemini":
                # Gemini File Search doesn't need embeddings
                logger.info(f"[{query_id}] Skipping embeddings for Gemini File Search mode")
            else:
                # Generate embeddings for Pinecone/ChromaDB modes
                logger.info(f"[{query_id}] Generating query embedding...")
                query_embedding = await self.embedding_service.generate_embedding(query)

                # Check cache (only for modes using embeddings)
                if enable_cache:
                    logger.info(f"[{query_id}] Checking cache...")
                    cached_response = await self.cache_service.get_cached_response(
                        query,
                        query_embedding,
                        user_context
                    )

                if cached_response:
                    logger.info(f"[{query_id}] Cache HIT - returning cached response")
                    response_time_ms = int((time.time() - start_time) * 1000)

                    return {
                        "query_id": query_id,
                        "query": query,
                        "answer": cached_response["response"]["answer"],
                        "sources": cached_response["response"].get("sources", []),
                        "confidence": cached_response["response"].get("confidence", 0.0),
                        "enhanced_outputs": cached_response["response"].get("enhanced_outputs"),
                        "cached": True,
                        "response_time_ms": response_time_ms,
                        "metadata": {
                            "user_context": user_context,
                            "from_cache": True
                        }
                    }

            # Initialize variables that will be used across all paths
            retrieved_chunks = []
            sources = []
            llm_response = {}

            # Step 3: Route based on deployment mode
            if deployment_mode == "online" and rag_provider == "gemini":
                # ============================================================
                # MODE 1: Online + Gemini File Search
                # End-to-end Gemini (retrieval + generation)
                # ============================================================
                logger.info(f"[{query_id}] Using Gemini File Search (online mode)...")
                gemini_result = await self._query_gemini_file_search(query, user_context)

                if not gemini_result:
                    logger.warning(f"[{query_id}] No relevant content found in Gemini File Search")
                    return self._build_no_results_response(query_id, query, start_time, user_context)

                # Use Gemini's answer directly
                logger.info(f"[{query_id}] Using Gemini's generated answer")

                llm_response = {
                    "answer": gemini_result["answer"],
                    "confidence": 0.85,
                    "model": gemini_result["model_used"],
                    "tokens_used": 0
                }

                sources = gemini_result.get("citations", [])
                grounding_metadata = gemini_result.get("grounding_metadata", {})
                grounding_chunks = grounding_metadata.get("groundingChunks", []) if grounding_metadata else []
                retrieved_chunks = grounding_chunks

            elif deployment_mode == "online" and rag_provider == "proprietary":
                # ============================================================
                # MODE 2: Online + Proprietary RAG (Pinecone + Claude)
                # ============================================================
                logger.info(f"[{query_id}] Using Proprietary RAG (Pinecone + Claude)...")

                # Apply team filter
                if user_context and user_context.get("team") and not metadata_filters:
                    metadata_filters = {"team": user_context["team"]}

                # Get organization namespace for multi-tenancy
                namespace = None
                if user_context and 'organization_id' in user_context:
                    namespace = f"org_{user_context['organization_id']}"
                    logger.info(f"[{query_id}] Using Pinecone namespace: {namespace}")

                # Vector search with Pinecone
                retrieved_chunks = await self.vector_store.search(
                    query_embedding=query_embedding,
                    top_k=top_k,
                    filter_dict=metadata_filters,
                    namespace=namespace
                )

                if not retrieved_chunks:
                    logger.warning(f"[{query_id}] No relevant chunks found in Pinecone")
                    return self._build_no_results_response(query_id, query, start_time, user_context)

                logger.info(f"[{query_id}] Found {len(retrieved_chunks)} chunks from Pinecone")

                # Enrich chunks with full text from database (Pinecone metadata is truncated to 1000 chars)
                retrieved_chunks = await self._enrich_chunks_with_full_text(retrieved_chunks, user_context)

                # Generate response with Claude
                llm_response = await self.llm_service.generate_response(
                    query=query,
                    retrieved_chunks=retrieved_chunks,
                    user_context=user_context,
                    images=images,
                    conversation_history=conversation_history
                )

                sources = self._build_sources(retrieved_chunks)

            elif deployment_mode == "offline" and rag_provider == "proprietary":
                # ============================================================
                # MODE 3: Offline + Proprietary RAG (ChromaDB + Ollama)
                # ============================================================
                logger.info(f"[{query_id}] Using Offline RAG (ChromaDB + Ollama)...")

                # Apply team filter
                if user_context and user_context.get("team") and not metadata_filters:
                    metadata_filters = {"team": user_context["team"]}

                # Vector search with ChromaDB
                retrieved_chunks = await self.chromadb_store.search(
                    query_embedding=query_embedding,
                    top_k=top_k,
                    filter_dict=metadata_filters
                )

                if not retrieved_chunks:
                    logger.warning(f"[{query_id}] No relevant chunks found in ChromaDB")
                    return self._build_no_results_response(query_id, query, start_time, user_context)

                logger.info(f"[{query_id}] Found {len(retrieved_chunks)} chunks from ChromaDB")

                # Generate response with Ollama (or Mock LLM if Ollama unavailable)
                try:
                    # Try Ollama first
                    ollama_healthy = await self.ollama_llm.health_check()
                    if ollama_healthy:
                        logger.info(f"[{query_id}] Using Ollama LLM")
                        llm_response = await self.ollama_llm.generate_response(
                            query=query,
                            retrieved_chunks=retrieved_chunks,
                            user_context=user_context,
                            images=images,
                            conversation_history=conversation_history
                        )
                    else:
                        raise Exception("Ollama not available")
                except Exception as ollama_error:
                    # Fallback to Mock LLM for testing
                    logger.warning(f"[{query_id}] Ollama unavailable ({ollama_error}), using Mock LLM")
                    from app.services.mock_llm import mock_llm_service
                    llm_response = await mock_llm_service.generate_response(
                        query=query,
                        retrieved_chunks=retrieved_chunks,
                        user_context=user_context,
                        images=images,
                        conversation_history=conversation_history
                    )

                sources = self._build_sources(retrieved_chunks)

            else:
                # Invalid configuration - fallback to error
                logger.error(
                    f"[{query_id}] Invalid deployment configuration: "
                    f"mode={deployment_mode}, rag={rag_provider}"
                )
                raise ValueError(
                    f"Invalid deployment configuration: mode={deployment_mode}, rag={rag_provider}"
                )

            # Step 5: Detect enhanced outputs (diagrams, tables)
            enhanced_outputs = self._detect_enhanced_outputs(llm_response["answer"])

            # Step 7: Build response
            response_time_ms = int((time.time() - start_time) * 1000)

            response_data = {
                "query_id": query_id,
                "query": query,
                "answer": llm_response["answer"],
                "sources": sources,
                "confidence": llm_response["confidence"],
                "enhanced_outputs": enhanced_outputs,
                "cached": False,
                "response_time_ms": response_time_ms,
                "metadata": {
                    "user_context": user_context,
                    "model": llm_response["model"],
                    "tokens_used": llm_response["tokens_used"],
                    "retrieved_chunks": len(retrieved_chunks),
                    "from_cache": False
                }
            }

            # Step 8: Cache response
            if enable_cache and llm_response["confidence"] >= settings.confidence_threshold:
                logger.info(f"[{query_id}] Caching response (confidence: {llm_response['confidence']:.2f})...")
                await self.cache_service.cache_response(
                    query=query,
                    query_embedding=query_embedding,
                    response=response_data,
                    user_context=user_context
                )

            logger.info(f"[{query_id}] Query processed successfully in {response_time_ms}ms")
            return response_data

        except Exception as e:
            logger.error(f"[{query_id}] Error processing query: {e}", exc_info=True)
            raise

    async def _enrich_chunks_with_full_text(
        self,
        retrieved_chunks: List[Dict],
        user_context: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Enrich Pinecone chunks with full text from database.

        Pinecone metadata stores only first 1000 chars of chunk_text to stay under 40KB limit.
        This method fetches the FULL chunk content from PostgreSQL database.

        Args:
            retrieved_chunks: Chunks from Pinecone with truncated metadata
            user_context: User context for organization filtering

        Returns:
            Chunks enriched with full 'chunk_text' in metadata
        """
        from app.models.sop_chunk import SOPChunk
        from app.core.database import SessionLocal

        db = SessionLocal()
        try:
            enriched_chunks = []

            for chunk in retrieved_chunks:
                chunk_id = chunk.get("id", "")
                metadata = chunk.get("metadata", {})

                # Parse chunk ID to get SOP ID and chunk index
                # Format: sop_{sop_id}_chunk_{index}
                try:
                    parts = chunk_id.split("_")
                    if len(parts) >= 4 and parts[0] == "sop" and parts[2] == "chunk":
                        sop_id = int(parts[1])
                        chunk_index = int(parts[3])

                        # Fetch full chunk from database
                        db_chunk = db.query(SOPChunk).filter(
                            SOPChunk.sop_id == sop_id,
                            SOPChunk.chunk_index == chunk_index
                        ).first()

                        if db_chunk:
                            # Replace truncated chunk_text with full content from database
                            metadata["chunk_text"] = db_chunk.content
                            logger.debug(f"Enriched {chunk_id} with full text ({len(db_chunk.content)} chars)")
                        else:
                            logger.warning(f"Database chunk not found for {chunk_id}")
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse chunk ID {chunk_id}: {e}")

                # Update chunk with enriched metadata
                chunk["metadata"] = metadata
                enriched_chunks.append(chunk)

            logger.info(f"Enriched {len(enriched_chunks)} chunks with full database content")
            return enriched_chunks

        finally:
            db.close()

    def _build_sources(self, retrieved_chunks: List[Dict]) -> List[Dict]:
        """
        Build sources list from retrieved chunks

        Args:
            retrieved_chunks: Retrieved chunks from vector search

        Returns:
            List of source dicts
        """
        sources = []

        for chunk in retrieved_chunks:
            metadata = chunk.get("metadata", {})

            # Get chunk text - try both "chunk_text" (Pinecone) and "text" (ChromaDB)
            chunk_text = metadata.get("chunk_text") or metadata.get("text", "")
            excerpt = chunk_text[:200] + "..." if len(chunk_text) > 200 else chunk_text

            source = {
                "team": metadata.get("team", "Unknown"),
                "document_id": chunk.get("id", ""),
                "excerpt": excerpt,
                "relevance_score": round(chunk.get("score", 0.0), 3)
            }
            sources.append(source)

        return sources

    def _detect_enhanced_outputs(self, answer: str) -> Optional[Dict]:
        """
        Detect if answer mentions diagrams or tables

        Args:
            answer: LLM generated answer

        Returns:
            Enhanced outputs dict or None
        """
        enhanced = {}

        # Check for diagram mentions
        diagram_keywords = ["diagram", "flowchart", "flow chart", "visual", "chart"]
        if any(keyword in answer.lower() for keyword in diagram_keywords):
            enhanced["diagram_suggested"] = True
            enhanced["diagram_type"] = "flowchart"

        # Check for table mentions
        table_keywords = ["table", "comparison", "matrix", "grid"]
        if any(keyword in answer.lower() for keyword in table_keywords):
            enhanced["table_suggested"] = True

        return enhanced if enhanced else None

    def _build_no_results_response(
        self,
        query_id: str,
        query: str,
        start_time: float,
        user_context: Optional[Dict]
    ) -> Dict:
        """
        Build response when no results found

        Args:
            query_id: Query ID
            query: Original query
            start_time: Query start time
            user_context: User context

        Returns:
            No results response dict
        """
        response_time_ms = int((time.time() - start_time) * 1000)

        return {
            "query_id": query_id,
            "query": query,
            "answer": "I couldn't find relevant information in the knowledge base to answer your question. Please try rephrasing your query or contact your team lead for assistance.",
            "sources": [],
            "confidence": 0.0,
            "enhanced_outputs": None,
            "cached": False,
            "response_time_ms": response_time_ms,
            "metadata": {
                "user_context": user_context,
                "no_results": True
            }
        }

    async def get_suggestions(self, partial_query: str) -> List[str]:
        """
        Get query suggestions

        Args:
            partial_query: Partial query string

        Returns:
            List of suggested queries
        """
        try:
            suggestions = await self.cache_service.get_suggestions(
                partial_query=partial_query,
                limit=5
            )
            return suggestions
        except Exception as e:
            logger.error(f"Error getting suggestions: {e}")
            return []

    async def _query_gemini_file_search(
        self,
        query: str,
        user_context: Optional[Dict]
    ) -> Optional[Dict]:
        """
        Query Gemini File Search for the user's organization

        Args:
            query: User's query
            user_context: User context with organization_id

        Returns:
            Dictionary with answer and citations, or None if no store found
        """
        try:
            if not user_context or 'organization_id' not in user_context:
                logger.error("No organization_id in user context")
                return None

            # Get organization's Gemini store
            from app.models.organization import Organization
            from app.core.database import SessionLocal

            db = SessionLocal()
            try:
                organization = db.query(Organization).filter(
                    Organization.id == user_context['organization_id']
                ).first()

                if not organization or not organization.gemini_store_id:
                    logger.warning(
                        f"No Gemini store found for organization {user_context['organization_id']}"
                    )
                    return None

                store_id = organization.gemini_store_id
                logger.info(f"Querying Gemini store: {store_id}")

                # Query Gemini File Search
                gemini_service = get_gemini_service()
                result = await gemini_service.query(
                    store_id=store_id,
                    question=query,
                    max_passages=5
                )

                # Format citations for response
                citations = []
                for citation in result.get("citations", []):
                    content = citation.get("content") or ""
                    excerpt = content[:200] + "..." if content else ""
                    file_title = citation.get("file_title", "Unknown")
                    citations.append({
                        "team": "General",  # Default team for Gemini File Search
                        "document_id": file_title,  # Use file title as document ID
                        "excerpt": excerpt,
                        "relevance_score": 0.9  # Gemini doesn't provide scores
                    })

                return {
                    "answer": result["answer"],
                    "citations": citations,
                    "model_used": result.get("model_used", "gemini-2.5-flash"),
                    "grounding_metadata": result.get("grounding_metadata")
                }

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Error querying Gemini File Search: {e}", exc_info=True)
            return None

    async def health_check(self) -> Dict:
        """
        Check health of all services

        Returns:
            Health status dict
        """
        health = {
            "embeddings": False,
            "pinecone": False,
            "chromadb": False,
            "cache": False,
            "claude": False,
            "ollama": False
        }

        try:
            # Check embedding service (simple test)
            test_embedding = await self.embedding_service.generate_embedding("test")
            health["embeddings"] = len(test_embedding) > 0
        except Exception as e:
            logger.error(f"Embeddings health check failed: {e}")

        try:
            # Check Pinecone vector store
            health["pinecone"] = await self.vector_store.health_check()
        except Exception as e:
            logger.error(f"Pinecone health check failed: {e}")

        try:
            # Check ChromaDB vector store
            health["chromadb"] = await self.chromadb_store.health_check()
        except Exception as e:
            logger.error(f"ChromaDB health check failed: {e}")

        try:
            # Check cache
            health["cache"] = await self.cache_service.health_check()
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")

        try:
            # Check Claude LLM
            health["claude"] = await self.llm_service.health_check()
        except Exception as e:
            logger.error(f"Claude LLM health check failed: {e}")

        try:
            # Check Ollama LLM
            health["ollama"] = await self.ollama_llm.health_check()
        except Exception as e:
            logger.error(f"Ollama LLM health check failed: {e}")

        return health


# Singleton instance
rag_service = RAGService()
