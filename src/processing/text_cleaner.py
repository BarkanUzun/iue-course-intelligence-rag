"""
Text cleaning and normalization utilities
"""
import re
from typing import List
from bs4 import BeautifulSoup


class TextCleaner:
    """Cleans and normalizes course text content"""
    
    @staticmethod
    def clean_html(html_text: str) -> str:
        """
        Remove HTML tags and clean text
        
        Args:
            html_text: Raw HTML text
        
        Returns:
            Clean text
        """
        if not html_text:
            return ""
        
        # Parse HTML
        soup = BeautifulSoup(html_text, 'html.parser')
        
        # Remove script and style elements
        for script in soup(['script', 'style', 'meta', 'link']):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        
        # Clean up
        text = TextCleaner.normalize_whitespace(text)
        
        return text
    
    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """
        Normalize whitespace in text
        
        Args:
            text: Input text
        
        Returns:
            Text with normalized whitespace
        """
        if not text:
            return ""
        
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Replace multiple newlines with single newline
        text = re.sub(r'\n+', '\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
    
    @staticmethod
    def remove_special_characters(text: str, keep_punctuation: bool = True) -> str:
        """
        Remove special characters from text
        
        Args:
            text: Input text
            keep_punctuation: Whether to keep basic punctuation
        
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        if keep_punctuation:
            # Keep alphanumeric, spaces, and basic punctuation
            text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
        else:
            # Keep only alphanumeric and spaces
            text = re.sub(r'[^\w\s]', '', text)
        
        return TextCleaner.normalize_whitespace(text)
    
    @staticmethod
    def normalize_course_code(course_code: str) -> str:
        """
        Normalize course code format
        
        Args:
            course_code: Course code (e.g., "se420", "SE 420")
        
        Returns:
            Normalized code (e.g., "SE420")
        """
        if not course_code:
            return ""
        
        # Remove spaces and convert to uppercase
        code = course_code.strip().upper().replace(' ', '')
        
        # Ensure format: 2 letters + 3-4 digits
        match = re.match(r'([A-Z]{2})(\d{3,4})', code)
        if match:
            return match.group(0)
        
        return code
    
    @staticmethod
    def clean_course_name(name: str) -> str:
        """
        Clean and normalize course name
        
        Args:
            name: Course name
        
        Returns:
            Cleaned name
        """
        if not name:
            return ""
        
        # Remove course code if present at start
        name = re.sub(r'^[A-Z]{2}\d{3,4}\s*-?\s*', '', name)
        
        # Normalize whitespace
        name = TextCleaner.normalize_whitespace(name)
        
        # Title case
        name = name.title()
        
        return name
    
    @staticmethod
    def split_into_sentences(text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Input text
        
        Returns:
            List of sentences
        """
        if not text:
            return []
        
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        
        # Clean and filter
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
    
    @staticmethod
    def clean_description(description: str) -> str:
        """
        Clean course description text
        
        Args:
            description: Raw description
        
        Returns:
            Cleaned description
        """
        if not description:
            return ""
        
        # Only clean HTML if it contains HTML tags
        if '<' in description and '>' in description:
            text = TextCleaner.clean_html(description)
        else:
            text = description
        
        # Remove common noise patterns
        noise_patterns = [
            r'^\s*description\s*:?\s*',
            r'^\s*course\s*description\s*:?\s*',
        ]
        
        for pattern in noise_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Normalize
        text = TextCleaner.normalize_whitespace(text)
        
        return text
