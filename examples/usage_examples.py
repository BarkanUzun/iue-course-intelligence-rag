"""
Example usage of the IUE RAG System
"""
from src.rag.pipeline import RAGPipeline
from src.evaluation.evaluator import RAGEvaluator, GroundTruth
from src.utils.logger import setup_logger

# Setup logging
setup_logger("INFO")


def example_basic_query():
    """Example: Basic query"""
    print("\n" + "="*80)
    print("EXAMPLE 1: Basic Query")
    print("="*80)
    
    # Initialize pipeline
    pipeline = RAGPipeline()
    
    # Query
    query = "What are the machine learning courses in Software Engineering?"
    result = pipeline.query(query, department_filter="Software Engineering")
    
    print(f"\nQuery: {query}")
    print(f"\nAnswer:\n{result.answer}")
    print(f"\nSources: {len(result.sources)}")
    for source in result.sources[:3]:
        print(f"  - {source}")


def example_cross_department():
    """Example: Cross-department query"""
    print("\n" + "="*80)
    print("EXAMPLE 2: Cross-Department Query")
    print("="*80)
    
    pipeline = RAGPipeline()
    
    query = "Which departments offer artificial intelligence courses?"
    results = pipeline.query_cross_department(query)
    
    print(f"\nQuery: {query}\n")
    
    for dept, result in results.items():
        print(f"\n{dept}:")
        print(f"Found {len(result.retrieved_chunks)} relevant chunks")
        if result.sources:
            print(f"Courses: {', '.join(result.sources[:2])}")


def example_counting():
    """Example: Count courses"""
    print("\n" + "="*80)
    print("EXAMPLE 3: Counting Courses")
    print("="*80)
    
    pipeline = RAGPipeline()
    
    topic = "programming"
    result = pipeline.count_courses(topic, department="Computer Engineering")
    
    print(f"\nTopic: {topic}")
    print(f"Department: Computer Engineering")
    print(f"\nFound {result['count']} courses")
    print(f"Courses: {', '.join(result['courses'][:5])}")


def example_trap_question():
    """Example: Trap question (hallucination test)"""
    print("\n" + "="*80)
    print("EXAMPLE 4: Trap Question (Hallucination Test)")
    print("="*80)
    
    pipeline = RAGPipeline()
    
    # This should return a negative answer
    query = "Does Industrial Engineering have a course on quantum computing?"
    result = pipeline.query(query, department_filter="Industrial Engineering")
    
    print(f"\nQuery: {query}")
    print(f"\nAnswer:\n{result.answer}")
    print(f"\nGrounded: {result.is_grounded}")


def example_evaluation():
    """Example: Run evaluation"""
    print("\n" + "="*80)
    print("EXAMPLE 5: System Evaluation")
    print("="*80)
    
    pipeline = RAGPipeline()
    evaluator = RAGEvaluator(pipeline)
    
    # Create test cases
    test_cases = [
        GroundTruth(
            query="What programming courses exist?",
            expected_answer="List of programming courses",
            relevant_course_codes=["SE101", "SE102"],  # Example
            department="Software Engineering",
            is_trap_question=False
        ),
        GroundTruth(
            query="Does Mechanical Engineering offer any courses?",
            expected_answer="No, not covered",
            relevant_course_codes=[],
            is_trap_question=True
        )
    ]
    
    # Evaluate
    metrics, results = evaluator.evaluate_dataset(test_cases)
    
    print(f"\nEvaluation Results:")
    print(f"  Retrieval Accuracy: {metrics.retrieval_accuracy:.3f}")
    print(f"  Groundedness: {metrics.groundedness_score:.3f}")
    print(f"  Hallucination Rate: {metrics.hallucination_rate:.3f}")


def main():
    """Run all examples"""
    print("\n" + "="*80)
    print("IUE RAG SYSTEM - USAGE EXAMPLES")
    print("="*80)
    
    examples = [
        ("Basic Query", example_basic_query),
        ("Cross-Department", example_cross_department),
        ("Counting", example_counting),
        ("Trap Question", example_trap_question),
        ("Evaluation", example_evaluation)
    ]
    
    print("\nAvailable examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    
    print("\nRunning all examples...\n")
    
    for name, example_func in examples:
        try:
            example_func()
        except Exception as e:
            print(f"\n❌ Error in {name}: {e}")
    
    print("\n" + "="*80)
    print("Examples completed!")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
