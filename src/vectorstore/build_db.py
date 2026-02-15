"""
Build vector database from processed chunks
"""
import json
from pathlib import Path
from typing import List
from tqdm import tqdm

from src.models.course import CourseChunk
from src.embeddings.embedder import get_embedder
from src.vectorstore.vector_store import get_vector_store
from src.utils.logger import get_logger, setup_logger
from config.settings import (
    PROCESSED_DATA_PATH, 
    VECTOR_STORE_PATH, 
    VECTOR_STORE_TYPE,
    EMBEDDING_MODEL,
    OPENAI_API_KEY
)

logger = get_logger(__name__)


class VectorDatabaseBuilder:
    """Builds vector database from processed chunks"""
    
    def __init__(self):
        self.processed_data_dir = Path(PROCESSED_DATA_PATH)
        self.vector_store_path = VECTOR_STORE_PATH
        
        # Initialize embedder
        logger.info("Initializing embedder...")
        if "text-embedding" in EMBEDDING_MODEL:
            self.embedder = get_embedder("openai", model=EMBEDDING_MODEL, api_key=OPENAI_API_KEY)
        else:
            self.embedder = get_embedder("sentence-transformer", model_name=EMBEDDING_MODEL)
        
        # Initialize vector store
        logger.info("Initializing vector store...")
        if VECTOR_STORE_TYPE == "faiss":
            self.vector_store = get_vector_store("faiss", dimension=self.embedder.dimension)
        else:
            self.vector_store = get_vector_store("chromadb", persist_directory=self.vector_store_path)
    
    def load_chunks(self) -> List[CourseChunk]:
        """
        Load all processed chunks
        
        Returns:
            List of CourseChunk objects
        """
        chunks_file = self.processed_data_dir / "chunks_all.json"
        
        if not chunks_file.exists():
            raise FileNotFoundError(f"Processed chunks not found at {chunks_file}")
        
        logger.info(f"Loading chunks from {chunks_file}")
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)
        
        chunks = [CourseChunk(**chunk_dict) for chunk_dict in chunks_data]
        logger.info(f"Loaded {len(chunks)} chunks")
        
        return chunks
    
    def embed_chunks(self, chunks: List[CourseChunk], batch_size: int = 100) -> List[List[float]]:
        """
        Generate embeddings for all chunks
        
        Args:
            chunks: List of CourseChunk objects
            batch_size: Batch size for embedding
        
        Returns:
            List of embedding vectors
        """
        logger.info(f"Generating embeddings for {len(chunks)} chunks...")
        
        all_embeddings = []
        
        # Process in batches
        for i in tqdm(range(0, len(chunks), batch_size), desc="Embedding chunks"):
            batch = chunks[i:i + batch_size]
            texts = [chunk.content for chunk in batch]
            
            batch_embeddings = self.embedder.embed_texts(texts)
            all_embeddings.extend(batch_embeddings)
        
        logger.info(f"Generated {len(all_embeddings)} embeddings")
        return all_embeddings
    
    def build(self):
        """Build vector database"""
        logger.info("="*50)
        logger.info("Building Vector Database")
        logger.info("="*50)
        
        # Load chunks
        chunks = self.load_chunks()
        
        # Generate embeddings
        embeddings = self.embed_chunks(chunks)
        
        # Add to vector store
        logger.info("Adding chunks to vector store...")
        self.vector_store.add_chunks(chunks, embeddings)
        
        # Save vector store
        logger.info(f"Saving vector store to {self.vector_store_path}")
        self.vector_store.save(self.vector_store_path)
        
        logger.info("="*50)
        logger.info("Vector database built successfully!")
        logger.info("="*50)


def main():
    """Main entry point"""
    setup_logger("INFO")
    logger.info("IUE Vector Database Builder")
    
    builder = VectorDatabaseBuilder()
    builder.build()


if __name__ == "__main__":
    main()
