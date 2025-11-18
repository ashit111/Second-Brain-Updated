"""
Gemini File Search Service
Handles document indexing and querying via Google Gemini File Search API
Uses REST API directly since Python SDK doesn't have file_search_stores yet
"""
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
import requests
import time

logger = logging.getLogger(__name__)


class GeminiFileSearchService:
    """
    Service for managing Gemini File Search stores and querying documents.
    Uses REST API directly for file_search_stores functionality.
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        """
        Initialize the Gemini File Search service.

        Args:
            api_key: Google AI API key
            model: Gemini model to use (default: gemini-2.5-flash)
        """
        self.api_key = api_key
        self.model = model
        self.session = requests.Session()
        logger.info(f"Initialized GeminiFileSearchService with model: {model}")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with API key"""
        return {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json"
        }

    async def create_store(self, organization_id: int, name: Optional[str] = None) -> str:
        """
        Create a new File Search store for an organization.

        Args:
            organization_id: Organization ID
            name: Optional display name for the store

        Returns:
            Store ID (corpus resource name)
        """
        try:
            if name is None:
                name = f"org_{organization_id}_store"

            logger.info(f"Creating File Search store for organization {organization_id}")

            # Create file search store using REST API
            url = f"{self.BASE_URL}/fileSearchStores"
            params = {"key": self.api_key}
            payload = {
                "displayName": name
            }

            response = self.session.post(url, json=payload, params=params)
            response.raise_for_status()

            result = response.json()
            store_id = result.get("name")

            logger.info(f"Created File Search store: {store_id}")
            return store_id

        except Exception as e:
            logger.error(f"Failed to create File Search store: {str(e)}")
            raise

    async def upload_file(
        self,
        store_id: str,
        file_path: str,
        display_name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Upload a file to the specified File Search store.

        Args:
            store_id: Store ID (fileSearchStore resource name)
            file_path: Path to the file to upload
            display_name: Optional display name for the file
            metadata: Optional metadata dictionary

        Returns:
            File ID (document resource name)
        """
        try:
            file_path_obj = Path(file_path)

            if not file_path_obj.exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            file_size = file_path_obj.stat().st_size
            file_size_mb = file_size / (1024 * 1024)

            # Check file size limit (100MB)
            if file_size_mb > 100:
                raise ValueError(f"File size ({file_size_mb:.2f}MB) exceeds 100MB limit")

            if display_name is None:
                display_name = file_path_obj.name

            logger.info(f"Uploading file to store {store_id}: {display_name} ({file_size_mb:.2f}MB)")

            # Step 1: Upload file to Files API first
            logger.info("Step 1: Uploading file to Files API...")

            with open(file_path, 'rb') as f:
                file_content = f.read()

            # Step 1a: Initialize resumable upload to get upload URL
            init_url = f"https://generativelanguage.googleapis.com/upload/v1beta/files"
            init_headers = {
                "X-Goog-Upload-Protocol": "resumable",
                "X-Goog-Upload-Command": "start",
                "X-Goog-Upload-Header-Content-Length": str(len(file_content)),
                "X-Goog-Upload-Header-Content-Type": "text/plain",
            }

            init_response = self.session.post(
                init_url,
                headers=init_headers,
                params={"key": self.api_key}
            )
            init_response.raise_for_status()

            # Get upload URL from response header
            upload_url = init_response.headers.get("x-goog-upload-url")
            if not upload_url:
                raise ValueError("No upload URL returned from initial request")

            logger.info(f"Got upload URL: {upload_url}")

            # Step 1b: Upload file content to the upload URL
            upload_headers = {
                "X-Goog-Upload-Command": "upload, finalize",
                "X-Goog-Upload-Offset": "0",
                "Content-Length": str(len(file_content)),
            }

            upload_response = self.session.post(
                upload_url,
                headers=upload_headers,
                data=file_content
            )
            upload_response.raise_for_status()
            file_result = upload_response.json()

            # Get file name (resource name like "files/abc-123")
            file_name = file_result.get("file", {}).get("name") or file_result.get("name")
            if not file_name:
                raise ValueError(f"No file name returned from upload. Response: {file_result}")

            logger.info(f"File uploaded to Files API: {file_name}")

            # Step 2: Import file into store
            # Ensure store_id has the fileSearchStores/ prefix
            if not store_id.startswith("fileSearchStores/"):
                store_id = f"fileSearchStores/{store_id}"

            logger.info(f"Step 2: Importing file into store {store_id}...")
            import_url = f"{self.BASE_URL}/{store_id}:importFile"
            import_payload = {
                "fileName": file_name,
            }

            # Add metadata if provided
            if metadata:
                # Convert metadata dict to list of key-value objects as per API spec
                # Use stringValue for all metadata values
                custom_metadata = []
                for k, v in metadata.items():
                    custom_metadata.append({
                        "key": str(k),
                        "stringValue": str(v)
                    })
                import_payload["customMetadata"] = custom_metadata

            # Add displayName to metadata instead since importFile doesn't support it as a field
            if display_name:
                if "customMetadata" not in import_payload:
                    import_payload["customMetadata"] = []
                import_payload["customMetadata"].append({
                    "key": "display_name",
                    "stringValue": display_name
                })

            logger.info(f"Import payload: {import_payload}")

            response = self.session.post(
                import_url,
                json=import_payload,
                params={"key": self.api_key},
                headers=self._get_headers()
            )

            if not response.ok:
                logger.error(f"Import failed. Status: {response.status_code}, Response: {response.text}")

            response.raise_for_status()

            result = response.json()

            # Check if it's an operation (async upload)
            if 'name' in result and 'operations/' in result['name']:
                operation_name = result['name']
                logger.info(f"Upload initiated as operation: {operation_name}")

                # Wait for operation to complete
                max_wait = 60
                wait_interval = 2
                elapsed = 0

                while elapsed < max_wait:
                    # Get operation status
                    op_url = f"{self.BASE_URL}/{operation_name}"
                    op_response = self.session.get(op_url, params={"key": self.api_key}, headers=self._get_headers())
                    op_response.raise_for_status()
                    op_result = op_response.json()

                    if op_result.get('done'):
                        if 'error' in op_result:
                            raise Exception(f"Upload failed: {op_result['error']}")

                        # Extract document name from response
                        if 'response' in op_result:
                            file_id = op_result['response'].get('name', operation_name)
                        else:
                            file_id = operation_name

                        logger.info(f"Uploaded file successfully: {file_id}")
                        return file_id

                    time.sleep(wait_interval)
                    elapsed += wait_interval

                raise TimeoutError(f"File upload timed out after {max_wait} seconds")
            else:
                # Synchronous response
                file_id = result.get('name', result.get('document', {}).get('name'))
                logger.info(f"Uploaded file successfully: {file_id}")
                return file_id

        except Exception as e:
            logger.error(f"Failed to upload file: {str(e)}")
            raise

    async def query(
        self,
        store_id: str,
        question: str,
        max_passages: int = 5,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Query the File Search store and return answer with citations.

        Args:
            store_id: Store ID (fileSearchStore resource name)
            question: User's question
            max_passages: Maximum number of passages to retrieve (default: 5)
            model: Optional model override

        Returns:
            Dictionary with answer, citations, and grounding metadata
        """
        try:
            model_to_use = model or self.model

            logger.info(f"Querying store {store_id} with question: {question[:100]}...")

            # Ensure store_id has the fileSearchStores/ prefix
            if not store_id.startswith("fileSearchStores/"):
                store_id = f"fileSearchStores/{store_id}"

            # Generate content with file search tool using REST API
            url = f"{self.BASE_URL}/models/{model_to_use}:generateContent"
            params = {"key": self.api_key}

            payload = {
                "contents": [{"parts": [{"text": question}]}],
                "tools": [{
                    "file_search": {
                        "file_search_store_names": [store_id]
                    }
                }]
            }

            response = self.session.post(url, json=payload, params=params, headers=self._get_headers())
            response.raise_for_status()

            result = response.json()

            # Extract answer text
            answer = ""
            if 'candidates' in result and result['candidates']:
                candidate = result['candidates'][0]
                if 'content' in candidate and 'parts' in candidate['content']:
                    for part in candidate['content']['parts']:
                        if 'text' in part:
                            answer += part['text']

            # Extract grounding metadata and citations
            citations = []
            grounding_metadata = None

            if 'candidates' in result and result['candidates']:
                candidate = result['candidates'][0]
                if 'groundingMetadata' in candidate:
                    grounding_metadata = candidate['groundingMetadata']

                    if 'groundingChunks' in grounding_metadata:
                        for chunk in grounding_metadata['groundingChunks']:
                            citation = {
                                'chunk_id': chunk.get('id'),
                                'content': chunk.get('content'),
                            }
                            if 'retrievedContext' in chunk and chunk['retrievedContext']:
                                retrieved_context = chunk['retrievedContext']
                                citation['file_uri'] = retrieved_context.get('uri')
                                citation['file_title'] = retrieved_context.get('title')
                            citations.append(citation)

            logger.info(f"Query successful. Answer length: {len(answer)}, Citations: {len(citations)}")

            return {
                'answer': answer,
                'citations': citations,
                'grounding_metadata': grounding_metadata,
                'model_used': model_to_use
            }

        except Exception as e:
            logger.error(f"Failed to query File Search store: {str(e)}")
            raise

    async def list_files(self, store_id: str) -> List[Dict[str, Any]]:
        """
        List all files in a File Search store.

        Args:
            store_id: Store ID (fileSearchStore resource name)

        Returns:
            List of file metadata dictionaries
        """
        try:
            logger.info(f"Listing files in store: {store_id}")

            # Ensure store_id has the fileSearchStores/ prefix
            if not store_id.startswith("fileSearchStores/"):
                store_id = f"fileSearchStores/{store_id}"

            url = f"{self.BASE_URL}/{store_id}/documents"
            params = {"key": self.api_key}

            response = self.session.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()

            result = response.json()
            documents = result.get('documents', [])

            files = []
            for doc in documents:
                file_info = {
                    'file_id': doc.get('name'),
                    'display_name': doc.get('displayName'),
                    'create_time': doc.get('createTime'),
                    'update_time': doc.get('updateTime'),
                    'metadata': doc.get('metadata', {}),
                }
                files.append(file_info)

            logger.info(f"Found {len(files)} files in store")
            return files

        except Exception as e:
            logger.error(f"Failed to list files: {str(e)}")
            raise

    async def delete_file(self, file_id: str) -> bool:
        """
        Delete a file from the File Search store.

        Args:
            file_id: File ID (document resource name)

        Returns:
            True if successful
        """
        try:
            logger.info(f"Deleting file: {file_id}")

            url = f"{self.BASE_URL}/{file_id}"
            params = {"key": self.api_key}

            response = self.session.delete(url, params=params, headers=self._get_headers())
            response.raise_for_status()

            logger.info(f"File deleted successfully: {file_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete file: {str(e)}")
            raise

    async def delete_store(self, store_id: str) -> bool:
        """
        Delete a File Search store and all its contents.

        Args:
            store_id: Store ID (fileSearchStore resource name)

        Returns:
            True if successful
        """
        try:
            logger.info(f"Deleting File Search store: {store_id}")

            # Ensure store_id has the fileSearchStores/ prefix
            if not store_id.startswith("fileSearchStores/"):
                store_id = f"fileSearchStores/{store_id}"

            url = f"{self.BASE_URL}/{store_id}"
            params = {"key": self.api_key, "force": "true"}

            response = self.session.delete(url, params=params, headers=self._get_headers())
            response.raise_for_status()

            logger.info(f"Store deleted successfully: {store_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete store: {str(e)}")
            raise

    async def get_store_info(self, store_id: str) -> Dict[str, Any]:
        """
        Get information about a File Search store.

        Args:
            store_id: Store ID (fileSearchStore resource name)

        Returns:
            Store information dictionary
        """
        try:
            logger.info(f"Getting store info: {store_id}")

            # Ensure store_id has the fileSearchStores/ prefix
            if not store_id.startswith("fileSearchStores/"):
                store_id = f"fileSearchStores/{store_id}"

            url = f"{self.BASE_URL}/{store_id}"
            params = {"key": self.api_key}

            response = self.session.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()

            result = response.json()

            return {
                'store_id': result.get('name'),
                'display_name': result.get('displayName'),
                'create_time': result.get('createTime'),
                'update_time': result.get('updateTime'),
            }

        except Exception as e:
            logger.error(f"Failed to get store info: {str(e)}")
            raise


# Singleton instance
_gemini_service: Optional[GeminiFileSearchService] = None


def get_gemini_service() -> GeminiFileSearchService:
    """
    Get or create the singleton Gemini File Search service instance.

    Returns:
        GeminiFileSearchService instance
    """
    global _gemini_service

    if _gemini_service is None:
        from app.config import settings

        if not settings.gemini_api_key:
            raise ValueError("gemini_api_key not configured")

        _gemini_service = GeminiFileSearchService(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model
        )

    return _gemini_service
