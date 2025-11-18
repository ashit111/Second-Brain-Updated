#!/usr/bin/env python3
"""
Spinach Knowledge Base Indexing Script
Indexes all knowledge base chunks into Pinecone vector database
"""

import json
import os
from pathlib import Path
from typing import List, Dict
import time

try:
    from pinecone import Pinecone, ServerlessSpec
    from sentence_transformers import SentenceTransformer
    from tqdm import tqdm
except ImportError:
    print("Installing required packages...")
    os.system("pip install pinecone-client sentence-transformers tqdm python-dotenv")
    from pinecone import Pinecone, ServerlessSpec
    from sentence_transformers import SentenceTransformer
    from tqdm import tqdm

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "spinach-kb")
PINECONE_ENVIRONMENT = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")
# Using sentence-transformers (local, no API key needed!)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384
BATCH_SIZE = 100


class KnowledgeBaseIndexer:
    """Indexes knowledge base chunks into Pinecone"""

    def __init__(self):
        """Initialize Pinecone and sentence-transformers model"""
        if not PINECONE_API_KEY:
            raise ValueError("PINECONE_API_KEY not found in environment variables")

        # Initialize Pinecone client
        self.pc = Pinecone(api_key=PINECONE_API_KEY)

        # Initialize sentence-transformers model (downloads on first use, then cached locally)
        print(f"📥 Loading embedding model: {EMBEDDING_MODEL}")
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        print(f"✅ Embedding model loaded successfully")

        # Initialize or get index
        self.index = self._initialize_index()

    def _initialize_index(self):
        """Create or connect to Pinecone index"""
        print(f"\n🔧 Initializing Pinecone index: {PINECONE_INDEX_NAME}")

        # Check if index exists
        existing_indexes = self.pc.list_indexes()
        index_names = [idx.name for idx in existing_indexes]

        if PINECONE_INDEX_NAME not in index_names:
            print(f"📝 Creating new index: {PINECONE_INDEX_NAME}")
            self.pc.create_index(
                name=PINECONE_INDEX_NAME,
                dimension=EMBEDDING_DIMENSION,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )
            print(f"✅ Index created successfully")
            # Wait for index to be ready
            time.sleep(10)
        else:
            print(f"✅ Using existing index: {PINECONE_INDEX_NAME}")

        return self.pc.Index(PINECONE_INDEX_NAME)

    def load_chunks(self, chunks_dir: Path) -> List[Dict]:
        """Load all chunks from JSON files"""
        print(f"\n📂 Loading chunks from: {chunks_dir}")

        all_chunks = []
        chunk_files = list(chunks_dir.glob("*_chunks.json"))

        print(f"Found {len(chunk_files)} chunk files")

        for chunk_file in chunk_files:
            with open(chunk_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
                all_chunks.extend(chunks)

        print(f"✅ Loaded {len(all_chunks)} total chunks")
        return all_chunks

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using sentence-transformers (local)"""
        try:
            # Generate embeddings locally (no API call!)
            embeddings = self.embedding_model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False  # We have tqdm for overall progress
            )
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            print(f"❌ Error generating embeddings: {e}")
            raise

    def prepare_vectors(self, chunks: List[Dict]) -> List[tuple]:
        """Prepare vectors for Pinecone upload"""
        print(f"\n🔢 Generating embeddings for {len(chunks)} chunks...")

        vectors = []

        # Process in batches
        for i in tqdm(range(0, len(chunks), BATCH_SIZE), desc="Generating embeddings"):
            batch = chunks[i:i + BATCH_SIZE]
            texts = [chunk["text"] for chunk in batch]

            # Generate embeddings
            embeddings = self.generate_embeddings(texts)

            # Create vectors
            for chunk, embedding in zip(batch, embeddings):
                vector = (
                    chunk["chunk_id"],  # ID
                    embedding,  # Vector
                    {
                        # Metadata for filtering
                        "text": chunk["text"][:1000],  # First 1000 chars for display
                        "team": chunk["metadata"]["team"],
                        "category": chunk["metadata"]["category"],
                        "keywords": ",".join(chunk["metadata"]["keywords"]),
                        "access_level": chunk["metadata"]["access_level"],
                        "source": chunk["metadata"]["source"],
                        "chunk_index": chunk["metadata"]["chunk_index"],
                        "total_chunks": chunk["metadata"]["total_chunks"],
                    }
                )
                vectors.append(vector)

        print(f"✅ Generated {len(vectors)} vectors")
        return vectors

    def index_vectors(self, vectors: List[tuple]):
        """Upload vectors to Pinecone"""
        print(f"\n⬆️  Uploading {len(vectors)} vectors to Pinecone...")

        # Upsert in batches
        for i in tqdm(range(0, len(vectors), BATCH_SIZE), desc="Uploading vectors"):
            batch = vectors[i:i + BATCH_SIZE]
            self.index.upsert(vectors=batch)

        print(f"✅ Successfully indexed {len(vectors)} vectors")

    def verify_indexing(self):
        """Verify indexing was successful"""
        print(f"\n🔍 Verifying indexing...")

        # Get index stats
        stats = self.index.describe_index_stats()
        print(f"\n📊 Index Statistics:")
        print(f"  - Total vectors: {stats.total_vector_count}")
        print(f"  - Dimension: {stats.dimension}")
        print(f"  - Index fullness: {stats.index_fullness}")

        # Test query
        print(f"\n🧪 Testing sample query...")
        test_query = "How do I approve a POC process?"
        test_embedding = self.generate_embeddings([test_query])[0]

        results = self.index.query(
            vector=test_embedding,
            top_k=3,
            include_metadata=True
        )

        print(f"\n✅ Sample query results:")
        for i, match in enumerate(results.matches, 1):
            print(f"\n  {i}. Score: {match.score:.4f}")
            print(f"     Team: {match.metadata['team']}")
            print(f"     Text: {match.metadata['text'][:100]}...")

    def run(self, knowledge_base_dir: str):
        """Main indexing process"""
        print("=" * 60)
        print("🚀 Spinach Knowledge Base Indexing")
        print("=" * 60)

        kb_path = Path(knowledge_base_dir)
        chunks_dir = kb_path / "chunks"

        if not chunks_dir.exists():
            raise ValueError(f"Chunks directory not found: {chunks_dir}")

        # Load chunks
        chunks = self.load_chunks(chunks_dir)

        # Prepare vectors
        vectors = self.prepare_vectors(chunks)

        # Index vectors
        self.index_vectors(vectors)

        # Verify
        self.verify_indexing()

        print("\n" + "=" * 60)
        print("✅ Indexing Complete!")
        print("=" * 60)
        print(f"\nIndex Name: {PINECONE_INDEX_NAME}")
        print(f"Total Chunks Indexed: {len(chunks)}")
        print(f"Embedding Model: {EMBEDDING_MODEL}")
        print(f"Vector Dimension: {EMBEDDING_DIMENSION}")
        print("\n💡 You can now query the knowledge base using vector search!")


def main():
    """Main entry point"""
    # Get knowledge base path
    script_dir = Path(__file__).parent
    kb_dir = script_dir / "knowledge_base"

    # Check if .env exists
    env_file = script_dir / ".env"
    if not env_file.exists():
        print("\n⚠️  .env file not found!")
        print("Please create a .env file with the following variables:")
        print("""
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=spinach-kb
PINECONE_ENVIRONMENT=us-east-1

Note: No OpenAI API key needed! Using local sentence-transformers for embeddings.
        """)
        return

    try:
        # Run indexing
        indexer = KnowledgeBaseIndexer()
        indexer.run(str(kb_dir))

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
