"""
Input Processing API Endpoints
Handles voice, PDF, Word, and URL inputs for SOP creation
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
import os

from app.core.database import get_db
from app.core.deps import get_current_user, get_organization_context
from app.models.user import User
from app.models.input_source import InputSource
from app.services.transcription_service import transcription_service
from app.services.document_service import document_service
from app.services.scraping_service import scraping_service

# Use local storage or S3 based on configuration
USE_LOCAL_STORAGE = os.getenv("USE_LOCAL_STORAGE", "true").lower() == "true"

if USE_LOCAL_STORAGE:
    from app.services.local_storage_service import local_storage_service as storage_service
else:
    from app.services.s3_service import s3_service as storage_service

router = APIRouter()


@router.post("/voice", response_model=dict, status_code=status.HTTP_201_CREATED)
async def process_voice_input(
    audio_file: UploadFile = File(..., description="Audio file (mp3, wav, m4a, webm)"),
    language: Optional[str] = Form(None, description="Language code (e.g., 'en', 'es')"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Process voice input for SOP creation

    Steps:
    1. Validate audio file
    2. Upload to S3
    3. Transcribe with OpenAI Whisper
    4. Save InputSource record
    5. Return transcription

    Supported formats: mp3, mp4, mpeg, mpga, m4a, wav, webm
    Max file size: 25 MB (Whisper API limit)

    Example:
    ```bash
    curl -X POST "http://localhost:8000/api/v1/input/voice" \
      -H "Authorization: Bearer {token}" \
      -F "audio_file=@recording.mp3" \
      -F "language=en"
    ```

    Returns:
    ```json
    {
        "input_source_id": 1,
        "transcription": "This is the transcribed text...",
        "language": "en",
        "duration": 120.5,
        "word_count": 245,
        "s3_key": "1/voice/20241108_123456_recording.mp3"
    }
    ```
    """
    try:
        # Read file content for validation
        content = await audio_file.read()
        file_size = len(content)
        await audio_file.seek(0)  # Reset file pointer

        # Validate audio file
        transcription_service.validate_audio_file(
            filename=audio_file.filename or "audio.mp3",
            file_size=file_size,
        )

        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Upload to storage (local or S3)
        upload_result = await storage_service.upload_file(
            file=audio_file,
            organization_id=target_org_id,
            file_type="voice",
        )

        # Transcribe audio
        transcription_result = transcription_service.transcribe_audio(
            audio_content=content,
            filename=audio_file.filename or "audio.mp3",
            language=language,
        )

        # Calculate word count
        word_count = len(transcription_result['text'].split())

        # Save InputSource record
        file_key = upload_result.get('file_key') or upload_result.get('s3_key')
        input_source = InputSource(
            input_type="voice",
            original_filename=audio_file.filename,
            s3_key=file_key,  # Using s3_key field for both local and S3 storage
            transcription=transcription_result['text'],
            raw_content=transcription_result['text'],
            processing_status="completed",
            file_size=file_size,
            file_type=audio_file.content_type,
            audio_duration=transcription_result.get('duration'),
            sop_id=None,  # Will be linked when SOP is created
        )

        db.add(input_source)
        db.commit()
        db.refresh(input_source)

        return {
            "input_source_id": input_source.id,
            "transcription": transcription_result['text'],
            "language": transcription_result.get('language', 'unknown'),
            "duration": transcription_result.get('duration'),
            "word_count": word_count,
            "file_key": file_key,
            "segments": transcription_result.get('segments'),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process voice input: {str(e)}",
        )


