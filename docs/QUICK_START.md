# Quick Start Guide: Spinach Knowledge Base

This guide will help you quickly get started with the Spinach Knowledge Base.

## What Was Created?

A machine-readable knowledge base from 15 team SOPs with:

- **32 pre-chunked segments** ready for vector database ingestion
- **15 structured markdown files** with YAML frontmatter for human reading
- **JSON metadata** for quick filtering and access control
- **Master index** for fast lookups

## Directory Structure

```
Spinach-Knowledge-Bot/
├── knowledge_base/
│   ├── knowledge_base_index.json        # Master index (start here!)
│   ├── README.md                        # Full documentation
│   ├── structured_markdown/             # Human-readable docs (15 files)
│   ├── chunks/                          # For vector DB (RAG) (15 files)
│   ├── metadata/                        # Document metadata (15 files)
│   └── raw_extracts/                    # Plain text backups (15 files)
│
├── SOPs/                                # Original PDF files (15 files)
├── QUICK_START.md                       # This file
├── KNOWLEDGE_BASE_SUMMARY.md            # Executive summary
└── Knowledge-Bot-Execution-Plan.md      # Full implementation plan
```

## Quick Access Methods

### 1. Direct File Access

The knowledge base is organized as JSON and Markdown files that you can access directly:

**Master Index** - Start here:
```bash
cat knowledge_base/knowledge_base_index.json
```

**Browse Human-Readable Docs**:
```bash
ls knowledge_base/structured_markdown/
open knowledge_base/structured_markdown/Finance\ Team.md
```

**Access Chunks for Vector DB**:
```bash
cat knowledge_base/chunks/Finance\ Team_chunks.json
```

### 2. Python API (Build Your Own)

Create your own query utility using the structured files:

```python
import json
from pathlib import Path

# Load master index
with open('knowledge_base/knowledge_base_index.json', 'r') as f:
    index = json.load(f)

# Get all teams
print(f"Total documents: {index['total_documents']}")
print(f"Teams: {index['teams']}")

# Find documents by keyword
keyword = "approval"
matching_docs = [
    doc for doc in index['documents']
    if keyword in doc['keywords']
]

print(f"\nFound {len(matching_docs)} documents with '{keyword}':")
for doc in matching_docs:
    print(f"  - {doc['team']} ({doc['category']})")
```

### 3. Load Chunks for Vector Database

```python
import json

# Load all chunks for a specific team
with open('knowledge_base/chunks/Finance Team_chunks.json', 'r') as f:
    chunks = json.load(f)

# Each chunk is ready for embedding and indexing
for chunk in chunks:
    chunk_id = chunk['chunk_id']
    text = chunk['text']
    metadata = chunk['metadata']

    # Generate embedding and index
    # embedding = embed_model.encode(text)
    # vector_db.upsert(id=chunk_id, vector=embedding, metadata=metadata)
```

### 4. Browse Structured Documentation

Open any markdown file in `knowledge_base/structured_markdown/` directory with your favorite markdown viewer or editor.

Each markdown file includes:
- YAML frontmatter with metadata
- Table of contents
- Structured sections
- Related topics

## Common Use Cases

### Use Case 1: Find Documents by Team Category

```python
import json

with open('knowledge_base/knowledge_base_index.json', 'r') as f:
    index = json.load(f)

# Get all finance documents
finance_docs = [
    doc for doc in index['documents']
    if doc['category'] == 'finance'
]

print(f"Finance documents: {len(finance_docs)}")
```

### Use Case 2: Keyword-Based Search

```python
# Find documents about approvals
approval_docs = [
    doc for doc in index['documents']
    if 'approval' in doc['keywords']
]

for doc in approval_docs:
    print(f"{doc['team']}: {doc['keywords']}")
```

### Use Case 3: Load All Chunks for Vector Database

```python
import json
from pathlib import Path

all_chunks = []

# Load chunks from all files
chunks_dir = Path('knowledge_base/chunks')
for chunk_file in chunks_dir.glob('*_chunks.json'):
    with open(chunk_file, 'r') as f:
        chunks = json.load(f)
        all_chunks.extend(chunks)

print(f"Total chunks ready for indexing: {len(all_chunks)}")
```

### Use Case 4: Vector Database Ingestion

