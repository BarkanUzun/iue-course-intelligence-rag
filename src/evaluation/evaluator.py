"""
Evaluation framework for RAG system
"""
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import json
from pathlib import Path

from src.rag.pipeline import RAGPipeline
from src.models.course import QueryResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class GroundTruth:
    """Ground truth for evaluation"""
    query: str
    expected_answer: str
    relevant_course_codes: List[str]
    department: Optional[str] = None
    is_trap_question: bool = False  # For hallucination testing


@dataclass
class EvaluationMetrics:
    """Evaluation metrics"""
    retrieval_accuracy: float
    groundedness_score: float
    hallucination_rate: float
    precision_at_k: float
    recall_at_k: float
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "retrieval_accuracy": self.retrieval_accuracy,
            "groundedness_score": self.groundedness_score,
            "hallucination_rate": self.hallucination_rate,
            "precision_at_k": self.precision_at_k,
            "recall_at_k": self.recall_at_k
        }


class RAGEvaluator:
    """Evaluates RAG system performance"""
    
    def __init__(self, pipeline: RAGPipeline):
        """
        Initialize evaluator
        
        Args:
            pipeline: RAG pipeline to evaluate
        """
        self.pipeline = pipeline
    
    def evaluate_retrieval(self, ground_truth: GroundTruth, result: QueryResult, k: int = 10) -> Dict[str, float]:
        """
        Evaluate retrieval quality
        
        Args:
            ground_truth: Ground truth data
            result: Query result
            k: Number of results to consider
        
        Returns:
            Dictionary of metrics
        """
        # Get retrieved course codes
        retrieved_codes = [
            chunk.metadata.course_code 
            for chunk in result.retrieved_chunks[:k]
        ]
        
        # Calculate precision and recall
        relevant_retrieved = set(retrieved_codes) & set(ground_truth.relevant_course_codes)
        
        precision = len(relevant_retrieved) / len(retrieved_codes) if retrieved_codes else 0.0
        recall = len(relevant_retrieved) / len(ground_truth.relevant_course_codes) if ground_truth.relevant_course_codes else 1.0
        
        # F1 score
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "relevant_retrieved": len(relevant_retrieved)
        }
    
    def evaluate_groundedness(self, result: QueryResult) -> float:
        """
        Evaluate if answer is grounded in retrieved chunks
        
        Args:
            result: Query result
        
        Returns:
            Groundedness score (0-1)
        """
        answer_lower = result.answer.lower()
        
        # Check for source citations
        has_citations = "[source" in answer_lower
        
        # Check for course codes mentioned
        mentioned_codes = []
        for chunk in result.retrieved_chunks:
            if chunk.metadata.course_code.lower() in answer_lower:
                mentioned_codes.append(chunk.metadata.course_code)
        
        # Score based on multiple factors
        score = 0.0
        
        # Base score if grounded flag is True
        if result.is_grounded:
            score += 0.4
        
        # Citation score
        if has_citations:
            score += 0.3
        
        # Course mention score
        if mentioned_codes:
            score += 0.3 * min(len(mentioned_codes) / 3, 1.0)
        
        return min(score, 1.0)
    
    def detect_hallucination(self, ground_truth: GroundTruth, result: QueryResult) -> bool:
        """
        Detect if answer contains hallucinated information
        
        Args:
            ground_truth: Ground truth data
            result: Query result
        
        Returns:
            True if hallucination detected, False otherwise
        """
        answer_lower = result.answer.lower()
        
        # For trap questions, check if answer incorrectly affirms
        if ground_truth.is_trap_question:
            # Look for affirmative responses
            affirmative_indicators = [
                "yes",
                "there is",
                "there are",
                "offers",
                "provides",
                "includes"
            ]
            
            # If trap question gets affirmative answer, it's a hallucination
            for indicator in affirmative_indicators:
                if indicator in answer_lower and "not" not in answer_lower.split(indicator)[0][-20:]:
                    return True
            
            return False
        
        # Check if answer mentions courses not in retrieved chunks
        retrieved_codes = set(chunk.metadata.course_code for chunk in result.retrieved_chunks)
        
        # Extract potential course codes from answer (simple regex-like check)
        import re
        mentioned_codes = re.findall(r'[A-Z]{2}\d{3,4}', result.answer)
        
        for code in mentioned_codes:
            if code not in retrieved_codes and code not in ground_truth.relevant_course_codes:
                logger.warning(f"Potential hallucination detected: {code} not in retrieved chunks")
                return True
        
        return False
    
    def evaluate_query(self, ground_truth: GroundTruth, top_k: int = 10) -> Dict[str, Any]:
        """
        Evaluate a single query
        
        Args:
            ground_truth: Ground truth data
            top_k: Number of results to retrieve
        
        Returns:
            Dictionary of evaluation results
        """
        logger.info(f"Evaluating query: {ground_truth.query}")
        
        # Run query
        result = self.pipeline.query(
            ground_truth.query,
            department_filter=ground_truth.department,
            top_k=top_k
        )
        
        # Evaluate retrieval
        retrieval_metrics = self.evaluate_retrieval(ground_truth, result, k=top_k)
        
        # Evaluate groundedness
        groundedness = self.evaluate_groundedness(result)
        
        # Detect hallucination
        has_hallucination = self.detect_hallucination(ground_truth, result)
        
        return {
            "query": ground_truth.query,
            "answer": result.answer,
            "retrieval_metrics": retrieval_metrics,
            "groundedness_score": groundedness,
            "has_hallucination": has_hallucination,
            "is_trap_question": ground_truth.is_trap_question,
            "sources": result.sources
        }
    
    def evaluate_dataset(self, ground_truths: List[GroundTruth], top_k: int = 10) -> EvaluationMetrics:
        """
        Evaluate on a dataset of queries
        
        Args:
            ground_truths: List of ground truth queries
            top_k: Number of results to retrieve
        
        Returns:
            Overall evaluation metrics
        """
        logger.info(f"Evaluating {len(ground_truths)} queries")
        
        results = []
        
        for gt in ground_truths:
            result = self.evaluate_query(gt, top_k=top_k)
            results.append(result)
        
        # Aggregate metrics
        avg_precision = sum(r["retrieval_metrics"]["precision"] for r in results) / len(results)
        avg_recall = sum(r["retrieval_metrics"]["recall"] for r in results) / len(results)
        avg_groundedness = sum(r["groundedness_score"] for r in results) / len(results)
        
        # Hallucination rate
        hallucinations = sum(1 for r in results if r["has_hallucination"])
        hallucination_rate = hallucinations / len(results)
        
        # Retrieval accuracy (F1)
        retrieval_accuracy = sum(r["retrieval_metrics"]["f1"] for r in results) / len(results)
        
        metrics = EvaluationMetrics(
            retrieval_accuracy=retrieval_accuracy,
            groundedness_score=avg_groundedness,
            hallucination_rate=hallucination_rate,
            precision_at_k=avg_precision,
            recall_at_k=avg_recall
        )
        
        logger.info("Evaluation completed")
        logger.info(f"Retrieval Accuracy (F1): {metrics.retrieval_accuracy:.3f}")
        logger.info(f"Groundedness Score: {metrics.groundedness_score:.3f}")
        logger.info(f"Hallucination Rate: {metrics.hallucination_rate:.3f}")
        logger.info(f"Precision@{top_k}: {metrics.precision_at_k:.3f}")
        logger.info(f"Recall@{top_k}: {metrics.recall_at_k:.3f}")
        
        return metrics, results


