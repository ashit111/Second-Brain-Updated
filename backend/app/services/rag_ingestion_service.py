"""
RAG Ingestion Service
Automatic ingestion pipeline: quality check → chunk → embed → upload → verify
Supports both Pinecone (legacy) and Gemini File Search
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import logging
import tempfile
import os
from pathlib import Path

from app.models.sop import SOP
from app.models.sop_chunk import SOPChunk
from app.models.organization import Organization
from app.services.gemini_file_search_service import get_gemini_service
from app.config import settings

# Lazy imports for Pinecone-only services (heavy models)
# These will only be imported when USE_GEMINI_FILE_SEARCH=false
def _get_chunking_service():
    """Lazy import for chunking service (only needed for Pinecone)"""
    from app.services.chunking_service import get_chunking_service
    return get_chunking_service()

def _get_embeddings_service():
    """Lazy import for embeddings service (only needed for Pinecone)"""
    from app.services.embeddings_service import get_embeddings_service
    return get_embeddings_service()

def _get_pinecone_service():
    """Lazy import for pinecone service (only needed for Pinecone)"""
    from app.services.pinecone_service import get_pinecone_service
    return get_pinecone_service()

def _get_chromadb_service():
    """Lazy import for chromadb service (only needed for offline mode)"""
    from app.services.chromadb_store import chromadb_vector_store
    return chromadb_vector_store

logger = logging.getLogger(__name__)


class RAGIngestionService:
    """
    Service for automatic RAG ingestion pipeline

    Pipeline Steps:
    1. Quality Check: Verify SOP passed quality validation (>= 90%)
    2. Chunking: Split SOP into semantic chunks (800 words, 150 overlap)
    3. Embedding: Generate 384-dim embeddings for each chunk
    4. Upload: Upsert vectors to Pinecone with metadata
    5. Verification: Confirm all vectors uploaded successfully
    6. Database: Save SOPChunk records and update SOP status

    Requirements from PRD:
    - Only high-quality SOPs (>= 90% quality score)
    - Automatic after quality validation passes
    - Must verify successful upload
    - Track ingestion status in database
    """

    QUALITY_THRESHOLD = 0.90  # 90% minimum quality score

    def __init__(self):
        logger.info("RAG ingestion service initialized")

    async def ingest_sop(
        self,
        sop_id: int,
        db: Session,
        force: bool = False,
    ) -> Dict[str, Any]:
        """
        Ingest SOP into RAG system (complete pipeline)

        Args:
            sop_id: SOP database ID
            db: Database session
            force: Skip quality check (use with caution)

        Returns:
            Dictionary with ingestion results and statistics

        Raises:
            ValueError: If SOP not found or quality check fails
            Exception: If any pipeline step fails

        Example:
            >>> result = await rag_ingestion_service.ingest_sop(
            ...     sop_id=123,
            ...     db=db_session
            ... )
            >>> result["status"]
            "success"
            >>> result["chunks_created"]
            5
            >>> result["vectors_uploaded"]
            5
        """
        logger.info(f"Starting RAG ingestion for SOP {sop_id}")

        try:
            # Step 1: Fetch and validate SOP
            sop = self._fetch_and_validate_sop(sop_id, db, force)

            # Step 2: Get organization deployment settings
            organization = db.query(Organization).filter(
                Organization.id == sop.organization_id
            ).first()

            if not organization:
                raise ValueError(f"Organization {sop.organization_id} not found")

            deployment_mode = organization.deployment_mode or "online"
            rag_provider = organization.rag_provider or "gemini"
            vector_store_type = organization.vector_store_type or "pinecone"

            logger.info(
                f"Ingesting SOP {sop_id} with settings: "
                f"deployment={deployment_mode}, rag={rag_provider}, "
                f"vector_store={vector_store_type}"
            )

            # Step 3: Route based on deployment mode and provider
            if deployment_mode == "online" and rag_provider == "gemini":
                # MODE 1: Online + Gemini File Search
                return await self._ingest_with_gemini(sop, db, organization)
            elif deployment_mode == "online" and rag_provider == "proprietary":
                # MODE 2: Online + Proprietary (Pinecone)
                return self._ingest_with_pinecone(sop, db, organization)
            elif deployment_mode == "offline" and rag_provider == "proprietary":
                # MODE 3: Offline + Proprietary (ChromaDB)
                return self._ingest_with_chromadb(sop, db, organization)
            else:
                raise ValueError(
                    f"Invalid deployment configuration: "
                    f"mode={deployment_mode}, rag={rag_provider}"
                )

        except Exception as e:
            logger.error(f"RAG ingestion failed for SOP {sop_id}: {str(e)}")
            raise

    async def _ingest_with_gemini(
        self,
        sop: SOP,
        db: Session,
        organization: Organization
    ) -> Dict[str, Any]:
        """
        Ingest SOP using Gemini File Search (async)

        Args:
            sop: SOP model instance
            db: Database session
            organization: Organization model instance

        Returns:
            Dictionary with ingestion results
        """
        logger.info(f"Using Gemini File Search for SOP {sop.id}")

        try:
            gemini_service = get_gemini_service()

            if not organization.gemini_store_id:
                # Create new store for organization
                logger.info(f"Creating Gemini File Search store for organization {organization.id}")
                store_id = await gemini_service.create_store(
                    organization_id=organization.id,
                    name=f"{organization.name}_store"
                )
                organization.gemini_store_id = store_id
                db.commit()
                logger.info(f"Created store: {store_id}")
            else:
                store_id = organization.gemini_store_id

            # Create temporary text file with SOP content
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as tmp_file:
                # Write SOP content (strip HTML if needed)
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(sop.content, 'html.parser')
                text_content = soup.get_text(separator='\n\n')

                # Add title and metadata
                tmp_file.write(f"Title: {sop.title}\n\n")
                if sop.description:
                    tmp_file.write(f"Description: {sop.description}\n\n")
                tmp_file.write(f"Content:\n\n{text_content}")

                tmp_file_path = tmp_file.name

            try:
                # Upload to Gemini File Search
                logger.info(f"Uploading SOP {sop.id} to Gemini File Search store {store_id}")
                file_id = await gemini_service.upload_file(
                    store_id=store_id,
                    file_path=tmp_file_path,
                    display_name=f"{sop.title}.txt",
                    metadata={
                        "sop_id": str(sop.id),
                        "organization_id": str(sop.organization_id),
                        "team_id": str(sop.team_id) if sop.team_id else None,
                        "input_method": sop.input_method or "unknown",
                    }
                )

                # Update SOP with Gemini file ID
                sop.gemini_store_id = store_id
                sop.gemini_file_ids = {"text_file": file_id}
                sop.is_published_to_rag = True
                sop.workflow_completed = True  # Mark workflow as complete
                sop.workflow_step = 4  # Set to final step (Ready to Query)

                # Change status to published after successful RAG ingestion
                sop.status = "published"
                logger.info(f"SOP {sop.id} status changed to 'published' after RAG ingestion")

                db.commit()

                result = {
                    "status": "success",
                    "sop_id": sop.id,
                    "sop_title": sop.title,
                    "method": "gemini_file_search",
                    "store_id": store_id,
                    "file_id": file_id,
                    "total_words": sop.word_count,
                    "quality_score": sop.quality_score,
                }

                logger.info(f"Successfully ingested SOP {sop.id} to Gemini File Search")
                return result

            finally:
                # Clean up temporary file
                if os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)

        except Exception as e:
            logger.error(f"Gemini File Search ingestion failed: {str(e)}")
            raise

    def _ingest_with_pinecone(
        self,
        sop: SOP,
        db: Session,
        organization: Organization
    ) -> Dict[str, Any]:
        """
        Ingest SOP using Pinecone (online proprietary mode)

        Args:
            sop: SOP model instance
            db: Database session
            organization: Organization model instance

        Returns:
            Dictionary with ingestion results
        """
        logger.info(f"Using Pinecone for SOP {sop.id}")

        # Step 2: Chunk the SOP content
        chunks_data = self._chunk_sop(sop)

        # Step 3: Generate embeddings
        embeddings = self._generate_embeddings(chunks_data)

        # Step 4: Prepare vectors for Pinecone
        vectors = self._prepare_vectors(sop, chunks_data, embeddings)

        # Step 5: Upload to Pinecone
        upload_result = self._upload_to_pinecone(sop, vectors)

        # Step 6: Verify upload
        verification = self._verify_upload(sop, vectors)

        # Step 7: Save to database
        chunk_records = self._save_to_database(sop, chunks_data, embeddings, db)

        # Step 8: Update SOP status
        self._update_sop_status(sop, db)

        result = {
            "status": "success",
            "sop_id": sop.id,
            "sop_title": sop.title,
            "method": "pinecone",
            "chunks_created": len(chunk_records),
            "vectors_uploaded": upload_result["upserted"],
            "vectors_verified": sum(verification.values()),
            "total_words": sop.word_count,
            "average_chunk_size": sum(c["word_count"] for c in chunks_data)
            // len(chunks_data),
            "quality_score": sop.quality_score,
            "namespace": f"org_{sop.organization_id}",
        }

        logger.info(
            f"RAG ingestion completed for SOP {sop.id}: "
            f"{result['chunks_created']} chunks, "
            f"{result['vectors_uploaded']} vectors"
        )

        return result

    def _ingest_with_chromadb(
        self,
        sop: SOP,
        db: Session,
        organization: Organization
    ) -> Dict[str, Any]:
        """
        Ingest SOP using ChromaDB (offline proprietary mode)

        Args:
            sop: SOP model instance
            db: Database session
            organization: Organization model instance

        Returns:
            Dictionary with ingestion results
        """
        logger.info(f"Using ChromaDB for SOP {sop.id} (offline mode)")

        # Step 2: Chunk the SOP content
        chunks_data = self._chunk_sop(sop)

        # Step 3: Generate embeddings
        embeddings = self._generate_embeddings(chunks_data)

        # Step 4: Prepare vectors for ChromaDB
        vectors = self._prepare_vectors_for_chromadb(sop, chunks_data, embeddings)

        # Step 5: Upload to ChromaDB
        upload_result = self._upload_to_chromadb(sop, vectors)

        # Step 6: Save to database
        chunk_records = self._save_to_database(sop, chunks_data, embeddings, db)

        # Step 7: Update SOP status
        self._update_sop_status(sop, db)

        result = {
            "status": "success",
            "sop_id": sop.id,
            "sop_title": sop.title,
            "method": "chromadb",
            "chunks_created": len(chunk_records),
            "vectors_uploaded": upload_result["upserted"],
            "total_words": sop.word_count,
            "average_chunk_size": sum(c["word_count"] for c in chunks_data)
            // len(chunks_data),
            "quality_score": sop.quality_score,
            "deployment_mode": "offline",
        }

        logger.info(
            f"RAG ingestion completed for SOP {sop.id} (offline mode): "
            f"{result['chunks_created']} chunks, "
            f"{result['vectors_uploaded']} vectors"
        )

        return result

    def _fetch_and_validate_sop(
        self,
        sop_id: int,
        db: Session,
        force: bool,
    ) -> SOP:
        """Fetch SOP and validate quality requirements"""
        sop = db.query(SOP).filter(SOP.id == sop_id).first()

        if not sop:
            raise ValueError(f"SOP {sop_id} not found")

        if not sop.content or not sop.content.strip():
            raise ValueError(f"SOP {sop_id} has no content")

        # Check if already published
        if sop.is_published_to_rag:
            logger.warning(f"SOP {sop_id} is already published to RAG (re-ingesting)")

        # Quality check (unless forced)
        if not force:
            if not sop.passed_quality_check:
                raise ValueError(
                    f"SOP {sop_id} has not passed quality validation. "
                    f"Run quality validation first."
                )

            if sop.quality_score is None or sop.quality_score < self.QUALITY_THRESHOLD:
                raise ValueError(
                    f"SOP {sop_id} quality score {sop.quality_score or 0:.2%} "
                    f"is below threshold {self.QUALITY_THRESHOLD:.0%}"
                )

        logger.info(
            f"SOP {sop_id} validated: quality={sop.quality_score or 0:.2%}, "
            f"words={sop.word_count}"
        )

        return sop

    def _chunk_sop(self, sop: SOP) -> List[Dict[str, Any]]:
        """Chunk SOP content using semantic chunking"""
        logger.info(f"Chunking SOP {sop.id} ({sop.word_count} words)")
        logger.info(f"SOP content length: {len(sop.content)} chars")

        # Get chunking service
        logger.info(f"Getting chunking service via _get_chunking_service()")
        chunking_service = _get_chunking_service()
        logger.info(f"Chunking service obtained: {type(chunking_service).__name__ if chunking_service else 'None'}")

        if chunking_service is None:
            logger.error("❌ CHUNKING SERVICE IS NONE!")
            raise ValueError("Chunking service is None - initialization failed")

        # Call chunking service
        logger.info(f"Calling chunking_service.chunk_sop()")
        chunks = chunking_service.chunk_sop(
            content=sop.content,
            sop_id=sop.id,
            sop_title=sop.title,
            metadata=sop.metadata,
        )
        logger.info(f"chunking_service.chunk_sop() returned {len(chunks) if chunks else 0} chunks")

        logger.info(f"Created {len(chunks)} chunks for SOP {sop.id}")
        return chunks

    def _generate_embeddings(self, chunks_data: List[Dict[str, Any]]) -> List[List[float]]:
        """Generate embeddings for all chunks"""
        logger.info(f"Generating embeddings for {len(chunks_data)} chunks")

        # Extract chunk texts
        chunk_texts = [chunk["chunk_text"] for chunk in chunks_data]

        # Generate embeddings in batch
        embeddings_service = _get_embeddings_service()
        embeddings = embeddings_service.generate_embeddings_batch(
            texts=chunk_texts,
            batch_size=32,
            show_progress=False,
        )

        logger.info(f"Generated {len(embeddings)} embeddings (384-dim)")
        return embeddings

    def _prepare_vectors(
        self,
        sop: SOP,
        chunks_data: List[Dict[str, Any]],
        embeddings: List[List[float]],
    ) -> List[Dict[str, Any]]:
        """Prepare vectors in Pinecone format"""
        pinecone_service = _get_pinecone_service()
        vectors = []

        for i, (chunk, embedding) in enumerate(zip(chunks_data, embeddings)):
            # Generate vector ID
            vector_id = pinecone_service.format_vector_id(sop.id, i)

            # Prepare metadata (keep it under Pinecone's 40KB limit per vector)
            metadata = {
                # SOP reference
                "sop_id": sop.id,
                "sop_title": sop.title,
                # Chunk info
                "chunk_index": chunk["chunk_index"],
                "total_chunks": chunk["total_chunks"],
                "word_count": chunk["word_count"],
                "chunk_text": chunk["chunk_text"][
                    :1000
                ],  # Truncate to stay under limit
                # Section context
                "section_title": chunk.get("section_title", ""),
                "section_level": chunk.get("section_level", 0),
                # SOP metadata
                "category": chunk["metadata"].get("category", "General"),
                "team": chunk["metadata"].get("team", "General"),
                "keywords": ",".join(chunk["metadata"].get("keywords", [])),
                "access_level": chunk["metadata"].get("access_level", "team"),
                "input_method": sop.input_method or "unknown",
                # Content type flags
                "has_code": chunk["metadata"].get("has_code", False),
                "has_list": chunk["metadata"].get("has_list", False),
                "has_table": chunk["metadata"].get("has_table", False),
            }

            vector = {
                "id": vector_id,
                "values": embedding,
                "metadata": metadata,
            }

            vectors.append(vector)

        logger.info(f"Prepared {len(vectors)} vectors for Pinecone")
        return vectors

    def _upload_to_pinecone(
        self,
        sop: SOP,
        vectors: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Upload vectors to Pinecone"""
        logger.info(f"Uploading {len(vectors)} vectors to Pinecone")

        pinecone_service = _get_pinecone_service()
        namespace = f"org_{sop.organization_id}"

        upload_result = pinecone_service.upsert_vectors(
            vectors=vectors,
            namespace=namespace,
            batch_size=100,
        )

        if upload_result["failed"] > 0:
            logger.warning(
                f"Upload completed with {upload_result['failed']} failures"
            )

        return upload_result

    def _prepare_vectors_for_chromadb(
        self,
        sop: SOP,
        chunks_data: List[Dict[str, Any]],
        embeddings: List[List[float]],
    ) -> List[Dict[str, Any]]:
        """Prepare vectors in ChromaDB format"""
        vectors = []

        for i, (chunk, embedding) in enumerate(zip(chunks_data, embeddings)):
            # Generate vector ID (format: sop_{sop_id}_chunk_{index})
            vector_id = f"sop_{sop.id}_chunk_{i}"

            # Prepare metadata for ChromaDB
            metadata = {
                # SOP reference
                "sop_id": sop.id,
                "sop_title": sop.title,
                # Chunk info
                "chunk_index": chunk["chunk_index"],
                "total_chunks": chunk["total_chunks"],
                "word_count": chunk["word_count"],
                "text": chunk["chunk_text"],  # Full text for ChromaDB
                # Section context
                "section_title": chunk.get("section_title", ""),
                "section_level": chunk.get("section_level", 0),
                # SOP metadata
                "category": chunk["metadata"].get("category", "General"),
                "team": chunk["metadata"].get("team", "General"),
                "keywords": ",".join(chunk["metadata"].get("keywords", [])),
                "access_level": chunk["metadata"].get("access_level", "team"),
                "input_method": sop.input_method or "unknown",
                "organization_id": sop.organization_id,
                # Content type flags
                "has_code": chunk["metadata"].get("has_code", False),
                "has_list": chunk["metadata"].get("has_list", False),
                "has_table": chunk["metadata"].get("has_table", False),
            }

            vector = {
                "id": vector_id,
                "values": embedding,
                "metadata": metadata,
            }

            vectors.append(vector)

        logger.info(f"Prepared {len(vectors)} vectors for ChromaDB")
        return vectors

    def _upload_to_chromadb(
        self,
        sop: SOP,
        vectors: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Upload vectors to ChromaDB"""
        logger.info(f"Uploading {len(vectors)} vectors to ChromaDB (offline mode)")

        chromadb_service = _get_chromadb_service()

        # Ensure ChromaDB is connected
        if not chromadb_service.collection:
            chromadb_service.connect()

        # Extract data for ChromaDB upsert
        vector_ids = [v["id"] for v in vectors]
        embeddings_list = [v["values"] for v in vectors]
        metadata_list = [v["metadata"] for v in vectors]

        # Run async upsert in a separate thread to avoid event loop conflicts
        # This works with uvloop (used by uvicorn) and fixes async issues
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        def run_async_upsert():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(
                    chromadb_service.upsert(
                        vectors=embeddings_list,
                        metadata_list=metadata_list,
                        ids=vector_ids
                    )
                )
            finally:
                loop.close()

        with ThreadPoolExecutor() as executor:
            future = executor.submit(run_async_upsert)
            upserted_ids = future.result()

        upload_result = {
            "upserted": len(upserted_ids),
            "failed": len(vectors) - len(upserted_ids),
        }

        if upload_result["failed"] > 0:
            logger.warning(
                f"Upload completed with {upload_result['failed']} failures"
            )

        logger.info(f"Successfully uploaded {upload_result['upserted']} vectors to ChromaDB")
        return upload_result

    def _verify_upload(
        self,
        sop: SOP,
        vectors: List[Dict[str, Any]],
    ) -> Dict[str, bool]:
        """Verify vectors were uploaded successfully"""
        logger.info(f"Verifying {len(vectors)} vectors in Pinecone")

        pinecone_service = _get_pinecone_service()
        namespace = f"org_{sop.organization_id}"
        vector_ids = [v["id"] for v in vectors]

        verification = pinecone_service.verify_vectors_exist(
            vector_ids=vector_ids,
            namespace=namespace,
        )

        verified_count = sum(verification.values())
        if verified_count != len(vectors):
            logger.error(
                f"Verification failed: {verified_count}/{len(vectors)} vectors found"
            )
            raise Exception(
                f"Only {verified_count}/{len(vectors)} vectors verified in Pinecone"
            )

        logger.info(f"All {verified_count} vectors verified successfully")
        return verification

    def _save_to_database(
        self,
        sop: SOP,
        chunks_data: List[Dict[str, Any]],
        embeddings: List[List[float]],
        db: Session,
    ) -> List[SOPChunk]:
        """Save SOPChunk records to database"""
        logger.info(f"Saving {len(chunks_data)} chunk records to database")

        # Delete existing chunks (for re-ingestion)
        db.query(SOPChunk).filter(SOPChunk.sop_id == sop.id).delete()

        chunk_records = []
        for chunk_data, embedding in zip(chunks_data, embeddings):
            chunk_record = SOPChunk(
                sop_id=sop.id,
                chunk_index=chunk_data["chunk_index"],
                content=chunk_data["chunk_text"],  # Map chunk_text to content field
                embedding=embedding,  # Store as JSON array
                word_count=chunk_data["word_count"],
                chunk_metadata={
                    "section_title": chunk_data.get("section_title"),
                    "section_level": chunk_data.get("section_level"),
                    "chunk_type": chunk_data["metadata"].get("chunk_type"),
                    "has_code": chunk_data["metadata"].get("has_code", False),
                    "has_list": chunk_data["metadata"].get("has_list", False),
                    "has_table": chunk_data["metadata"].get("has_table", False),
                },
            )
            chunk_records.append(chunk_record)

        db.add_all(chunk_records)
        db.commit()

        logger.info(f"Saved {len(chunk_records)} chunk records")
        return chunk_records

    def _update_sop_status(self, sop: SOP, db: Session):
        """Update SOP publish status and mark workflow as completed"""
        sop.is_published_to_rag = True
        sop.workflow_completed = True  # Mark workflow as complete
        sop.workflow_step = 4  # Set to final step (Ready to Query)

        # Change status to published after successful RAG ingestion
        sop.status = "published"
        logger.info(f"SOP {sop.id} status changed to 'published' after RAG ingestion")

        db.commit()
        db.refresh(sop)

        logger.info(f"SOP {sop.id} marked as published to RAG")

    async def update_sop_in_rag(
        self,
        sop_id: int,
        db: Session,
        force: bool = False,
    ) -> Dict[str, Any]:
        """
        Incrementally update SOP in RAG system (SAFE - preserves unchanged chunks)

        This method implements the proper update workflow:
        1. Fetch old chunks from database
        2. Generate new chunks from updated SOP content
        3. Compare old vs new chunks (by content hash)
        4. Delete ONLY changed chunk vectors from vector store
        5. Generate embeddings ONLY for changed chunks
        6. Upsert ONLY changed chunks
        7. Keep all unchanged chunks intact in vector store

        This prevents data loss and is much more efficient than delete-all-recreate.

        Args:
            sop_id: SOP database ID
            db: Database session
            force: Skip quality check (use with caution)

        Returns:
            Dictionary with update statistics

        Example:
            >>> result = await rag_ingestion_service.update_sop_in_rag(
            ...     sop_id=123,
            ...     db=db_session
            ... )
            >>> result["chunks_unchanged"]
            3
            >>> result["chunks_updated"]
            2
        """
        logger.info(f"=== INCREMENTAL UPDATE CALLED FOR SOP {sop_id} ===")
        logger.info(f"Force: {force}")

        try:
            # Step 1: Fetch and validate SOP
            logger.info(f"Step 1: Fetching SOP {sop_id}")
            sop = self._fetch_and_validate_sop(sop_id, db, force)
            logger.info(f"SOP {sop_id} fetched: content_length={len(sop.content)}, word_count={sop.word_count}")

            # Step 2: Get organization deployment settings
            logger.info(f"Step 2: Fetching organization {sop.organization_id}")
            organization = db.query(Organization).filter(
                Organization.id == sop.organization_id
            ).first()

            if not organization:
                raise ValueError(f"Organization {sop.organization_id} not found")

            deployment_mode = organization.deployment_mode or "online"
            rag_provider = organization.rag_provider or "gemini"

            logger.info(
                f"Updating SOP {sop_id} with settings: "
                f"deployment={deployment_mode}, rag={rag_provider}"
            )

            # Step 3: Check if SOP is already published
            if not sop.is_published_to_rag:
                logger.warning(f"SOP {sop_id} is not published yet, using full ingestion")
                return await self.ingest_sop(sop_id, db, force)

            # Step 4: Get old chunks from database
            logger.info(f"Step 4: Fetching old chunks from database")
            old_chunks = db.query(SOPChunk).filter(SOPChunk.sop_id == sop_id).all()
            logger.info(f"Found {len(old_chunks)} old chunks")
            if not old_chunks:
                logger.warning(f"No old chunks found for SOP {sop_id}, using full ingestion")
                return await self.ingest_sop(sop_id, db, force)

            # Step 5: Generate new chunks from updated content
            logger.info(f"Step 5: Generating NEW chunks from updated content")
            logger.info(f"Calling _chunk_sop for SOP {sop_id}")
            try:
                new_chunks_data = self._chunk_sop(sop)
                logger.info(f"_chunk_sop RETURNED {len(new_chunks_data) if new_chunks_data else 0} chunks")

                if not new_chunks_data:
                    raise ValueError(f"Chunking returned empty result for SOP {sop_id}")

            except Exception as chunk_error:
                logger.error(f"❌ CHUNKING FAILED FOR SOP {sop_id}")
                logger.error(f"Error type: {type(chunk_error).__name__}")
                logger.error(f"Error message: {str(chunk_error)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
                raise ValueError(f"Chunking failed for SOP {sop_id}: {str(chunk_error)}") from chunk_error

            # Step 6: Compare old vs new chunks (content-based comparison)
            import hashlib

            # Create hash map of old chunks
            old_chunk_hashes = {}
            for old_chunk in old_chunks:
                content_hash = hashlib.md5(old_chunk.content.encode()).hexdigest()
                old_chunk_hashes[old_chunk.chunk_index] = {
                    "hash": content_hash,
                    "content": old_chunk.content,
                    "embedding": old_chunk.embedding
                }

            # Identify changed, new, and unchanged chunks
            changed_indices = []
            new_indices = []
            unchanged_indices = []

            logger.info(f"=== CHUNK COMPARISON DEBUG FOR SOP {sop_id} ===")
            logger.info(f"Old chunks: {len(old_chunk_hashes)}, New chunks: {len(new_chunks_data)}")

            for new_chunk in new_chunks_data:
                chunk_idx = new_chunk["chunk_index"]
                new_hash = hashlib.md5(new_chunk["chunk_text"].encode()).hexdigest()
                new_preview = new_chunk["chunk_text"][:100].replace('\n', ' ')

                if chunk_idx in old_chunk_hashes:
                    old_hash = old_chunk_hashes[chunk_idx]["hash"]
                    old_preview = old_chunk_hashes[chunk_idx]["content"][:100].replace('\n', ' ')

                    if old_hash != new_hash:
                        changed_indices.append(chunk_idx)
                        logger.info(f"Chunk {chunk_idx}: CHANGED")
                        logger.info(f"  Old MD5: {old_hash[:12]}...")
                        logger.info(f"  New MD5: {new_hash[:12]}...")
                        logger.info(f"  Old: {old_preview}...")
                        logger.info(f"  New: {new_preview}...")
                    else:
                        unchanged_indices.append(chunk_idx)
                        logger.debug(f"Chunk {chunk_idx}: unchanged (MD5: {new_hash[:12]}...)")
                else:
                    new_indices.append(chunk_idx)
                    logger.info(f"Chunk {chunk_idx}: NEW")
                    logger.info(f"  MD5: {new_hash[:12]}...")
                    logger.info(f"  Preview: {new_preview}...")

            # Identify deleted chunks (in old but not in new)
            deleted_indices = [
                idx for idx in old_chunk_hashes.keys()
                if idx >= len(new_chunks_data)
            ]

            logger.info(
                f"Chunk comparison: {len(unchanged_indices)} unchanged, "
                f"{len(changed_indices)} changed, {len(new_indices)} new, "
                f"{len(deleted_indices)} deleted"
            )

            # Step 7: Route based on deployment mode
            if deployment_mode == "online" and rag_provider == "gemini":
                # Gemini doesn't support incremental updates
                logger.warning("Gemini File Search doesn't support incremental updates, using full re-ingestion")
                await self.remove_sop_from_rag(sop_id, db)
                return await self.ingest_sop(sop_id, db, force)

            elif deployment_mode == "online" and rag_provider == "proprietary":
                # Pinecone supports incremental updates
                return self._incremental_update_pinecone(
                    sop, new_chunks_data, changed_indices, new_indices,
                    deleted_indices, unchanged_indices, db, organization
                )

            elif deployment_mode == "offline" and rag_provider == "proprietary":
                # ChromaDB supports incremental updates
                return await self._incremental_update_chromadb(
                    sop, new_chunks_data, changed_indices, new_indices,
                    deleted_indices, unchanged_indices, db, organization
                )

            else:
                raise ValueError(
                    f"Invalid deployment configuration: "
                    f"mode={deployment_mode}, rag={rag_provider}"
                )

        except Exception as e:
            logger.error(f"Incremental RAG update failed for SOP {sop_id}: {str(e)}")
            raise

    def _incremental_update_pinecone(
        self,
        sop: SOP,
        new_chunks_data: List[Dict[str, Any]],
        changed_indices: List[int],
        new_indices: List[int],
        deleted_indices: List[int],
        unchanged_indices: List[int],
        db: Session,
        organization: Organization,
    ) -> Dict[str, Any]:
        """Perform incremental update for Pinecone"""
        pinecone_service = _get_pinecone_service()
        namespace = f"org_{sop.organization_id}"

        # Only process chunks that need updating (changed + new)
        chunks_to_update = [
            chunk for chunk in new_chunks_data
            if chunk["chunk_index"] in (changed_indices + new_indices)
        ]

        if not chunks_to_update and not deleted_indices:
            logger.info("No changes detected, skipping update")
            return {
                "status": "success",
                "sop_id": sop.id,
                "chunks_unchanged": len(unchanged_indices),
                "chunks_updated": 0,
                "chunks_added": 0,
                "chunks_deleted": 0,
                "message": "No changes detected"
            }

        # Generate embeddings ONLY for changed/new chunks
        embeddings = self._generate_embeddings(chunks_to_update) if chunks_to_update else []

        # Prepare vectors for changed/new chunks
        vectors = self._prepare_vectors(sop, chunks_to_update, embeddings) if chunks_to_update else []

        # Delete changed chunk vectors from Pinecone
        if changed_indices or deleted_indices:
            vector_ids_to_delete = [
                pinecone_service.format_vector_id(sop.id, idx)
                for idx in (changed_indices + deleted_indices)
            ]
            logger.info(f"Deleting {len(vector_ids_to_delete)} outdated vectors from Pinecone")
            pinecone_service.delete_vectors(
                vector_ids=vector_ids_to_delete,
                namespace=namespace
            )

        # Upload changed/new vectors to Pinecone
        upload_result = {"upserted": 0}
        if vectors:
            logger.info(f"Uploading {len(vectors)} updated/new vectors to Pinecone")
            upload_result = pinecone_service.upsert_vectors(
                vectors=vectors,
                namespace=namespace,
                batch_size=100
            )

        # Update database chunks
        # First, fetch old chunks before deleting (to preserve embeddings)
        old_chunks_db = db.query(SOPChunk).filter(SOPChunk.sop_id == sop.id).all()
        old_embeddings_map = {
            chunk.chunk_index: chunk.embedding
            for chunk in old_chunks_db
        }

        # Now delete old chunks
        db.query(SOPChunk).filter(SOPChunk.sop_id == sop.id).delete()

        # Insert ALL new chunks (both unchanged and changed)
        # For unchanged chunks, reuse old embeddings
        chunk_records = []
        embeddings_dict = {
            chunks_to_update[i]["chunk_index"]: embeddings[i]
            for i in range(len(chunks_to_update))
        } if chunks_to_update else {}

        for chunk_data in new_chunks_data:
            idx = chunk_data["chunk_index"]

            # Use new embedding if available, otherwise reuse old embedding
            if idx in embeddings_dict:
                embedding = embeddings_dict[idx]
            elif idx in old_embeddings_map:
                # Reuse old embedding for unchanged chunks (efficient!)
                embedding = old_embeddings_map[idx]
                logger.debug(f"Reusing old embedding for unchanged chunk {idx}")
            else:
                # This shouldn't happen, but fallback to regenerate
                logger.warning(f"Regenerating embedding for chunk {idx} (no old embedding found)")
                embedding_service = _get_embeddings_service()
                embedding = embedding_service.generate_embedding(chunk_data["chunk_text"])

            chunk_record = SOPChunk(
                sop_id=sop.id,
                chunk_index=chunk_data["chunk_index"],
                content=chunk_data["chunk_text"],
                embedding=embedding,
                word_count=chunk_data["word_count"],
                chunk_metadata={
                    "section_title": chunk_data.get("section_title"),
                    "section_level": chunk_data.get("section_level"),
                    "chunk_type": chunk_data["metadata"].get("chunk_type"),
                    "has_code": chunk_data["metadata"].get("has_code", False),
                    "has_list": chunk_data["metadata"].get("has_list", False),
                    "has_table": chunk_data["metadata"].get("has_table", False),
                },
            )
            chunk_records.append(chunk_record)

        db.add_all(chunk_records)
        db.commit()

        result = {
            "status": "success",
            "sop_id": sop.id,
            "sop_title": sop.title,
            "method": "pinecone_incremental",
            "chunks_unchanged": len(unchanged_indices),
            "chunks_updated": len(changed_indices),
            "chunks_added": len(new_indices),
            "chunks_deleted": len(deleted_indices),
            "vectors_uploaded": upload_result["upserted"],
            "namespace": namespace,
        }

        logger.info(
            f"Incremental update completed for SOP {sop.id}: "
            f"{result['chunks_unchanged']} unchanged, "
            f"{result['chunks_updated']} updated, "
            f"{result['chunks_added']} added, "
            f"{result['chunks_deleted']} deleted"
        )

        return result

    async def _incremental_update_chromadb(
        self,
        sop: SOP,
        new_chunks_data: List[Dict[str, Any]],
        changed_indices: List[int],
        new_indices: List[int],
        deleted_indices: List[int],
        unchanged_indices: List[int],
        db: Session,
        organization: Organization,
    ) -> Dict[str, Any]:
        """
        Perform incremental update for ChromaDB (similar to Pinecone)

        Steps:
        1. Only process changed/new chunks
        2. Generate embeddings ONLY for changed/new chunks
        3. Delete changed/deleted vectors from ChromaDB
        4. Upsert changed/new vectors to ChromaDB
        5. Update database (reuse old embeddings for unchanged chunks)
        """
        from app.services.chromadb_store import chromadb_vector_store

        # Ensure ChromaDB is connected
        if not chromadb_vector_store.collection:
            chromadb_vector_store.connect()

        # Only process chunks that need updating (changed + new)
        chunks_to_update = [
            chunk for chunk in new_chunks_data
            if chunk["chunk_index"] in (changed_indices + new_indices)
        ]

        if not chunks_to_update and not deleted_indices:
            logger.info("No changes detected, skipping update")
            return {
                "status": "success",
                "sop_id": sop.id,
                "chunks_unchanged": len(unchanged_indices),
                "chunks_updated": 0,
                "chunks_added": 0,
                "chunks_deleted": 0,
                "message": "No changes detected"
            }

        # Generate embeddings ONLY for changed/new chunks
        embeddings = self._generate_embeddings(chunks_to_update) if chunks_to_update else []

        # Prepare vector IDs for ChromaDB (format: sop_{sop_id}_chunk_{index})
        def format_chromadb_id(sop_id: int, chunk_index: int) -> str:
            return f"sop_{sop_id}_chunk_{chunk_index}"

        # Delete changed/deleted chunk vectors from ChromaDB
        if changed_indices or deleted_indices:
            vector_ids_to_delete = [
                format_chromadb_id(sop.id, idx)
                for idx in (changed_indices + deleted_indices)
            ]
            logger.info(f"Deleting {len(vector_ids_to_delete)} outdated vectors from ChromaDB")

            # ChromaDB delete by IDs
            await chromadb_vector_store.delete(ids=vector_ids_to_delete)

        # Upload changed/new vectors to ChromaDB
        upload_count = 0
        if chunks_to_update and embeddings:
            logger.info(f"Uploading {len(chunks_to_update)} updated/new vectors to ChromaDB")

            # Prepare ChromaDB vectors
            chromadb_ids = [
                format_chromadb_id(sop.id, chunk["chunk_index"])
                for chunk in chunks_to_update
            ]

            chromadb_metadata = []
            for chunk in chunks_to_update:
                metadata = {
                    "sop_id": sop.id,
                    "sop_title": sop.title,
                    "organization_id": sop.organization_id,
                    "chunk_index": chunk["chunk_index"],
                    "chunk_text": chunk["chunk_text"],
                    "word_count": chunk["word_count"],
                    "section_title": chunk.get("section_title", ""),
                    "section_level": chunk.get("section_level", 0),
                    "chunk_type": chunk["metadata"].get("chunk_type", "text"),
                    "has_code": chunk["metadata"].get("has_code", False),
                    "has_list": chunk["metadata"].get("has_list", False),
                    "has_table": chunk["metadata"].get("has_table", False),
                }

                # Note: Team comes from SOP model (sop.team_id), not organization
                # Organization model doesn't have a team attribute

                chromadb_metadata.append(metadata)

            # Upsert to ChromaDB
            await chromadb_vector_store.upsert(
                vectors=embeddings,
                metadata_list=chromadb_metadata,
                ids=chromadb_ids
            )
            upload_count = len(chunks_to_update)

        # Update database chunks
        # First, fetch old chunks before deleting (to preserve embeddings)
        old_chunks_db = db.query(SOPChunk).filter(SOPChunk.sop_id == sop.id).all()
        old_embeddings_map = {
            chunk.chunk_index: chunk.embedding
            for chunk in old_chunks_db
        }

        # Now delete old chunks
        db.query(SOPChunk).filter(SOPChunk.sop_id == sop.id).delete()

        # Insert ALL new chunks (both unchanged and changed)
        # For unchanged chunks, reuse old embeddings
        chunk_records = []
        embeddings_dict = {
            chunks_to_update[i]["chunk_index"]: embeddings[i]
            for i in range(len(chunks_to_update))
        } if chunks_to_update else {}

        for chunk_data in new_chunks_data:
            idx = chunk_data["chunk_index"]

            # Use new embedding if available, otherwise reuse old embedding
            if idx in embeddings_dict:
                embedding = embeddings_dict[idx]
            elif idx in old_embeddings_map:
                # Reuse old embedding for unchanged chunks (efficient!)
                embedding = old_embeddings_map[idx]
                logger.debug(f"Reusing old embedding for unchanged chunk {idx}")
            else:
                # This shouldn't happen, but fallback to regenerate
                logger.warning(f"Regenerating embedding for chunk {idx} (no old embedding found)")
                embedding_service = _get_embeddings_service()
                embedding = embedding_service.generate_embedding(chunk_data["chunk_text"])

            chunk_record = SOPChunk(
                sop_id=sop.id,
                chunk_index=chunk_data["chunk_index"],
                content=chunk_data["chunk_text"],
                embedding=embedding,
                word_count=chunk_data["word_count"],
                chunk_metadata={
                    "section_title": chunk_data.get("section_title"),
                    "section_level": chunk_data.get("section_level"),
                    "chunk_type": chunk_data["metadata"].get("chunk_type"),
                    "has_code": chunk_data["metadata"].get("has_code", False),
                    "has_list": chunk_data["metadata"].get("has_list", False),
                    "has_table": chunk_data["metadata"].get("has_table", False),
                },
            )
            chunk_records.append(chunk_record)

        db.add_all(chunk_records)
        db.commit()

        result = {
            "status": "success",
            "sop_id": sop.id,
            "sop_title": sop.title,
            "method": "chromadb_incremental",
            "chunks_unchanged": len(unchanged_indices),
            "chunks_updated": len(changed_indices),
            "chunks_added": len(new_indices),
            "chunks_deleted": len(deleted_indices),
            "vectors_uploaded": upload_count,
        }

        logger.info(
            f"Incremental update completed for SOP {sop.id} (ChromaDB): "
            f"{result['chunks_unchanged']} unchanged, "
            f"{result['chunks_updated']} updated, "
            f"{result['chunks_added']} added, "
            f"{result['chunks_deleted']} deleted"
        )

        return result

    async def remove_sop_from_rag(
        self,
        sop_id: int,
        db: Session,
    ) -> Dict[str, Any]:
        """
        Remove SOP from RAG system (supports Gemini, Pinecone, and ChromaDB)

        Steps:
        1. Get organization deployment settings
        2. Delete from appropriate vector store (Gemini/Pinecone/ChromaDB)
        3. Delete SOPChunk records from database
        4. Update SOP status

        Args:
            sop_id: SOP database ID
            db: Database session

        Returns:
            Dictionary with removal statistics
        """
        logger.info(f"Removing SOP {sop_id} from RAG")

        try:
            # Fetch SOP
            sop = db.query(SOP).filter(SOP.id == sop_id).first()
            if not sop:
                raise ValueError(f"SOP {sop_id} not found")

            # Get organization deployment settings
            organization = db.query(Organization).filter(
                Organization.id == sop.organization_id
            ).first()

            if not organization:
                raise ValueError(f"Organization {sop.organization_id} not found")

            deployment_mode = organization.deployment_mode or "online"
            rag_provider = organization.rag_provider or "gemini"
            vector_store_type = organization.vector_store_type or "pinecone"

            logger.info(
                f"Removing SOP {sop_id} with settings: "
                f"deployment={deployment_mode}, rag={rag_provider}, "
                f"vector_store={vector_store_type}"
            )

            removal_method = "unknown"

            # Route based on deployment mode
            if deployment_mode == "online" and rag_provider == "gemini":
                # MODE 1: Remove from Gemini File Search
                logger.info(f"Removing SOP {sop_id} from Gemini File Search")
                gemini_service = get_gemini_service()

                if sop.gemini_file_ids:
                    # Delete each file that was uploaded
                    for file_key, file_id in sop.gemini_file_ids.items():
                        try:
                            await gemini_service.delete_file(file_id)
                            logger.info(f"Deleted Gemini file: {file_id}")
                        except Exception as e:
                            logger.warning(f"Failed to delete Gemini file {file_id}: {e}")

                    # Clear Gemini metadata
                    sop.gemini_file_ids = None
                    sop.gemini_store_id = None

                removal_method = "gemini_file_search"

            elif deployment_mode == "online" and rag_provider == "proprietary":
                # MODE 2: Remove from Pinecone
                logger.info(f"Removing SOP {sop_id} from Pinecone")
                pinecone_service = _get_pinecone_service()
                namespace = f"org_{sop.organization_id}"

                pinecone_service.delete_vectors(
                    filter_metadata={"sop_id": sop_id},
                    namespace=namespace,
                )
                removal_method = "pinecone"

            elif deployment_mode == "offline" and rag_provider == "proprietary":
                # MODE 3: Remove from ChromaDB
                logger.info(f"Removing SOP {sop_id} from ChromaDB (offline mode)")
                chromadb_service = _get_chromadb_service()

                # Ensure ChromaDB is connected
                if not chromadb_service.collection:
                    chromadb_service.connect()

                # Delete by filter in a separate thread to avoid event loop conflicts
                import asyncio
                from concurrent.futures import ThreadPoolExecutor

                def run_async_delete():
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        return loop.run_until_complete(
                            chromadb_service.delete_by_filter({"sop_id": sop_id})
                        )
                    finally:
                        loop.close()

                with ThreadPoolExecutor() as executor:
                    future = executor.submit(run_async_delete)
                    future.result()
                removal_method = "chromadb"

            # Delete chunk records from database
            deleted_chunks = db.query(SOPChunk).filter(SOPChunk.sop_id == sop_id).delete()

            # Update SOP status
            sop.is_published_to_rag = False
            db.commit()

            result = {
                "status": "removed",
                "sop_id": sop_id,
                "chunks_deleted": deleted_chunks,
                "method": removal_method,
                "deployment_mode": deployment_mode,
            }

            logger.info(f"SOP {sop_id} removed from RAG successfully")
            return result

        except Exception as e:
            logger.error(f"Failed to remove SOP {sop_id} from RAG: {str(e)}")
            raise


# Singleton instance
rag_ingestion_service = RAGIngestionService()
