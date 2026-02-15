"""
Base scraper class with common functionality
"""
import time
import requests
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup
from abc import ABC, abstractmethod

from config.settings import SCRAPE_DELAY, RETRY_ATTEMPTS
from src.utils.logger import get_logger

logger = get_logger(__name__)


class BaseScraper(ABC):
    """Base class for all scrapers"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def fetch_page(self, url: str, delay: float = SCRAPE_DELAY) -> Optional[BeautifulSoup]:
        """
        Fetch and parse a web page with retry logic
        
        Args:
            url: URL to fetch
            delay: Delay before request (seconds)
        
        Returns:
            BeautifulSoup object or None if failed
        """
        time.sleep(delay)
        
        for attempt in range(RETRY_ATTEMPTS):
            try:
                logger.info(f"Fetching: {url} (attempt {attempt + 1}/{RETRY_ATTEMPTS})")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'lxml')
                logger.info(f"Successfully fetched: {url}")
                return soup
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {e}")
                if attempt < RETRY_ATTEMPTS - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"Failed to fetch {url} after {RETRY_ATTEMPTS} attempts")
                    return None
    
    def safe_extract(self, element, selector: str, attribute: Optional[str] = None, default: str = "") -> str:
        """
        Safely extract text or attribute from element
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
            attribute: Attribute name (if extracting attribute)
            default: Default value if not found
        
        Returns:
            Extracted text or attribute value
        """
        try:
            found = element.select_one(selector)
            if found:
                if attribute:
                    return found.get(attribute, default).strip()
                return found.get_text(strip=True)
            return default
        except Exception as e:
            logger.warning(f"Error extracting with selector '{selector}': {e}")
            return default
    
    def safe_extract_all(self, element, selector: str) -> list:
        """
        Safely extract all matching elements
        
        Args:
            element: BeautifulSoup element
            selector: CSS selector
        
        Returns:
            List of text content from matching elements
        """
        try:
            found = element.select(selector)
            return [item.get_text(strip=True) for item in found if item.get_text(strip=True)]
        except Exception as e:
            logger.warning(f"Error extracting all with selector '{selector}': {e}")
            return []
    
    @abstractmethod
    def scrape(self) -> Dict[str, Any]:
        """
        Main scraping method to be implemented by subclasses
        
        Returns:
            Dictionary containing scraped data
        """
        pass
    
    def close(self):
        """Close the session"""
        self.session.close()
