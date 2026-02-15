"""
Main CLI interface for IUE RAG System
"""
import sys
from typing import Optional
from pathlib import Path

from src.rag.pipeline import RAGPipeline
from src.evaluation.evaluator import RAGEvaluator, create_test_dataset, save_evaluation_results
from src.utils.logger import get_logger, setup_logger
from config.settings import DEPARTMENTS

logger = get_logger(__name__)


class CourseIntelligenceSystem:
    """Main interface for course intelligence system"""
    
    def __init__(self):
        """Initialize the system"""
        logger.info("Initializing IUE Course Intelligence System...")
        self.pipeline = RAGPipeline()
        self.evaluator = RAGEvaluator(self.pipeline)
        logger.info("System initialized successfully")
    
    def query_single_department(self, query: str, department: str):
        """
        Query a single department
        
        Args:
            query: User query
            department: Department name
        """
        if department not in DEPARTMENTS:
            print(f"\n❌ Invalid department: {department}")
            print(f"Valid departments: {', '.join(DEPARTMENTS)}")
            return
        
        print(f"\n🔍 Searching in {department}...")
        result = self.pipeline.query(query, department_filter=department)
        
        self._display_result(result)
    
    def query_cross_department(self, query: str):
        """
        Query across all departments
        
        Args:
            query: User query
        """
        print(f"\n🔍 Searching across all departments...")
        results = self.pipeline.query_cross_department(query)
        
        print("\n" + "="*80)
        print("CROSS-DEPARTMENT ANALYSIS")
        print("="*80)
        
        for dept, result in results.items():
            print(f"\n📚 {dept}:")
            print("-" * 80)
            if result.retrieved_chunks:
                print(result.answer[:500] + "..." if len(result.answer) > 500 else result.answer)
                print(f"\n📖 Sources: {len(result.sources)} courses found")
            else:
                print("No relevant courses found.")
    
    def query_topic_search(self, topic: str, department: Optional[str] = None):
        """
        Search for courses by topic
        
        Args:
            topic: Topic to search
            department: Optional department filter
        """
        dept_str = f"in {department}" if department else "across all departments"
        print(f"\n🔍 Searching for '{topic}' {dept_str}...")
        
        result = self.pipeline.query(f"What courses cover {topic}?", department_filter=department)
        self._display_result(result)
    
    def count_courses_by_topic(self, topic: str, department: Optional[str] = None):
        """
        Count courses related to a topic
        
        Args:
            topic: Topic to search
            department: Optional department filter
        """
        dept_str = f"in {department}" if department else "across all departments"
        print(f"\n🔢 Counting courses about '{topic}' {dept_str}...")
        
        count_result = self.pipeline.count_courses(topic, department)
        
        print(f"\n📊 Found {count_result['count']} courses")
        if count_result['courses']:
            print("\nCourse Codes:")
            for code in count_result['courses']:
                print(f"  • {code}")
    
    def interactive_mode(self):
        """Run in interactive mode"""
        print("\n" + "="*80)
        print("IUE ENGINEERING FACULTY - COURSE INTELLIGENCE SYSTEM")
        print("="*80)
        print("\nCovered Departments:")
        for dept in DEPARTMENTS:
            print(f"  • {dept}")
        
        print("\n" + "-"*80)
        print("Commands:")
        print("  query <question>              - Ask a question")
        print("  dept <department> <question>  - Query specific department")
        print("  cross <question>              - Search all departments")
        print("  topic <topic>                 - Find courses on a topic")
        print("  count <topic>                 - Count courses on a topic")
        print("  eval                          - Run evaluation")
        print("  help                          - Show this help")
        print("  exit                          - Exit system")
        print("-"*80)
        
        while True:
            try:
                user_input = input("\n💬 > ").strip()
                
                if not user_input:
                    continue
                
                parts = user_input.split(maxsplit=1)
                command = parts[0].lower()
                
                if command == "exit":
                    print("\n👋 Goodbye!")
                    break
                
                elif command == "help":
                    self.show_help()
                
                elif command == "eval":
                    self.run_evaluation()
                
                elif command == "query":
                    if len(parts) < 2:
                        print("❌ Usage: query <question>")
                        continue
                    query = parts[1]
                    result = self.pipeline.query(query)
                    self._display_result(result)
                
                elif command == "dept":
                    if len(parts) < 2:
                        print("❌ Usage: dept <department> <question>")
                        continue
                    dept_parts = parts[1].split(maxsplit=1)
                    if len(dept_parts) < 2:
                        print("❌ Usage: dept <department> <question>")
                        continue
                    department = dept_parts[0]
                    query = dept_parts[1]
                    self.query_single_department(query, department)
                
                elif command == "cross":
                    if len(parts) < 2:
                        print("❌ Usage: cross <question>")
                        continue
                    query = parts[1]
                    self.query_cross_department(query)
                
                elif command == "topic":
                    if len(parts) < 2:
                        print("❌ Usage: topic <topic>")
                        continue
                    topic = parts[1]
                    self.query_topic_search(topic)
                
                elif command == "count":
                    if len(parts) < 2:
                        print("❌ Usage: count <topic>")
                        continue
                    topic = parts[1]
                    self.count_courses_by_topic(topic)
                
                else:
                    print(f"❌ Unknown command: {command}")
                    print("Type 'help' for available commands")
            
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                logger.error(f"Error in interactive mode: {e}", exc_info=True)
                print(f"\n❌ Error: {e}")
    
    def _display_result(self, result):
        """Display query result"""
        print("\n" + "="*80)
        print("ANSWER")
        print("="*80)
        print(result.answer)
        
        if result.sources:
            print("\n" + "-"*80)
            print("SOURCES")
            print("-"*80)
            for i, source in enumerate(result.sources[:5], 1):
                print(f"  [{i}] {source}")
        
        print("\n" + "-"*80)
        print(f"✓ Grounded: {'Yes' if result.is_grounded else 'No'}")
        print(f"📚 Retrieved: {len(result.retrieved_chunks)} chunks")
        print("-"*80)
    
    def show_help(self):
        """Show help information"""
        print("\n" + "="*80)
        print("HELP - Available Commands")
        print("="*80)
        print("\n1. BASIC QUERY")
        print("   query <question>")
        print("   Example: query What is data structures course about?")
        
        print("\n2. DEPARTMENT-SPECIFIC QUERY")
        print("   dept <department> <question>")
        print("   Example: dept Software Engineering What are the AI courses?")
        
        print("\n3. CROSS-DEPARTMENT SEARCH")
        print("   cross <question>")
        print("   Example: cross Which departments teach machine learning?")
        
        print("\n4. TOPIC SEARCH")
        print("   topic <topic>")
        print("   Example: topic artificial intelligence")
        
        print("\n5. COUNT COURSES")
        print("   count <topic>")
        print("   Example: count programming")
        
        print("\n6. RUN EVALUATION")
        print("   eval")
        
        print("\n" + "="*80)
    
    def run_evaluation(self):
        """Run system evaluation"""
        print("\n🔬 Running evaluation...")
        
        test_dataset = create_test_dataset()
        metrics, results = self.evaluator.evaluate_dataset(test_dataset)
        
        print("\n" + "="*80)
        print("EVALUATION RESULTS")
        print("="*80)
        print(f"\n📊 Retrieval Accuracy (F1): {metrics.retrieval_accuracy:.3f}")
        print(f"✓ Groundedness Score: {metrics.groundedness_score:.3f}")
        print(f"⚠️  Hallucination Rate: {metrics.hallucination_rate:.3f}")
        print(f"🎯 Precision@10: {metrics.precision_at_k:.3f}")
        print(f"📈 Recall@10: {metrics.recall_at_k:.3f}")
        
        # Save results
        save_evaluation_results(metrics, results, "./data/evaluation_results.json")
        print("\n💾 Results saved to data/evaluation_results.json")


def main():
    """Main entry point"""
    setup_logger("INFO")
    
    print("\n" + "="*80)
    print("IUE ENGINEERING FACULTY - COURSE INTELLIGENCE SYSTEM")
    print("Izmir University of Economics")
    print("="*80)
    
    try:
        system = CourseIntelligenceSystem()
        
        if len(sys.argv) > 1:
            # Command-line mode
            command = sys.argv[1].lower()
            
            if command == "eval":
                system.run_evaluation()
            elif command == "query" and len(sys.argv) > 2:
                query = " ".join(sys.argv[2:])
                result = system.pipeline.query(query)
                system._display_result(result)
            else:
                print("\nUsage:")
                print("  python -m src.main              # Interactive mode")
                print("  python -m src.main query <q>    # Query mode")
                print("  python -m src.main eval         # Evaluation mode")
        else:
            # Interactive mode
            system.interactive_mode()
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
