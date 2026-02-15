"""
RAG Pipeline with hallucination prevention
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from src.models.course import CourseChunk, QueryResult
from src.embeddings.embedder import BaseEmbedder, get_embedder
from src.vectorstore.vector_store import BaseVectorStore, get_vector_store
from src.utils.logger import get_logger
from src.utils.answer_log import append_answer_log
from config.settings import (
    TOP_K_RESULTS,
    LLM_MODEL,
    LLM_TEMPERATURE,
    MAX_TOKENS,
    OPENAI_API_KEY,
    EMBEDDING_MODEL,
    VECTOR_STORE_TYPE,
    VECTOR_STORE_PATH
)

logger = get_logger(__name__)


class RAGPipeline:
    """Retrieval-Augmented Generation pipeline"""
    
    def __init__(self):
        """Initialize RAG pipeline"""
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
            self.vector_store.load(VECTOR_STORE_PATH)
        else:
            self.vector_store = get_vector_store("chromadb", persist_directory=VECTOR_STORE_PATH)
        
        # Initialize LLM
        logger.info("Initializing LLM...")
        # Check if using Ollama (local) or OpenAI
        if LLM_MODEL.startswith(("llama", "mistral", "phi", "qwen", "gemma")):
            # Using Ollama for local LLM
            try:
                import requests
                self.llm_client_type = "ollama"
                self.ollama_base_url = "http://localhost:11434"
                # Test connection
                requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
                logger.info(f"Using Ollama with model: {LLM_MODEL}")
            except Exception as e:
                raise RuntimeError(f"Ollama not running. Start it with: brew services start ollama. Error: {e}")
        else:
            # Using OpenAI API
            try:
                from openai import OpenAI
                self.llm_client = OpenAI(api_key=OPENAI_API_KEY)
                self.llm_client_type = "openai"
                logger.info(f"Using OpenAI with model: {LLM_MODEL}")
            except ImportError:
                raise ImportError("Please install openai: pip install openai")
        
        logger.info("RAG Pipeline initialized successfully")
    
    def retrieve(self, query: str, top_k: int = TOP_K_RESULTS, 
                 filters: Optional[Dict[str, Any]] = None) -> List[Tuple[CourseChunk, float]]:
        """
        Retrieve relevant course chunks
        
        Args:
            query: User query
            top_k: Number of results to retrieve
            filters: Metadata filters (e.g., {"department": "Software Engineering"})
        
        Returns:
            List of (CourseChunk, similarity_score) tuples
        """
        logger.info(f"Retrieving chunks for query: {query[:100]}...")
        
        # Generate query embedding
        query_embedding = self.embedder.embed_text(query)
        
        # Search vector store
        results = self.vector_store.search(query_embedding, top_k=top_k, filters=filters)
        
        logger.info(f"Retrieved {len(results)} chunks")
        return results
    
    def build_context(self, chunks: List[Tuple[CourseChunk, float]]) -> str:
        """
        Build context string from retrieved chunks
        
        Args:
            chunks: List of (CourseChunk, similarity_score) tuples
        
        Returns:
            Context string for LLM
        """
        if not chunks:
            return "No relevant course information found."
        
        context_parts = []
        
        for i, (chunk, score) in enumerate(chunks):
            context_parts.append(
                f"[Source {i+1}] "
                f"Department: {chunk.metadata.department} | "
                f"Course: {chunk.metadata.course_code} - {chunk.metadata.course_name}\n"
                f"Content: {chunk.content}\n"
            )
        
        return "\n---\n".join(context_parts)
    
    def create_prompt(self, query: str, context: str) -> str:
        """
        Create prompt for LLM with hallucination prevention instructions
        
        Args:
            query: User query
            context: Retrieved context
        
        Returns:
            Formatted prompt
        """
        prompt = f"""You are an academic course information assistant for Izmir University of Economics (IUE) Faculty of Engineering.

Your task is to answer questions about courses ONLY using the provided official curriculum data.

