"""
Web Scraping Service
Extracts content from URLs for SOP creation
"""
import requests
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
from fastapi import HTTPException, status
import re
from urllib.parse import urlparse


class ScrapingService:
    """Service for scraping web content"""

    @staticmethod
    def scrape_url(url: str, timeout: int = 30) -> Dict[str, Any]:
        """
        Scrape content from URL

        Args:
            url: URL to scrape
            timeout: Request timeout in seconds

        Returns:
            Dictionary with scraped content and metadata

        Raises:
            HTTPException: If scraping fails
        """
        try:
            # Validate URL
            ScrapingService._validate_url(url)

            # Make request with headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            }

            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract metadata
            metadata = ScrapingService._extract_metadata(soup, url)

            # Extract main content
            content = ScrapingService._extract_content(soup)

            # Clean up content
            content = ScrapingService._clean_text(content)

            # Calculate word count
            word_count = len(content.split())

            return {
                'text': content,
                'metadata': {
                    **metadata,
                    'word_count': word_count,
                    'url': url,
                },
            }

        except requests.Timeout:
            raise HTTPException(
                status_code=status.HTTP_408_REQUEST_TIMEOUT,
                detail=f"Request timeout while accessing: {url}",
            )
        except requests.RequestException as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to access URL: {str(e)}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to scrape content: {str(e)}",
            )

    @staticmethod
    def _extract_metadata(soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract metadata from HTML"""
        metadata = {}

        # Extract title
        if soup.title:
            metadata['title'] = soup.title.string.strip()

        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            metadata['description'] = meta_desc['content'].strip()

        # Extract meta author
        meta_author = soup.find('meta', attrs={'name': 'author'})
        if meta_author and meta_author.get('content'):
            metadata['author'] = meta_author['content'].strip()

        # Extract published date
        for date_meta in ['article:published_time', 'published_time', 'date']:
            meta_date = soup.find('meta', attrs={'property': date_meta}) or \
                       soup.find('meta', attrs={'name': date_meta})
            if meta_date and meta_date.get('content'):
                metadata['published_date'] = meta_date['content'].strip()
                break

        # Extract Open Graph data
        og_title = soup.find('meta', attrs={'property': 'og:title'})
        if og_title and og_title.get('content') and 'title' not in metadata:
            metadata['title'] = og_title['content'].strip()

        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc and og_desc.get('content') and 'description' not in metadata:
            metadata['description'] = og_desc['content'].strip()

        return metadata

    @staticmethod
    def _extract_content(soup: BeautifulSoup) -> str:
        """Extract main content from HTML"""
        # Remove unwanted elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            tag.decompose()

        # Try to find main content area
        main_content = soup.find('main') or \
                      soup.find('article') or \
                      soup.find('div', class_=re.compile('content|main|article|post', re.I))

        if main_content:
            content_element = main_content
        else:
            content_element = soup.find('body') or soup

        # Extract text from paragraphs and headings
        text_parts = []

        for element in content_element.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li', 'td']):
            text = element.get_text(strip=True)
            if text and len(text) > 10:  # Filter out very short snippets
                # Add markdown-style headings
                if element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                    level = int(element.name[1])
                    text = '#' * level + ' ' + text
                text_parts.append(text)

        return '\n\n'.join(text_parts)

    @staticmethod
    def _clean_text(text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove excessive newlines (keep max 2)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Remove leading/trailing whitespace
        text = text.strip()

        return text

    @staticmethod
    def _validate_url(url: str) -> None:
        """
        Validate URL before scraping

        Args:
            url: URL to validate

        Raises:
            HTTPException: If URL is invalid
        """
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("Invalid URL format")

            # Only allow http and https
            if result.scheme not in ['http', 'https']:
                raise ValueError("Only HTTP and HTTPS protocols are supported")

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid URL: {str(e)}",
            )


# Singleton instance
scraping_service = ScrapingService()