```python
from sentence_transformers import SentenceTransformer
import json
from pathlib import Path

# Load embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')

# Load all chunks
all_chunks = []
for chunk_file in Path('knowledge_base/chunks').glob('*_chunks.json'):
    with open(chunk_file, 'r') as f:
        all_chunks.extend(json.load(f))

# Embed and index each chunk
for chunk in all_chunks:
    # Generate embedding
    embedding = model.encode(chunk['text'])

    # Index in your vector database
    vector_db.upsert(
        id=chunk['chunk_id'],
        vector=embedding.tolist(),
        metadata=chunk['metadata']
    )

print(f"✅ Indexed {len(all_chunks)} chunks")
```

### Use Case 5: RAG Query Pipeline

```python
def answer_question(question: str, vector_db, llm):
    # 1. Generate query embedding
    query_embedding = embed_model.encode(question)

    # 2. Search vector database
    results = vector_db.search(query_embedding, top_k=5)

    # 3. Build context from chunks
    context = "\n\n".join([r['text'] for r in results])

    # 4. Generate answer with LLM
    prompt = f"""
    Context from Spinach SOPs:
    {context}

    Question: {question}

    Answer based only on the context above:
    """

    answer = llm.generate(prompt)
    return answer, [r['metadata'] for r in results]

# Example usage
answer, sources = answer_question(
    "How do I approve a POC process?",
    vector_db=your_vector_db,
    llm=your_llm_client
)

print(f"Answer: {answer}")
print(f"Sources: {[s['team'] for s in sources]}")
```

## Knowledge Base Contents

### Teams Covered (15 teams, 10 categories)

**Infrastructure** (2):
- INFRA Team, IT Team

**Security** (1):
- Security Team

**Operations** (3):
- CS Team, BizOps, Ops Head

**Data** (1):
- DS Team

**Analytics** (1):
- BA Team

**Quality** (1):
- QA Team

**Legal** (1):
- Legal Team

**Sales** (1):
- Sales/AM Team

**Project Management** (1):
- APM Team

**Finance** (1):
- Finance Team

### Common Keywords

`approval`, `process`, `workflow`, `procedure`, `step`, `requirement`, `POC`, `deal`, `budget`, `credit`, `deployment`, `testing`, `QA`, `configuration`, `integration`, `development`, `documentation`, `monitoring`, `performance`, `security`, `compliance`, `database`, `infrastructure`, `project`, `schedule`, `training`, `analysis`, `dashboard`, `report`, `HubSpot`, `Spinach`

## File Formats

### Master Index (`knowledge_base_index.json`)

Quick lookup index containing:
- Generation timestamp
- Total document count
- Team categorization
- Document mappings (markdown, chunks, metadata files)
- Extracted keywords per document

**Structure**:
```json
{
  "generated_at": "2025-11-06T15:44:04.118585",
  "total_documents": 15,
  "teams": {
    "finance": ["Finance Team"],
    "operations": ["CS Team", "BizOps", "Ops Head"],
    ...
  },
  "documents": [
    {
      "id": "unique_id",
      "team": "Finance Team",
      "category": "finance",
      "keywords": ["approval", "credit", "POC", ...],
      "chunk_count": 3,
      "markdown_file": "structured_markdown/Finance Team.md",
      "chunks_file": "chunks/Finance Team_chunks.json",
      "metadata_file": "metadata/Finance Team_metadata.json"
    },
    ...
  ]
}
```

### Chunk Files (`chunks/*_chunks.json`)

Pre-chunked content optimized for vector databases:
- **Chunk size**: ~800 words
- **Overlap**: 150 words (for context preservation)
- **Metadata**: Preserved from parent document + chunk-specific info

**Chunk Structure**:
```json
[
  {
    "chunk_id": "doc_id_chunk_0",
    "text": "Chunk content (~800 words)...",
    "metadata": {
      "id": "parent_doc_id",
      "team": "Team Name",
      "category": "category",
      "keywords": ["keyword1", "keyword2", ...],
      "chunk_index": 0,
      "total_chunks": 3,
      "access_level": "team_access_level",
      ...
    }
  },
  ...
]
```

### Structured Markdown (`structured_markdown/*.md`)

Formatted documents with:
- **YAML Frontmatter**: Metadata (team, category, keywords, version, etc.)
- **Table of Contents**: Auto-generated from sections
- **Structured Sections**: Organized by detected headings