CRITICAL RULES:
1. Answer ONLY based on the provided context
2. If information is not in the context, say "This information is not available in the official curriculum data"
3. NEVER fabricate course names, codes, or content
4. For trap/false questions (e.g., "Does department X have a course on Y" when it doesn't), answer NO explicitly
5. Be precise with course codes and department names
6. Structure your answers clearly using lists, tables, or sections when appropriate
7. Always cite sources by referencing [Source N] numbers

DEPARTMENTS (only these exist):
- Software Engineering
- Computer Engineering  
- Electrical & Electronics Engineering
- Industrial Engineering

CONTEXT FROM OFFICIAL CURRICULUM:
{context}

USER QUESTION:
{query}

ANSWER:
"""
        return prompt
    
    def generate_answer(self, query: str, context: str) -> str:
        """
        Generate answer using LLM
        
        Args:
            query: User query
            context: Retrieved context
        
        Returns:
            Generated answer
        """
        prompt = self.create_prompt(query, context)
        
        try:
            if self.llm_client_type == "ollama":
                # Use Ollama API
                import requests
                
                system_msg = "You are a precise, academic course information assistant. You NEVER fabricate information and always stay grounded in provided data."
                full_prompt = f"<|system|>\n{system_msg}\n<|user|>\n{prompt}\n<|assistant|>\n"
                
                response = requests.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={
                        "model": LLM_MODEL,
                        "prompt": full_prompt,
                        "stream": False,
                        "options": {
                            "temperature": LLM_TEMPERATURE,
                            "num_predict": MAX_TOKENS
                        }
                    },
                    timeout=120
                )
                response.raise_for_status()
                answer = response.json()["response"]
                logger.info("Generated answer successfully with Ollama")
                return answer
            else:
                # Use OpenAI API
                response = self.llm_client.chat.completions.create(
                    model=LLM_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a precise, academic course information assistant. "
                                     "You NEVER fabricate information and always stay grounded in provided data."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=LLM_TEMPERATURE,
                    max_tokens=MAX_TOKENS
                )
                
                answer = response.choices[0].message.content
                logger.info("Generated answer successfully with OpenAI")
                return answer
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}", exc_info=True)
            return "Error: Could not generate answer. Please try again."
    
    def check_groundedness(self, answer: str, chunks: List[Tuple[CourseChunk, float]]) -> bool:
        """
        Check if answer is grounded in retrieved chunks
        
        Args:
            answer: Generated answer
            chunks: Retrieved chunks
        
        Returns:
            True if grounded, False otherwise
        """
        # Simple heuristic: check if answer contains "not available" or "not found"
        negative_indicators = [
            "not available",
            "not found",
            "no information",
            "cannot find",
            "does not exist"
        ]
        
        answer_lower = answer.lower()
        
        # If answer explicitly says info not available and we have few/no chunks, likely grounded
        if any(indicator in answer_lower for indicator in negative_indicators):
            if len(chunks) < 3:
                return True
        
        # If we have chunks and answer references sources, likely grounded
        if chunks and "[source" in answer_lower:
            return True
        
        # If we have chunks and answer is substantial, assume grounded
        # (More sophisticated checking would use NLI models)
        if len(chunks) >= 3 and len(answer) > 100:
            return True
        
        return False
    
    def query(self, user_query: str, department_filter: Optional[str] = None,
              top_k: int = TOP_K_RESULTS) -> QueryResult:
        """
        Process a user query end-to-end
        
        Args:
            user_query: User's question
            department_filter: Optional department filter
            top_k: Number of chunks to retrieve
        
        Returns:
            QueryResult object
        """
        logger.info(f"Processing query: {user_query}")
        
        # Build filters
        filters = {}
        if department_filter:
            filters["department"] = department_filter
        
        # Retrieve relevant chunks
        chunks = self.retrieve(user_query, top_k=top_k, filters=filters if filters else None)
        
        # Build context
        context = self.build_context(chunks)
        
        # Generate answer
        answer = self.generate_answer(user_query, context)
        
        # Check groundedness
        is_grounded = self.check_groundedness(answer, chunks)
        
        # Extract sources
        sources = [
            f"{chunk.metadata.course_code} - {chunk.metadata.course_name} ({chunk.metadata.department})"
            for chunk, _ in chunks[:5]  # Top 5 sources
        ]
        
        # Create result
        result = QueryResult(
            query=user_query,
            answer=answer,
            retrieved_chunks=[chunk for chunk, _ in chunks],
            sources=sources,
            is_grounded=is_grounded
        )

        # Persist Q&A transcript for the UI/CLI (best-effort)
        try:
            append_answer_log(
                query=user_query,
                answer=answer,
                sources=sources,
                is_grounded=is_grounded,
                department_filter=department_filter,
                top_k=top_k,
                retrieved_chunks_count=len(chunks),
            )
        except Exception as e:
            logger.warning(f"Could not write answer log: {e}")
        
        logger.info("Query processed successfully")
        return result
    
    def query_cross_department(self, user_query: str, top_k: int = TOP_K_RESULTS) -> Dict[str, QueryResult]:
        """
        Query across all departments and provide department-wise breakdown
        
        Args:
            user_query: User's question
            top_k: Number of chunks to retrieve per department
        
        Returns:
            Dictionary of department -> QueryResult
        """
        from config.settings import DEPARTMENTS
        
        logger.info(f"Processing cross-department query: {user_query}")
        
        results = {}
        
        for dept in DEPARTMENTS:
            logger.info(f"Querying {dept}...")
            result = self.query(user_query, department_filter=dept, top_k=top_k)
            results[dept] = result
        
        return results
    
    def count_courses(self, topic: str, department: Optional[str] = None) -> Dict[str, int]:
        """
        Count courses related to a topic
        
        Args:
            topic: Topic to search for
            department: Optional department filter
        
        Returns:
            Dictionary with count and course codes
        """
        filters = {"department": department} if department else None
        
        # Retrieve relevant chunks
        chunks = self.retrieve(topic, top_k=50, filters=filters)
        
        # Extract unique course codes
        unique_courses = set()
        for chunk, _ in chunks:
            unique_courses.add(chunk.metadata.course_code)
        
        return {
            "count": len(unique_courses),
            "courses": sorted(list(unique_courses))
        }
