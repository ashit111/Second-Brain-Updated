"""
Document Processing Service
Extracts text from PDF and Word documents
"""
import io
import re
from typing import Dict, Any
from fastapi import HTTPException, status
from PyPDF2 import PdfReader
from docx import Document as DocxDocument


class DocumentService:
    """Service for extracting text from documents"""

    @staticmethod
    def extract_from_pdf(content: bytes, filename: str) -> Dict[str, Any]:
        """
        Extract text from PDF file

        Args:
            content: PDF file content as bytes
            filename: Original filename

        Returns:
            Dictionary with extracted text and metadata

        Raises:
            HTTPException: If extraction fails
        """
        try:
            # Create PDF reader from bytes
            pdf_file = io.BytesIO(content)
            reader = PdfReader(pdf_file)

            # Extract text from all pages
            text_parts = []
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            # Combine all text
            full_text = '\n\n'.join(text_parts)

            # Clean up text
            full_text = DocumentService._clean_text(full_text)

            # Get metadata
            metadata = {
                'page_count': len(reader.pages),
                'word_count': len(full_text.split()),
                'char_count': len(full_text),
            }

            # Try to extract PDF metadata
            if reader.metadata:
                if reader.metadata.title:
                    metadata['title'] = reader.metadata.title
                if reader.metadata.author:
                    metadata['author'] = reader.metadata.author
                if reader.metadata.subject:
                    metadata['subject'] = reader.metadata.subject

            return {
                'text': full_text,
                'metadata': metadata,
            }

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to extract text from PDF: {str(e)}",
            )

    @staticmethod
    def extract_from_word(content: bytes, filename: str) -> Dict[str, Any]:
        """
        Extract text from Word document (docx)

        Args:
            content: Word file content as bytes
            filename: Original filename

        Returns:
            Dictionary with extracted text and metadata

        Raises:
            HTTPException: If extraction fails
        """
        try:
            # Create Word document from bytes
            doc_file = io.BytesIO(content)
            document = DocxDocument(doc_file)

            # Extract text from paragraphs
            paragraphs = []
            for para in document.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text.strip())

            # Extract text from tables
            tables_text = []
            for table in document.tables:
                for row in table.rows:
                    row_text = ' | '.join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                    if row_text:
                        tables_text.append(row_text)

            # Combine all text
            full_text = '\n\n'.join(paragraphs)
            if tables_text:
                full_text += '\n\n# Tables\n\n' + '\n'.join(tables_text)

            # Clean up text
            full_text = DocumentService._clean_text(full_text)

            # Get metadata
            metadata = {
                'paragraph_count': len(paragraphs),
                'table_count': len(document.tables),
                'word_count': len(full_text.split()),
                'char_count': len(full_text),
            }

            # Try to extract document properties
            try:
                core_props = document.core_properties
                if core_props.title:
                    metadata['title'] = core_props.title
                if core_props.author:
                    metadata['author'] = core_props.author
                if core_props.subject:
                    metadata['subject'] = core_props.subject
                if core_props.keywords:
                    metadata['keywords'] = core_props.keywords
            except:
                pass  # Ignore if properties not available

            return {
                'text': full_text,
                'metadata': metadata,
            }

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to extract text from Word document: {str(e)}",
            )

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Clean extracted text

        Args:
            text: Raw extracted text

        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove excessive newlines (keep max 2)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Remove leading/trailing whitespace
        text = text.strip()

        return text

    @staticmethod
    def validate_document(filename: str, file_size: int, doc_type: str) -> None:
        """
        Validate document before processing

        Args:
            filename: Original filename
            file_size: File size in bytes
            doc_type: Document type ('pdf' or 'word')

        Raises:
            HTTPException: If validation fails
        """
        # Check file extension
        if doc_type == 'pdf':
            allowed_extensions = {'.pdf'}
        elif doc_type == 'word':
            allowed_extensions = {'.docx', '.doc'}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid document type: {doc_type}",
            )

        extension = '.' + filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

        if extension not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: {extension}. "
                       f"Allowed formats: {', '.join(allowed_extensions)}",
            )

        # Check file size (50 MB limit)
        max_size = 50 * 1024 * 1024  # 50 MB
        if file_size > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large: {file_size / 1024 / 1024:.2f} MB. "
                       f"Maximum allowed: 50 MB",
            )


# Singleton instance
document_service = DocumentService()