**Example**:
```markdown
---
id: 33fe155b95fd
team: Finance Team
category: finance
keywords: ["project", "dashboard", "POC", "credit", ...]
---

# Finance - Standard Operating Procedures

## Table of Contents
1. [Purpose](#purpose)
2. [Scope](#scope)
...

## Purpose
...
```

## Integration Examples

### With Pinecone

```python
import pinecone
from sentence_transformers import SentenceTransformer
import json
from pathlib import Path

# Initialize Pinecone
pinecone.init(api_key="your-api-key", environment="us-west1-gcp")
index = pinecone.Index("spinach-kb")

# Load embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')

# Load all chunks
all_chunks = []
for chunk_file in Path('knowledge_base/chunks').glob('*_chunks.json'):
    with open(chunk_file, 'r') as f:
        all_chunks.extend(json.load(f))

# Index chunks
for chunk in all_chunks:
    embedding = model.encode(chunk['text'])

    index.upsert(
        vectors=[(
            chunk['chunk_id'],
            embedding.tolist(),
            {
                "text": chunk['text'],
                "team": chunk['metadata']['team'],
                "category": chunk['metadata']['category'],
                "keywords": chunk['metadata']['keywords']
            }
        )]
    )

print(f"✅ Indexed {len(all_chunks)} chunks in Pinecone")
```

### With LangChain

```python
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings
from langchain.schema import Document
import json
from pathlib import Path

# Load all chunks as LangChain documents
documents = []
for chunk_file in Path('knowledge_base/chunks').glob('*_chunks.json'):
    with open(chunk_file, 'r') as f:
        chunks = json.load(f)

        for chunk in chunks:
            doc = Document(
                page_content=chunk['text'],
                metadata=chunk['metadata']
            )
            documents.append(doc)

# Create vector store
embeddings = OpenAIEmbeddings()
vectorstore = Chroma.from_documents(
    documents,
    embeddings,
    collection_name="spinach-kb"
)

# Query
results = vectorstore.similarity_search("How do I approve a process?", k=5)
print(f"Found {len(results)} relevant chunks")
```

## Performance Characteristics

- **Total Documents**: 15
- **Total Chunks**: 32
- **Avg Chunks/Doc**: 2.13
- **Chunk Size**: ~800 words
- **Chunk Overlap**: 150 words
- **Index Size**: < 500 KB
- **Total Size**: ~500 KB

## Metadata Schema

Each document/chunk includes:

```json
{
  "id": "unique_id",
  "team": "Team Name",
  "team_full_name": "Full Team Description",
  "category": "team_category",
  "language": "english",
  "keywords": ["keyword1", "keyword2", ...],
  "section_count": 10,
  "last_updated": "2025-11-06",
  "version": "1.0",
  "access_level": "team_access_level",
  "priority": "high",
  "source": "SOP - Team.pdf"
}
```

## Next Steps for RAG Integration

1. **Choose Vector Database**
   - Pinecone (managed, easy)
   - Weaviate (feature-rich)
   - Qdrant (self-hosted option)

2. **Select Embedding Model**
   - Voyage AI (recommended by Anthropic for Claude)
   - OpenAI text-embedding-3-large
   - sentence-transformers/all-MiniLM-L6-v2

3. **Index All Chunks**
   - Load all chunks from `knowledge_base/chunks/`
   - Generate embeddings
   - Index in your vector database

4. **Build RAG Pipeline**
   - Semantic search for retrieval
   - Claude Sonnet 4.5 for generation
   - Add semantic caching with Redis

5. **Create Frontend**
   - React + TypeScript
   - Team-based tabs (15 teams)
   - Query suggestions from cache
   - Rich outputs (diagrams, tables, files)

## Resources

- **Full Documentation**: `knowledge_base/README.md`
- **Master Index**: `knowledge_base/knowledge_base_index.json`
- **Structured Docs**: `knowledge_base/structured_markdown/`
- **Chunks for Vector DB**: `knowledge_base/chunks/`
- **Execution Plan**: `Knowledge-Bot-Execution-Plan.md`

## Summary

You now have a **production-ready knowledge base** with:

✅ 15 team SOPs extracted and structured
✅ 32 pre-chunked segments for vector DB
✅ JSON index for quick access
✅ Multiple formats for different use cases
✅ Ready for RAG integration

**Next**: Choose your vector database and start building the RAG pipeline!

---

**Generated**: November 6, 2025
**Status**: Ready for Integration