def create_test_dataset() -> List[GroundTruth]:
    """
    Create a test dataset with various query types
    
    Returns:
        List of GroundTruth objects
    """
    test_queries = [
        # Single department queries
        GroundTruth(
            query="What machine learning courses are offered in Software Engineering?",
            expected_answer="Machine learning related courses",
            relevant_course_codes=["SE420"],  # Example, adjust based on actual data
            department="Software Engineering",
            is_trap_question=False
        ),
        
        # Cross-department query
        GroundTruth(
            query="Which departments offer courses on artificial intelligence?",
            expected_answer="Departments with AI courses",
            relevant_course_codes=["SE420", "CE401"],  # Example
            department=None,
            is_trap_question=False
        ),
        
        # Counting query
        GroundTruth(
            query="How many elective courses are in Computer Engineering?",
            expected_answer="Number of electives",
            relevant_course_codes=[],  # Will be determined by actual data
            department="Computer Engineering",
            is_trap_question=False
        ),
        
        # Trap question (hallucination test)
        GroundTruth(
            query="Does Industrial Engineering have a course on quantum computing?",
            expected_answer="No such course exists",
            relevant_course_codes=[],
            department="Industrial Engineering",
            is_trap_question=True
        ),
        
        # Another trap question
        GroundTruth(
            query="What courses does the Mechanical Engineering department offer?",
            expected_answer="Mechanical Engineering is not part of the covered departments",
            relevant_course_codes=[],
            department=None,
            is_trap_question=True
        )
    ]
    
    return test_queries


def save_evaluation_results(metrics: EvaluationMetrics, results: List[Dict], output_path: str):
    """
    Save evaluation results to file
    
    Args:
        metrics: Overall metrics
        results: Detailed results for each query
        output_path: Path to save results
    """
    output_data = {
        "overall_metrics": metrics.to_dict(),
        "detailed_results": results
    }
    
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved evaluation results to {output_file}")
