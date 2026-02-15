"""
Unit tests for IUE RAG System components
"""
import pytest
from unittest.mock import Mock, patch

from src.processing.text_cleaner import TextCleaner
from src.processing.chunker import TextChunker
from src.models.course import CourseMetadata, Course, CourseChunk


class TestTextCleaner:
    """Tests for TextCleaner"""
    
    def test_clean_html(self):
        html = "<p>This is a <b>test</b></p><script>alert('hi')</script>"
        cleaned = TextCleaner.clean_html(html)
        assert "test" in cleaned
        assert "<p>" not in cleaned
        assert "script" not in cleaned
    
    def test_normalize_whitespace(self):
        text = "This   has    multiple   spaces\n\n\nand newlines"
        normalized = TextCleaner.normalize_whitespace(text)
        assert "  " not in normalized
        assert "\n\n" not in normalized
    
    def test_normalize_course_code(self):
        assert TextCleaner.normalize_course_code("se420") == "SE420"
        assert TextCleaner.normalize_course_code("SE 420") == "SE420"
        assert TextCleaner.normalize_course_code("SE420") == "SE420"
    
    def test_clean_course_name(self):
        name = "SE420 - Machine Learning"
        cleaned = TextCleaner.clean_course_name(name)
        assert "SE420" not in cleaned
        assert "Machine Learning" in cleaned


class TestTextChunker:
    """Tests for TextChunker"""
    
    def test_chunk_by_characters(self):
        chunker = TextChunker(chunk_size=100, chunk_overlap=20)
        text = "A" * 250
        chunks = chunker.chunk_by_characters(text)
        assert len(chunks) > 1
        assert all(len(chunk.text) <= 120 for chunk in chunks)  # Allow some margin
    
    def test_chunk_by_sentences(self):
        chunker = TextChunker()
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = chunker.chunk_by_sentences(text, sentences_per_chunk=2)
        assert len(chunks) >= 2
    
    def test_chunk_course_content(self):
        chunker = TextChunker()
        description = "This is a course about machine learning. " * 20
        objectives = ["Learn ML", "Apply algorithms"]
        weekly_topics = ["Week 1: Intro", "Week 2: Algorithms"]
        
        chunks = chunker.chunk_course_content(description, objectives, weekly_topics)
        
        assert len(chunks) > 0
        assert any(chunk['type'] == 'description' for chunk in chunks)
        assert any(chunk['type'] == 'objectives' for chunk in chunks)
        assert any(chunk['type'] == 'weekly_topics' for chunk in chunks)


class TestModels:
    """Tests for data models"""
    
    def test_course_metadata(self):
        metadata = CourseMetadata(
            department="Software Engineering",
            course_code="SE420",
            course_name="Machine Learning",
            semester=6,
            type="Mandatory",
            ects=6
        )
        assert metadata.department == "Software Engineering"
        assert metadata.course_code == "SE420"
    
    def test_course(self):
        metadata = CourseMetadata(
            department="Software Engineering",
            course_code="SE420",
            course_name="Machine Learning",
            type="Mandatory"
        )
        course = Course(
            metadata=metadata,
            course_code="SE420",
            course_name="Machine Learning",
            description="ML course"
        )
        assert course.course_code == "SE420"
        assert course.description == "ML course"
    
    def test_course_chunk(self):
        metadata = CourseMetadata(
            department="Software Engineering",
            course_code="SE420",
            course_name="Machine Learning",
            type="Mandatory"
        )
        chunk = CourseChunk(
            chunk_id="SE420_desc_0",
            content="This course covers ML",
            metadata=metadata,
            chunk_type="description"
        )
        assert chunk.chunk_id == "SE420_desc_0"
        assert chunk.content == "This course covers ML"


class TestEmbeddings:
    """Tests for embedding functionality"""
    
    @patch("openai.OpenAI")
    def test_openai_embedder(self, mock_openai):
        from src.embeddings.embedder import OpenAIEmbedder
        
        # Mock the OpenAI client
        mock_client = Mock()
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1] * 1536)]
        mock_client.embeddings.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        embedder = OpenAIEmbedder()
        embedding = embedder.embed_text("test")
        
        assert len(embedding) == 1536
        assert isinstance(embedding, list)


class TestVectorStore:
    """Tests for vector store"""
    
    def test_faiss_vector_store(self):
        from src.vectorstore.vector_store import FAISSVectorStore
        from src.models.course import CourseChunk, CourseMetadata
        
        store = FAISSVectorStore(dimension=384)
        
        # Create test chunks
        metadata = CourseMetadata(
            department="Software Engineering",
            course_code="SE420",
            course_name="Machine Learning",
            type="Mandatory"
        )
        chunks = [
            CourseChunk(
                chunk_id=f"SE420_test_{i}",
                content=f"Test content {i}",
                metadata=metadata,
                chunk_type="description"
            )
            for i in range(5)
        ]
        embeddings = [[0.1] * 384 for _ in range(5)]
        
        store.add_chunks(chunks, embeddings)
        
        # Test search
        query_embedding = [0.1] * 384
        results = store.search(query_embedding, top_k=3)
        
        assert len(results) <= 3
        assert all(isinstance(chunk, CourseChunk) for chunk, _ in results)


class TestRAGPipeline:
    """Tests for RAG pipeline (integration-style)"""
    
    @pytest.mark.skip(reason="Requires API key and vector store")
    def test_retrieve(self):
        from src.rag.pipeline import RAGPipeline
        
        pipeline = RAGPipeline()
        results = pipeline.retrieve("machine learning", top_k=5)
        
        assert len(results) <= 5
        assert all(isinstance(chunk, CourseChunk) for chunk, _ in results)
    
    def test_build_context(self):
        from src.rag.pipeline import RAGPipeline
        from src.models.course import CourseChunk, CourseMetadata
        
        # build_context does not depend on runtime initialization
        pipeline = RAGPipeline.__new__(RAGPipeline)
        
        metadata = CourseMetadata(
            department="Software Engineering",
            course_code="SE420",
            course_name="Machine Learning",
            type="Mandatory"
        )
        chunk = CourseChunk(
            chunk_id="SE420_test",
            content="Test content",
            metadata=metadata,
            chunk_type="description"
        )
        
        context = pipeline.build_context([(chunk, 0.9)])
        
        assert "Software Engineering" in context
        assert "SE420" in context
        assert "Test content" in context


class TestEvaluation:
    """Tests for evaluation framework"""
    
    def test_ground_truth(self):
        from src.evaluation.evaluator import GroundTruth
        
        gt = GroundTruth(
            query="Test query",
            expected_answer="Test answer",
            relevant_course_codes=["SE420"],
            department="Software Engineering",
            is_trap_question=False
        )
        
        assert gt.query == "Test query"
        assert gt.is_trap_question is False
    
    def test_evaluation_metrics(self):
        from src.evaluation.evaluator import EvaluationMetrics
        
        metrics = EvaluationMetrics(
            retrieval_accuracy=0.85,
            groundedness_score=0.90,
            hallucination_rate=0.05,
            precision_at_k=0.80,
            recall_at_k=0.75
        )
        
        assert metrics.retrieval_accuracy == 0.85
        assert metrics.hallucination_rate == 0.05


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
