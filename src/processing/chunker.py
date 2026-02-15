"""
Text chunking utilities for RAG
"""
from typing import List, Optional
from dataclasses import dataclass

from src.processing.text_cleaner import TextCleaner
from config.settings import CHUNK_SIZE, CHUNK_OVERLAP


@dataclass
class Chunk:
    """Represents a text chunk"""
    text: str
    start_char: int
    end_char: int
    chunk_index: int


class TextChunker:
    """Chunks text for embedding and retrieval"""
    
    def __init__(self, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP):
        """
        Initialize chunker
        
        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_cleaner = TextCleaner()
    
    def chunk_by_characters(self, text: str) -> List[Chunk]:
        """
        Chunk text by character count with overlap
        
        Args:
            text: Input text
        
        Returns:
            List of Chunk objects
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        chunk_index = 0
        text_length = len(text)
        max_chunks = max(1, (text_length // max(1, self.chunk_size)) + 10)
        
        while start < text_length:
            # Calculate end position
            end = min(start + self.chunk_size, text_length)
            
            # Try to break at sentence boundary if not at text end
            if end < text_length:
                # Look for sentence end markers within last 100 chars
                search_start = max(start, end - 100)
                last_period = text.rfind('.', search_start, end)
                last_question = text.rfind('?', search_start, end)
                last_exclamation = text.rfind('!', search_start, end)
                
                boundary = max(last_period, last_question, last_exclamation)
                if boundary > start:
                    end = boundary + 1
            
            # Extract chunk
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunks.append(Chunk(
                    text=chunk_text,
                    start_char=start,
                    end_char=end,
                    chunk_index=chunk_index
                ))
                chunk_index += 1

            # If we just emitted the final chunk, we're done. Without this, using
            # overlap can cause `start` to repeat and the loop to never terminate.
            if end >= text_length:
                break

            # Safety guard: prevent runaway chunking if configuration is bad.
            if chunk_index > max_chunks:
                break
            
            # Move start position with overlap
            next_start = end - max(0, self.chunk_overlap)
            # Ensure forward progress
            if next_start <= start:
                next_start = end
            start = next_start
        
        return chunks
    
    def chunk_by_sentences(self, text: str, sentences_per_chunk: int = 5) -> List[Chunk]:
        """
        Chunk text by grouping sentences
        
        Args:
            text: Input text
            sentences_per_chunk: Number of sentences per chunk
        
        Returns:
            List of Chunk objects
        """
        if not text:
            return []
        
        sentences = self.text_cleaner.split_into_sentences(text)
        chunks = []
        chunk_index = 0
        
        for i in range(0, len(sentences), sentences_per_chunk):
            chunk_sentences = sentences[i:i + sentences_per_chunk]
            chunk_text = '. '.join(chunk_sentences)
            
            if chunk_text:
                chunks.append(Chunk(
                    text=chunk_text,
                    start_char=0,  # Approximate
                    end_char=len(chunk_text),
                    chunk_index=chunk_index
                ))
                chunk_index += 1
        
        return chunks
    
    def chunk_course_content(self, 
                            description: Optional[str] = None,
                            objectives: Optional[List[str]] = None,
                            weekly_topics: Optional[List[str]] = None) -> List[dict]:
        """
        Chunk course content into logical sections
        
        Args:
            description: Course description
            objectives: List of objectives
            weekly_topics: List of weekly topics
        
        Returns:
            List of chunk dictionaries with type and content
        """
        chunks = []
        
        # Chunk description
        if description and len(description) > 50:
            if len(description) <= self.chunk_size:
                # Single chunk
                chunks.append({
                    'type': 'description',
                    'content': description,
                    'chunk_index': 0
                })
            else:
                # Multiple chunks
                desc_chunks = self.chunk_by_characters(description)
                for chunk in desc_chunks:
                    chunks.append({
                        'type': 'description',
                        'content': chunk.text,
                        'chunk_index': chunk.chunk_index
                    })
        
        # Chunk objectives (usually short, keep together)
        if objectives:
            objectives_text = "Course Objectives:\n" + "\n".join([f"- {obj}" for obj in objectives])
            chunks.append({
                'type': 'objectives',
                'content': objectives_text,
                'chunk_index': 0
            })
        
        # Chunk weekly topics
        if weekly_topics:
            # Group topics by weeks
            topics_per_chunk = 4
            for i in range(0, len(weekly_topics), topics_per_chunk):
                topic_group = weekly_topics[i:i + topics_per_chunk]
                # Topics are already labeled like "Week X: ..." by the scraper
                topics_text = "Weekly Topics:\n" + "\n".join(topic_group)
                chunks.append({
                    'type': 'weekly_topics',
                    'content': topics_text,
                    'chunk_index': i // topics_per_chunk
                })
        
        return chunks