@router.get("/voice/{input_source_id}", response_model=dict)
def get_voice_input(
    input_source_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get voice input details

    Returns transcription and metadata for a previously uploaded voice input.
    """
    input_source = db.query(InputSource).filter(
        InputSource.id == input_source_id,
        InputSource.input_type == "voice",
    ).first()

    if not input_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Voice input {input_source_id} not found",
        )

    # Generate URL for audio file (presigned for S3, path for local)
    audio_url = None
    if not USE_LOCAL_STORAGE and input_source.s3_key:
        try:
            from app.services.s3_service import s3_service
            audio_url = s3_service.generate_presigned_url(input_source.s3_key)
        except:
            pass  # If S3 service fails, return without audio_url

    return {
        "id": input_source.id,
        "transcription": input_source.transcription,
        "audio_url": audio_url,
        "file_key": input_source.s3_key,
        "duration": input_source.audio_duration,
        "word_count": len(input_source.transcription.split()) if input_source.transcription else 0,
        "created_at": input_source.created_at,
        "status": input_source.processing_status,
    }


# PDF Upload Endpoint
@router.post("/pdf", response_model=dict, status_code=status.HTTP_201_CREATED)
async def process_pdf_input(
    pdf_file: UploadFile = File(..., description="PDF file"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    organization_id: Optional[int] = Depends(get_organization_context),
):
    """
    Process PDF file for SOP creation

    Steps:
    1. Validate PDF file
    2. Upload to S3
    3. Extract text using PyPDF2
    4. Save InputSource record
    5. Return extracted text

    Max file size: 50 MB
    """
    try:
        # Read file content
        content = await pdf_file.read()
        file_size = len(content)
        await pdf_file.seek(0)

        # Validate PDF file
        document_service.validate_document(
            filename=pdf_file.filename or "document.pdf",
            file_size=file_size,
            doc_type="pdf",
        )

        # Determine target organization (respect X-Organization-ID header for super admin)
        target_org_id = organization_id if organization_id is not None else current_user.organization_id

        # Upload to storage (local or S3)
        upload_result = await storage_service.upload_file(
            file=pdf_file,
            organization_id=target_org_id,
            file_type="pdf",
        )

        # Extract text from PDF
        extraction_result = document_service.extract_from_pdf(
            content=content,
            filename=pdf_file.filename or "document.pdf",
        )

        # Save InputSource record
        file_key = upload_result.get('file_key') or upload_result.get('s3_key')
        input_source = InputSource(
            input_type="pdf",
            original_filename=pdf_file.filename,
            s3_key=file_key,  # Using s3_key field for both local and S3 storage
            raw_content=extraction_result['text'],
            processing_status="completed",
            file_size=file_size,
            file_type=pdf_file.content_type,
            sop_id=None,
        )

        db.add(input_source)
        db.commit()
        db.refresh(input_source)

        return {
            "input_source_id": input_source.id,
            "text": extraction_result['text'],
            "metadata": extraction_result['metadata'],
            "file_key": file_key,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process PDF: {str(e)}",
        )


# Word Document Upload Endpoint
@router.post("/word", response_model=dict, status_code=status.HTTP_201_CREATED)
async def process_word_input(
    word_file: UploadFile = File(..., description="Word document (.docx)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Process Word document for SOP creation

    Steps:
    1. Validate Word file
    2. Upload to S3
    3. Extract text using python-docx
    4. Save InputSource record
    5. Return extracted text

    Supported format: .docx
    Max file size: 50 MB
    """
    try:
        # Read file content
        content = await word_file.read()
        file_size = len(content)
        await word_file.seek(0)

        # Validate Word file
        document_service.validate_document(
            filename=word_file.filename or "document.docx",
            file_size=file_size,
            doc_type="word",
        )

        # Upload to storage (local or S3)
        upload_result = await storage_service.upload_file(
            file=word_file,
            organization_id=current_user.organization_id,
            file_type="word",
        )

        # Extract text from Word
        extraction_result = document_service.extract_from_word(
            content=content,
            filename=word_file.filename or "document.docx",
        )

        # Save InputSource record
        file_key = upload_result.get('file_key') or upload_result.get('s3_key')
        input_source = InputSource(
            input_type="word",
            original_filename=word_file.filename,
            s3_key=file_key,  # Using s3_key field for both local and S3 storage
            raw_content=extraction_result['text'],
            processing_status="completed",
            file_size=file_size,
            file_type=word_file.content_type,
            sop_id=None,
        )

        db.add(input_source)
        db.commit()
        db.refresh(input_source)

        return {
            "input_source_id": input_source.id,
            "text": extraction_result['text'],
            "metadata": extraction_result['metadata'],
            "file_key": file_key,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process Word document: {str(e)}",
        )


# URL Scraping Endpoint
@router.post("/url", response_model=dict, status_code=status.HTTP_201_CREATED)
async def process_url_input(
    url: str = Form(..., description="URL to scrape"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Process URL for SOP creation

    Steps:
    1. Validate URL
    2. Scrape content using BeautifulSoup
    3. Extract metadata (title, description, author, etc.)
    4. Save InputSource record
    5. Return scraped content

    Example:
    ```bash
    curl -X POST "http://localhost:8000/api/v1/input/url" \
      -H "Authorization: Bearer {token}" \
      -F "url=https://example.com/article"
    ```

    Returns:
    ```json
    {
        "input_source_id": 1,
        "text": "Scraped content...",
        "metadata": {
            "title": "Article Title",
            "description": "Article description",
            "author": "John Doe",
            "word_count": 1500
        }
    }
    ```
    """
    try:
        # Scrape URL
        scraping_result = scraping_service.scrape_url(url)

        # Save InputSource record
        input_source = InputSource(
            input_type="url",
            url=url,
            raw_content=scraping_result['text'],
            processing_status="completed",
            scraped_metadata=scraping_result['metadata'],
            sop_id=None,
        )

        db.add(input_source)
        db.commit()
        db.refresh(input_source)

        return {
            "input_source_id": input_source.id,
            "text": scraping_result['text'],
            "metadata": scraping_result['metadata'],
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process URL: {str(e)}",
        )


# Text Input Endpoint
@router.post("/text", response_model=dict, status_code=status.HTTP_201_CREATED)
async def process_text_input(
    text: str = Form(..., description="Raw text content"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Process manual text input for SOP creation

    Steps:
    1. Validate text content
    2. Save InputSource record
    3. Return text with metadata

    Example:
    ```bash
    curl -X POST "http://localhost:8000/api/v1/input/text" \
      -H "Authorization: Bearer {token}" \
      -F "text=This is the content for my SOP..."
    ```

    Returns:
    ```json
    {
        "input_source_id": 1,
        "text": "This is the content...",
        "metadata": {
            "word_count": 150,
            "character_count": 890
        }
    }
    ```
    """
    try:
        # Validate text
        if not text or not text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text content cannot be empty",
            )

        if len(text) > 50000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text content exceeds maximum length of 50,000 characters",
            )

        # Calculate metadata
        word_count = len(text.split())
        character_count = len(text)

        # Save InputSource record
        input_source = InputSource(
            input_type="text",
            raw_content=text,
            processing_status="completed",
            scraped_metadata={
                "word_count": word_count,
                "character_count": character_count,
            },
            sop_id=None,
        )

        db.add(input_source)
        db.commit()
        db.refresh(input_source)

        return {
            "input_source_id": input_source.id,
            "text": text,
            "metadata": {
                "word_count": word_count,
                "character_count": character_count,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process text input: {str(e)}",
        )
