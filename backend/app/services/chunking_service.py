"""
Chunking Service
Implements semantic chunking with 800-word chunks and 150-word overlap
Compatible with RAG product format requirements
"""
from typing import List, Dict, Any, Optional
import re
import logging

logger = logging.getLogger(__name__)


class ChunkingService:
    """
    Service for semantic chunking of SOP content

    Strategy:
    - Target chunk size: 800 words
    - Overlap: 150 words
    - Preserve sentence boundaries (semantic chunking)
    - Maintain markdown structure awareness
    - Generate metadata for each chunk

    RAG Product Format:
    Each chunk contains:
    - chunk_text: The actual content
    - chunk_index: Sequential number (0-based)
    - total_chunks: Total number of chunks
    - word_count: Number of words in chunk
    - metadata: Additional context (title, section, etc.)
    """

    # Chunking parameters (from PRD requirements)
    CHUNK_SIZE = 800  # Target words per chunk
    OVERLAP_SIZE = 150  # Words overlap between chunks
    MIN_CHUNK_SIZE = 50  # Minimum viable chunk size (lowered for short test documents)

    def __init__(self):
        logger.info(
            f"Chunking service initialized: "
            f"chunk_size={self.CHUNK_SIZE}, "
            f"overlap={self.OVERLAP_SIZE}"
        )

    def chunk_sop(
        self,
        content: str,
        sop_id: int,
        sop_title: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Chunk SOP content into semantic chunks

        Args:
            content: Full SOP markdown content
            sop_id: SOP database ID
            sop_title: SOP title for metadata
            metadata: Additional metadata (category, team, keywords, etc.)

        Returns:
            List of chunk dictionaries in RAG-compatible format

        Example:
            >>> chunks = chunking_service.chunk_sop(
            ...     content="# SOP Title\\n\\nThis is content...",
            ...     sop_id=123,
            ...     sop_title="Docker Deployment",
            ...     metadata={"category": "DevOps", "team": "Engineering"}
            ... )
            >>> len(chunks)
            3
            >>> chunks[0]["chunk_index"]
            0
            >>> chunks[0]["word_count"]
            785
        """
        if not content or not content.strip():
            raise ValueError("Content cannot be empty")

        # Ensure metadata is a dict or empty dict (handle SQLAlchemy objects)
        if metadata is None:
            metadata = {}
        elif not isinstance(metadata, dict):
            # If it's a SQLAlchemy object or other non-dict, convert to empty dict
            logger.warning(f"Metadata is not a dict (type: {type(metadata)}), using empty dict")
            metadata = {}

        # Extract sections from markdown
        sections = self._parse_markdown_sections(content)

        # Split content into sentences
        sentences = self._split_into_sentences(content)

        # Create chunks with overlap
        chunks = self._create_chunks_with_overlap(sentences, sections)

        # Format chunks for RAG
        formatted_chunks = []
        total_chunks = len(chunks)

        for i, chunk_data in enumerate(chunks):
            chunk_dict = {
                # Core content
                "chunk_text": chunk_data["text"],
                "chunk_index": i,
                "total_chunks": total_chunks,
                "word_count": chunk_data["word_count"],
                # SOP reference
                "sop_id": sop_id,
                "sop_title": sop_title,
                # Section context
                "section_title": chunk_data.get("section_title"),
                "section_level": chunk_data.get("section_level"),
                # Position info
                "start_char": chunk_data["start_char"],
                "end_char": chunk_data["end_char"],
                # Metadata from SOP
                "metadata": {
                    **(metadata or {}),
                    "chunk_type": chunk_data.get("chunk_type", "body"),
                    "has_code": chunk_data.get("has_code", False),
                    "has_list": chunk_data.get("has_list", False),
                    "has_table": chunk_data.get("has_table", False),
                },
            }
            formatted_chunks.append(chunk_dict)

        if total_chunks > 0:
            avg_words = sum(c['word_count'] for c in formatted_chunks) / total_chunks
            logger.info(
                f"Created {total_chunks} chunks for SOP {sop_id} "
                f"(avg {avg_words:.0f} words/chunk)"
            )
        else:
            logger.warning(f"No chunks created for SOP {sop_id} - content may be too short")

        return formatted_chunks

    def _parse_markdown_sections(self, content: str) -> List[Dict[str, Any]]:
        """
        Parse markdown to identify sections and their hierarchy

        Returns:
            List of sections with title, level, start_pos, end_pos
        """
        sections = []
        lines = content.split("\n")
        current_pos = 0

        for i, line in enumerate(lines):
            # Match markdown headers (# Header, ## Header, etc.)
            header_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if header_match:
                level = len(header_match.group(1))
                title = header_match.group(2).strip()
                sections.append(
                    {
                        "title": title,
                        "level": level,
                        "start_pos": current_pos,
                        "line_num": i,
                    }
                )

            current_pos += len(line) + 1  # +1 for newline

        # Set end positions
        for i, section in enumerate(sections):
            if i < len(sections) - 1:
                section["end_pos"] = sections[i + 1]["start_pos"]
            else:
                section["end_pos"] = len(content)

        return sections

    def _split_into_sentences(self, text: str) -> List[Dict[str, Any]]:
        """
        Split text into sentences while preserving position info

        Returns:
            List of sentences with text, word_count, start_char, end_char
        """
        # Simplified approach: split on newlines to get lines/paragraphs
        # This avoids complex regex issues while still creating meaningful chunks
        raw_sentences = [line.strip() for line in text.split('\n') if line.strip()]

        sentences = []
        current_pos = 0

        for sent in raw_sentences:
            sent = sent.strip()
            if not sent:
                continue

            word_count = len(sent.split())
            start_char = text.find(sent, current_pos)
            end_char = start_char + len(sent)

            # Detect content types
            has_code = "```" in sent or "`" in sent
            has_list = bool(re.search(r"^\s*[-*+]\s", sent, re.MULTILINE))
            has_table = "|" in sent and sent.count("|") >= 2

            sentences.append(
                {
                    "text": sent,
                    "word_count": word_count,
                    "start_char": start_char,
                    "end_char": end_char,
                    "has_code": has_code,
                    "has_list": has_list,
                    "has_table": has_table,
                }
            )

            current_pos = end_char

        return sentences

    def _create_chunks_with_overlap(
        self,
        sentences: List[Dict[str, Any]],
        sections: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Create chunks with specified size and overlap

        Algorithm:
        1. Start with empty chunk
        2. Add sentences until reaching CHUNK_SIZE
        3. Create new chunk starting from OVERLAP_SIZE back
        4. Preserve sentence boundaries
        """
        chunks = []
        current_chunk_sentences = []
        current_word_count = 0

        i = 0
        while i < len(sentences):
            sentence = sentences[i]

            # Add sentence to current chunk
            current_chunk_sentences.append(sentence)
            current_word_count += sentence["word_count"]

            # Check if chunk is complete
            if current_word_count >= self.CHUNK_SIZE:
                # Create chunk
                chunk = self._finalize_chunk(
                    current_chunk_sentences, sections, len(chunks)
                )
                chunks.append(chunk)

                # Calculate overlap - go back OVERLAP_SIZE words
                overlap_word_count = 0
                overlap_start = len(current_chunk_sentences) - 1

                # Find where to start next chunk (overlap)
                while overlap_start >= 0 and overlap_word_count < self.OVERLAP_SIZE:
                    overlap_word_count += current_chunk_sentences[overlap_start][
                        "word_count"
                    ]
                    overlap_start -= 1

                # Reset for next chunk with overlap
                overlap_start = max(0, overlap_start + 1)
                current_chunk_sentences = current_chunk_sentences[overlap_start:]
                current_word_count = sum(s["word_count"] for s in current_chunk_sentences)

            i += 1

        # Add final chunk if it has content
        if current_chunk_sentences and current_word_count >= self.MIN_CHUNK_SIZE:
            chunk = self._finalize_chunk(
                current_chunk_sentences, sections, len(chunks)
            )
            chunks.append(chunk)

        return chunks

    def _finalize_chunk(
        self,
        sentences: List[Dict[str, Any]],
        sections: List[Dict[str, Any]],
        chunk_index: int,
    ) -> Dict[str, Any]:
        """
        Finalize chunk with metadata and formatting
        """
        # Combine sentences
        chunk_text = " ".join(s["text"] for s in sentences)
        word_count = sum(s["word_count"] for s in sentences)

        # Get position
        start_char = sentences[0]["start_char"]
        end_char = sentences[-1]["end_char"]

        # Find containing section
        section_title = None
        section_level = None
        for section in sections:
            if section["start_pos"] <= start_char < section["end_pos"]:
                section_title = section["title"]
                section_level = section["level"]
                break

        # Detect content types
        has_code = any(s.get("has_code", False) for s in sentences)
        has_list = any(s.get("has_list", False) for s in sentences)
        has_table = any(s.get("has_table", False) for s in sentences)

        # Determine chunk type
        if section_title and section_level <= 2:
            chunk_type = "header"
        elif has_code:
            chunk_type = "code"
        elif has_table:
            chunk_type = "table"
        elif has_list:
            chunk_type = "list"
        else:
            chunk_type = "body"

        return {
            "text": chunk_text,
            "word_count": word_count,
            "start_char": start_char,
            "end_char": end_char,
            "section_title": section_title,
            "section_level": section_level,
            "chunk_type": chunk_type,
            "has_code": has_code,
            "has_list": has_list,
            "has_table": has_table,
        }

    def estimate_chunks(self, word_count: int) -> int:
        """
        Estimate number of chunks for given word count

        Args:
            word_count: Total words in content

        Returns:
            Estimated number of chunks

        Formula:
            chunks = max(1, (word_count - OVERLAP_SIZE) / (CHUNK_SIZE - OVERLAP_SIZE))
        """
        if word_count <= self.CHUNK_SIZE:
            return 1

        # Account for overlap in calculation
        effective_chunk_size = self.CHUNK_SIZE - self.OVERLAP_SIZE
        estimated = max(1, (word_count - self.OVERLAP_SIZE) // effective_chunk_size + 1)

        return estimated


# Singleton instance - ALWAYS initialize (needed for both Gemini and Pinecone modes)
chunking_service = ChunkingService()

def get_chunking_service():
    """Get the chunking service singleton"""
    return chunking_service
