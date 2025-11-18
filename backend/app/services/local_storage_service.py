"""
Local File Storage Service
Alternative to AWS S3 for development/testing
Stores files in local filesystem
"""
import os
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
from fastapi import UploadFile
import logging

logger = logging.getLogger(__name__)


class LocalStorageService:
    """
    Service for local file storage (alternative to S3)

    File structure:
    uploads/
    ├── {organization_id}/
    │   ├── audio/
    │   │   └── 20250108_123456_recording.mp3
    │   ├── pdf/
    │   │   └── 20250108_123456_document.pdf
    │   ├── word/
    │   │   └── 20250108_123456_doc.docx
    │   └── ...
    """

    def __init__(self):
        # Base uploads directory
        self.base_path = Path("./uploads")
        self.base_path.mkdir(exist_ok=True)
        logger.info(f"Local storage initialized: {self.base_path.absolute()}")

    def _generate_file_key(
        self, organization_id: int, file_type: str, filename: str
    ) -> str:
        """
        Generate file key (path) for storage

        Format: {organization_id}/{file_type}/{timestamp}_{filename}
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_filename = filename.replace(" ", "_")
        return f"{organization_id}/{file_type}/{timestamp}_{safe_filename}"

    async def upload_file(
        self,
        file: UploadFile,
        organization_id: int,
        file_type: str,
    ) -> Dict[str, Any]:
        """
        Upload file to local storage

        Args:
            file: FastAPI UploadFile object
            organization_id: Organization ID for isolation
            file_type: Type of file (audio, pdf, word, etc.)

        Returns:
            Dictionary with file_key and file_path

        Example:
            >>> result = await local_storage.upload_file(
            ...     file=upload_file,
            ...     organization_id=1,
            ...     file_type="audio"
            ... )
            >>> result["file_key"]
            "1/audio/20250108_123456_recording.mp3"
        """
        try:
            # Generate file key
            file_key = self._generate_file_key(
                organization_id, file_type, file.filename or "file"
            )

            # Create full path
            file_path = self.base_path / file_key
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Save file
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            # Reset file position for potential re-reading
            await file.seek(0)

            logger.info(
                f"File uploaded to local storage: {file_key} "
                f"({len(content)} bytes)"
            )

            return {
                "file_key": file_key,
                "file_path": str(file_path.absolute()),
                "file_size": len(content),
            }

        except Exception as e:
            logger.error(f"Failed to upload file to local storage: {str(e)}")
            raise

    def download_file(self, file_key: str) -> bytes:
        """
        Download file from local storage

        Args:
            file_key: File key (path) returned from upload_file

        Returns:
            File content as bytes

        Example:
            >>> content = local_storage.download_file("1/audio/file.mp3")
        """
        try:
            file_path = self.base_path / file_key

            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_key}")

            with open(file_path, "rb") as f:
                content = f.read()

            logger.info(f"File downloaded from local storage: {file_key}")
            return content

        except Exception as e:
            logger.error(f"Failed to download file from local storage: {str(e)}")
            raise

    def delete_file(self, file_key: str) -> bool:
        """
        Delete file from local storage

        Args:
            file_key: File key (path) to delete

        Returns:
            True if deleted, False if not found
        """
        try:
            file_path = self.base_path / file_key

            if not file_path.exists():
                logger.warning(f"File not found for deletion: {file_key}")
                return False

            file_path.unlink()
            logger.info(f"File deleted from local storage: {file_key}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete file from local storage: {str(e)}")
            raise

    def get_file_path(self, file_key: str) -> Path:
        """
        Get absolute file path for a file key

        Args:
            file_key: File key (path)

        Returns:
            Absolute Path object
        """
        return (self.base_path / file_key).absolute()

    def file_exists(self, file_key: str) -> bool:
        """
        Check if file exists in local storage

        Args:
            file_key: File key (path) to check

        Returns:
            True if exists, False otherwise
        """
        return (self.base_path / file_key).exists()

    def get_storage_info(self) -> Dict[str, Any]:
        """
        Get information about local storage

        Returns:
            Dictionary with storage statistics
        """
        total_size = 0
        file_count = 0

        for file_path in self.base_path.rglob("*"):
            if file_path.is_file():
                file_count += 1
                total_size += file_path.stat().st_size

        return {
            "base_path": str(self.base_path.absolute()),
            "total_files": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
        }


# Singleton instance
local_storage_service = LocalStorageService()
