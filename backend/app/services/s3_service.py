"""
AWS S3 Service
Handles file uploads, downloads, and presigned URL generation
"""
import os
from typing import Optional, BinaryIO
from datetime import datetime
import boto3
from botocore.exceptions import ClientError
from fastapi import UploadFile, HTTPException, status

from app.core.config import settings


class S3Service:
    """AWS S3 file storage service"""

    def __init__(self):
        """Initialize S3 client"""
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.bucket_name = settings.S3_BUCKET_NAME

    def generate_s3_key(
        self,
        organization_id: int,
        file_type: str,
        filename: str,
    ) -> str:
        """
        Generate S3 key with organized structure

        Format: {organization_id}/{file_type}/{timestamp}_{filename}

        Args:
            organization_id: Organization ID
            file_type: Type of file (voice, pdf, word, etc.)
            filename: Original filename

        Returns:
            S3 key string
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        safe_filename = filename.replace(' ', '_')
        return f"{organization_id}/{file_type}/{timestamp}_{safe_filename}"

    async def upload_file(
        self,
        file: UploadFile,
        organization_id: int,
        file_type: str,
    ) -> dict:
        """
        Upload file to S3

        Args:
            file: FastAPI UploadFile object
            organization_id: Organization ID
            file_type: Type of file (voice, pdf, word)

        Returns:
            Dictionary with s3_key, file_size, content_type

        Raises:
            HTTPException: If upload fails
        """
        try:
            # Generate S3 key
            s3_key = self.generate_s3_key(
                organization_id=organization_id,
                file_type=file_type,
                filename=file.filename or 'unnamed',
            )

            # Read file content
            content = await file.read()
            file_size = len(content)

            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=content,
                ContentType=file.content_type or 'application/octet-stream',
            )

            return {
                's3_key': s3_key,
                'file_size': file_size,
                'content_type': file.content_type,
                'original_filename': file.filename,
            }

        except ClientError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload file to S3: {str(e)}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unexpected error during file upload: {str(e)}",
            )

    def download_file(self, s3_key: str) -> bytes:
        """
        Download file from S3

        Args:
            s3_key: S3 key of the file

        Returns:
            File content as bytes

        Raises:
            HTTPException: If download fails
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key,
            )
            return response['Body'].read()

        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"File not found: {s3_key}",
                )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to download file from S3: {str(e)}",
            )

    def generate_presigned_url(
        self,
        s3_key: str,
        expiration: int = 3600,
    ) -> str:
        """
        Generate presigned URL for file access

        Args:
            s3_key: S3 key of the file
            expiration: URL expiration time in seconds (default 1 hour)

        Returns:
            Presigned URL string

        Raises:
            HTTPException: If URL generation fails
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key,
                },
                ExpiresIn=expiration,
            )
            return url

        except ClientError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate presigned URL: {str(e)}",
            )

    def delete_file(self, s3_key: str) -> None:
        """
        Delete file from S3

        Args:
            s3_key: S3 key of the file

        Raises:
            HTTPException: If deletion fails
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key,
            )
        except ClientError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete file from S3: {str(e)}",
            )

    def file_exists(self, s3_key: str) -> bool:
        """
        Check if file exists in S3

        Args:
            s3_key: S3 key of the file

        Returns:
            True if file exists, False otherwise
        """
        try:
            self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key,
            )
            return True
        except ClientError:
            return False


# Singleton instance
s3_service = S3Service()
