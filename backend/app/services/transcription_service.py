"""
Audio Transcription Service
Integrates with OpenAI Whisper API for voice-to-text conversion
"""
import tempfile
from typing import Optional
from openai import OpenAI
from fastapi import HTTPException, status

from app.core.config import settings


class TranscriptionService:
    """OpenAI Whisper transcription service"""

    def __init__(self):
        """Initialize service (client created on demand)"""
        self._client = None

    @property
    def client(self):
        """Lazy-load OpenAI client"""
        if self._client is None:
            if not settings.OPENAI_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="OpenAI API key not configured. Voice transcription is unavailable."
                )
            self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    def transcribe_audio(
        self,
        audio_content: bytes,
        filename: str,
        language: Optional[str] = None,
    ) -> dict:
        """
        Transcribe audio file using OpenAI Whisper

        Args:
            audio_content: Audio file content as bytes
            filename: Original filename (used for extension)
            language: Optional language code (e.g., 'en', 'es')

        Returns:
            Dictionary with transcription results:
            {
                "text": "Transcribed text...",
                "language": "en",
                "duration": 120.5,
                "segments": [...],  # Optional detailed segments
            }

        Raises:
            HTTPException: If transcription fails
        """
        import os
        temp_file_path = None

        try:
            # Create temporary file for the original audio
            with tempfile.NamedTemporaryFile(
                suffix=self._get_file_extension(filename),
                delete=False,
            ) as temp_file:
                temp_file.write(audio_content)
                temp_file_path = temp_file.name

            # OpenAI Whisper supports WebM natively, so no conversion needed
            # This avoids the ffmpeg dependency issue
            transcription_file = temp_file_path

            # Open the file and transcribe
            with open(transcription_file, 'rb') as audio_file:
                # Call Whisper API
                if language:
                    transcript = self.client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language=language,
                        response_format="verbose_json",
                    )
                else:
                    transcript = self.client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        response_format="verbose_json",
                    )

            # Clean up temp files
            if temp_file_path and os.path.exists(temp_file_path):
                os.unlink(temp_file_path)

            # Format response
            result = {
                "text": transcript.text,
                "language": getattr(transcript, 'language', 'unknown'),
                "duration": getattr(transcript, 'duration', None),
            }

            # Include segments if available
            if hasattr(transcript, 'segments') and transcript.segments:
                result["segments"] = [
                    {
                        "start": seg.get("start") if isinstance(seg, dict) else getattr(seg, "start", None),
                        "end": seg.get("end") if isinstance(seg, dict) else getattr(seg, "end", None),
                        "text": seg.get("text") if isinstance(seg, dict) else getattr(seg, "text", ""),
                    }
                    for seg in transcript.segments
                ]

            return result

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Transcription error: {error_details}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Transcription failed: {str(e)}",
            )

    def _get_file_extension(self, filename: str) -> str:
        """
        Get file extension from filename

        Args:
            filename: Original filename

        Returns:
            File extension with dot (e.g., '.mp3', '.wav')
        """
        if '.' in filename:
            return '.' + filename.rsplit('.', 1)[1].lower()
        return '.mp3'  # Default extension

    def validate_audio_file(self, filename: str, file_size: int) -> None:
        """
        Validate audio file before processing

        Args:
            filename: Original filename
            file_size: File size in bytes

        Raises:
            HTTPException: If validation fails
        """
        # Check file extension
        allowed_extensions = {'.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.wav', '.webm'}
        extension = self._get_file_extension(filename)

        if extension not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported audio format: {extension}. "
                       f"Allowed formats: {', '.join(allowed_extensions)}",
            )

        # Check file size (OpenAI Whisper limit: 25 MB)
        max_size = 25 * 1024 * 1024  # 25 MB
        if file_size > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large: {file_size / 1024 / 1024:.2f} MB. "
                       f"Maximum allowed: 25 MB",
            )


# Singleton instance
transcription_service = TranscriptionService()
