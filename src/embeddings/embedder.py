"""
Embedding generation using OpenAI or Sentence Transformers
"""
from typing import List, Union, Optional
from abc import ABC, abstractmethod
import numpy as np

from src.utils.logger import get_logger

logger = get_logger(__name__)


class BaseEmbedder(ABC):
    """Base class for embedding models"""
    
    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text"""
        pass
    
    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts"""
        pass
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Get embedding dimension"""
        pass


class OpenAIEmbedder(BaseEmbedder):
    """OpenAI embeddings"""
    
    def __init__(self, model: str = "text-embedding-3-small", api_key: Optional[str] = None):
        """
        Initialize OpenAI embedder
        
        Args:
            model: OpenAI model name
            api_key: OpenAI API key (optional, will use env var)
        """
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("Please install openai: pip install openai")
        
        self.model = model
        self.client = OpenAI(api_key=api_key)
        
        # Set dimension based on model
        self._dimension = 1536 if "3-small" in model else 3072
        
        logger.info(f"Initialized OpenAI embedder with model: {model}")
    
    def embed_text(self, text: str) -> List[float]:
        """
        Embed a single text
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return [0.0] * self._dimension
        
        try:
            response = self.client.embeddings.create(
                input=text,
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error embedding text: {e}")
            return [0.0] * self._dimension
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Embed multiple texts (batch processing)
        
        Args:
            texts: List of input texts
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Filter empty texts
        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            return [[0.0] * self._dimension] * len(texts)
        
        try:
            response = self.client.embeddings.create(
                input=valid_texts,
                model=self.model
            )
            embeddings = [item.embedding for item in response.data]
            logger.info(f"Embedded {len(embeddings)} texts")
            return embeddings
        except Exception as e:
            logger.error(f"Error embedding texts: {e}")
            return [[0.0] * self._dimension] * len(texts)
    
    @property
    def dimension(self) -> int:
        """Get embedding dimension"""
        return self._dimension


class SentenceTransformerEmbedder(BaseEmbedder):
    """Sentence Transformers embeddings (local)"""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize Sentence Transformer embedder
        
        Args:
            model_name: HuggingFace model name
        """
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ImportError("Please install sentence-transformers: pip install sentence-transformers")
        
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self._dimension = self.model.get_sentence_embedding_dimension()
        
        logger.info(f"Initialized SentenceTransformer embedder: {model_name}")
    
    def embed_text(self, text: str) -> List[float]:
        """
        Embed a single text
        
        Args:
            text: Input text
        
        Returns:
            Embedding vector
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return [0.0] * self._dimension
        
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error embedding text: {e}")
            return [0.0] * self._dimension
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Embed multiple texts (batch processing)
        
        Args:
            texts: List of input texts
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Filter empty texts
        valid_texts = [t if t and t.strip() else " " for t in texts]
        
        try:
            embeddings = self.model.encode(valid_texts, convert_to_numpy=True, show_progress_bar=True)
            logger.info(f"Embedded {len(embeddings)} texts")
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Error embedding texts: {e}")
            return [[0.0] * self._dimension] * len(texts)
    
    @property
    def dimension(self) -> int:
        """Get embedding dimension"""
        return self._dimension


def get_embedder(model_type: str = "openai", **kwargs) -> BaseEmbedder:
    """
    Factory function to get embedder
    
    Args:
        model_type: "openai" or "sentence-transformer"
        **kwargs: Additional arguments for embedder
    
    Returns:
        Embedder instance
    """
    if model_type.lower() == "openai":
        return OpenAIEmbedder(**kwargs)
    elif model_type.lower() in ["sentence-transformer", "sbert"]:
        return SentenceTransformerEmbedder(**kwargs)
    else:
        raise ValueError(f"Unknown model type: {model_type}")
