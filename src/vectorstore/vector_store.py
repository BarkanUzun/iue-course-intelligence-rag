"""
Vector store implementations using FAISS and ChromaDB
"""
import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from abc import ABC, abstractmethod

import numpy as np

from src.models.course import CourseChunk, CourseMetadata
from src.utils.logger import get_logger

logger = get_logger(__name__)


class BaseVectorStore(ABC):
    """Base class for vector stores"""
    
    @abstractmethod
    def add_chunks(self, chunks: List[CourseChunk], embeddings: List[List[float]]):
        """Add chunks with embeddings to the store"""
        pass
    
    @abstractmethod
    def search(self, query_embedding: List[float], top_k: int = 10, 
               filters: Optional[Dict[str, Any]] = None) -> List[Tuple[CourseChunk, float]]:
        """Search for similar chunks"""
        pass
    
    @abstractmethod
    def save(self, path: str):
        """Save vector store to disk"""
        pass
    
    @abstractmethod
    def load(self, path: str):
        """Load vector store from disk"""
        pass


class FAISSVectorStore(BaseVectorStore):
    """FAISS-based vector store"""
    
    def __init__(self, dimension: int):
        """
        Initialize FAISS vector store
        
        Args:
            dimension: Embedding dimension
        """
        try:
            import faiss
        except ImportError:
            raise ImportError("Please install faiss: pip install faiss-cpu")
        
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(dimension)  # L2 distance
        self.chunks: List[CourseChunk] = []
        self.embeddings: List[List[float]] = []
        
        logger.info(f"Initialized FAISS vector store with dimension {dimension}")
    
    def add_chunks(self, chunks: List[CourseChunk], embeddings: List[List[float]]):
        """
        Add chunks with embeddings to the store
        
        Args:
            chunks: List of CourseChunk objects
            embeddings: List of embedding vectors
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to FAISS index
        self.index.add(embeddings_array)
        
        # Store chunks and embeddings
        self.chunks.extend(chunks)
        self.embeddings.extend(embeddings)
        
        logger.info(f"Added {len(chunks)} chunks to FAISS index. Total: {len(self.chunks)}")
    
    def search(self, query_embedding: List[float], top_k: int = 10,
               filters: Optional[Dict[str, Any]] = None) -> List[Tuple[CourseChunk, float]]:
        """
        Search for similar chunks
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filters: Metadata filters (e.g., {"department": "Software Engineering"})
        
        Returns:
            List of (CourseChunk, similarity_score) tuples
        """
        if not self.chunks:
            logger.warning("Vector store is empty")
            return []
        
        # Convert to numpy array
        query_array = np.array([query_embedding], dtype=np.float32)
        
        # Search in FAISS
        # Get more results if we need to filter
        search_k = top_k * 5 if filters else top_k
        distances, indices = self.index.search(query_array, min(search_k, len(self.chunks)))
        
        # Collect results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < len(self.chunks):
                chunk = self.chunks[idx]
                
                # Apply filters
                if filters:
                    if not self._matches_filters(chunk, filters):
                        continue
                
                # Convert L2 distance to similarity score (inverse)
                similarity = 1 / (1 + dist)
                results.append((chunk, float(similarity)))
                
                if len(results) >= top_k:
                    break
        
        logger.info(f"Found {len(results)} matching chunks")
        return results
    
    def _matches_filters(self, chunk: CourseChunk, filters: Dict[str, Any]) -> bool:
        """
        Check if chunk matches metadata filters
        
        Args:
            chunk: CourseChunk object
            filters: Filter dictionary
        
        Returns:
            True if matches all filters
        """
        for key, value in filters.items():
            chunk_value = getattr(chunk.metadata, key, None)
            if chunk_value != value:
                return False
        return True
    
    def save(self, path: str):
        """
        Save vector store to disk
        
        Args:
            path: Directory path to save to
        """
        import faiss
        
        path_obj = Path(path)
        path_obj.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        index_path = path_obj / "faiss.index"
        faiss.write_index(self.index, str(index_path))
        
        # Save chunks
        chunks_path = path_obj / "chunks.pkl"
        with open(chunks_path, 'wb') as f:
            pickle.dump(self.chunks, f)
        
        # Save metadata
        metadata_path = path_obj / "metadata.json"
        metadata = {
            "dimension": self.dimension,
            "num_chunks": len(self.chunks)
        }
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f)
        
        logger.info(f"Saved FAISS vector store to {path}")
    
    def load(self, path: str):
        """
        Load vector store from disk
        
        Args:
            path: Directory path to load from
        """
        import faiss
        
        path_obj = Path(path)
        
        # Load FAISS index
        index_path = path_obj / "faiss.index"
        if not index_path.exists():
            raise FileNotFoundError(f"FAISS index not found at {index_path}")
        self.index = faiss.read_index(str(index_path))
        
        # Load chunks
        chunks_path = path_obj / "chunks.pkl"
        with open(chunks_path, 'rb') as f:
            self.chunks = pickle.load(f)
        
        logger.info(f"Loaded FAISS vector store from {path}: {len(self.chunks)} chunks")


class ChromaDBVectorStore(BaseVectorStore):
    """ChromaDB-based vector store"""
    
    def __init__(self, collection_name: str = "iue_courses", persist_directory: str = "./data/chromadb"):
        """
        Initialize ChromaDB vector store
        
        Args:
            collection_name: Name of the collection
            persist_directory: Directory to persist data
        """
        try:
            import chromadb
        except ImportError:
            raise ImportError("Please install chromadb: pip install chromadb")
        
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        
        # Initialize client
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "IUE Engineering course data"}
        )
        
        logger.info(f"Initialized ChromaDB vector store: {collection_name}")
    
    def add_chunks(self, chunks: List[CourseChunk], embeddings: List[List[float]]):
        """
        Add chunks with embeddings to ChromaDB
        
        Args:
            chunks: List of CourseChunk objects
            embeddings: List of embedding vectors
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")
        
        # Prepare data for ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = [chunk.metadata.model_dump() for chunk in chunks]
        
        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        
        logger.info(f"Added {len(chunks)} chunks to ChromaDB")
    
    def search(self, query_embedding: List[float], top_k: int = 10,
               filters: Optional[Dict[str, Any]] = None) -> List[Tuple[CourseChunk, float]]:
        """
        Search for similar chunks in ChromaDB
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filters: Metadata filters
        
        Returns:
            List of (CourseChunk, similarity_score) tuples
        """
        # Build where clause for filters
        where = filters if filters else None
        
        # Query collection
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where
        )
        
        # Convert to CourseChunk objects
        chunks_with_scores = []
        
        if results['ids'] and results['ids'][0]:
            for i, chunk_id in enumerate(results['ids'][0]):
                # Reconstruct CourseChunk
                metadata = CourseMetadata(**results['metadatas'][0][i])
                chunk = CourseChunk(
                    chunk_id=chunk_id,
                    content=results['documents'][0][i],
                    metadata=metadata,
                    chunk_type="",  # Not stored separately
                    source_url=None
                )
                
                # ChromaDB returns distances, convert to similarity
                distance = results['distances'][0][i] if 'distances' in results else 0
                similarity = 1 / (1 + distance)
                
                chunks_with_scores.append((chunk, float(similarity)))
        
        logger.info(f"Found {len(chunks_with_scores)} matching chunks")
        return chunks_with_scores
    
    def save(self, path: str):
        """ChromaDB auto-persists, so this is a no-op"""
        logger.info("ChromaDB auto-persists data")
    
    def load(self, path: str):
        """ChromaDB auto-loads, so this is a no-op"""
        logger.info("ChromaDB auto-loads data")


def get_vector_store(store_type: str = "faiss", **kwargs) -> BaseVectorStore:
    """
    Factory function to get vector store
    
    Args:
        store_type: "faiss" or "chromadb"
        **kwargs: Additional arguments for vector store
    
    Returns:
        Vector store instance
    """
    if store_type.lower() == "faiss":
        if "dimension" not in kwargs:
            raise ValueError("FAISS requires 'dimension' parameter")
        return FAISSVectorStore(**kwargs)
    elif store_type.lower() == "chromadb":
        return ChromaDBVectorStore(**kwargs)
    else:
        raise ValueError(f"Unknown store type: {store_type}")
