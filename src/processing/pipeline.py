"""
Data processing pipeline
Loads scraped data, cleans, chunks, and prepares for embedding
"""
import gc
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import sys

from src.models.course import Course, CourseChunk, CourseMetadata
from src.processing.text_cleaner import TextCleaner
from src.processing.chunker import TextChunker
from src.utils.logger import get_logger, setup_logger
from config.settings import RAW_DATA_PATH, PROCESSED_DATA_PATH, DEPARTMENTS

logger = get_logger(__name__)


class DataProcessor:
    """Processes scraped course data for RAG system"""
    
    def __init__(self):
        self.raw_data_dir = Path(RAW_DATA_PATH)
        self.processed_data_dir = Path(PROCESSED_DATA_PATH)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
        
        self.text_cleaner = TextCleaner()
        self.chunker = TextChunker()
        self.all_chunks: List[CourseChunk] = []
    
    def load_course_dicts(self, department: str) -> List[Dict[str, Any]]:
        """
        Load raw course dictionaries from JSON file for a department
        
        Args:
            department: Department name
        
        Returns:
            List of course dictionaries (not Course objects yet)
        """
        dept_dir = self.raw_data_dir / department.replace(' ', '_').lower()
        latest_file = dept_dir / "courses_latest.json"
        
        if not latest_file.exists():
            logger.warning(f"No data file found for {department} at {latest_file}")
            return []
        
        try:
            with open(latest_file, 'r', encoding='utf-8') as f:
                courses_data = json.load(f)

            # raw_html can be very large and is not needed for chunking/embedding.
            # Dropping it here drastically reduces memory/time and prevents the terminal
            # from appearing to freeze.
            for course_dict in courses_data:
                if isinstance(course_dict, dict):
                    course_dict.pop("raw_html", None)

            logger.info(f"Loaded {len(courses_data)} course dicts for {department}")
            return courses_data
            
        except Exception as e:
            logger.error(f"Error loading courses for {department}: {e}", exc_info=True)
            return []
    
    def clean_course(self, course: Course) -> Course:
        """
        Clean course data
        
        Args:
            course: Course object
        
        Returns:
            Cleaned Course object
        """
        # Clean description
        if course.description:
            course.description = self.text_cleaner.clean_description(course.description)
        
        # Clean objectives
        if course.objectives:
            course.objectives = [
                self.text_cleaner.normalize_whitespace(obj) 
                for obj in course.objectives
            ]
        
        # Clean weekly topics
        if course.weekly_topics:
            course.weekly_topics = [
                self.text_cleaner.normalize_whitespace(topic)
                for topic in course.weekly_topics
            ]
        
        # Normalize course code and name
        course.course_code = self.text_cleaner.normalize_course_code(course.course_code)
        course.metadata.course_code = course.course_code
        
        return course
    
    def create_chunks(self, course: Course) -> List[CourseChunk]:
        """
        Create chunks from course content
        
        Args:
            course: Course object
        
        Returns:
            List of CourseChunk objects
        """
        chunks = []
        
        # Get content chunks
        content_chunks = self.chunker.chunk_course_content(
            description=course.description,
            objectives=course.objectives,
            weekly_topics=course.weekly_topics
        )
        
        # Convert to CourseChunk objects
        for i, chunk_data in enumerate(content_chunks):
            chunk_id = f"{course.course_code}_{chunk_data['type']}_{chunk_data['chunk_index']}"
            
            chunk = CourseChunk(
                chunk_id=chunk_id,
                content=chunk_data['content'],
                metadata=course.metadata,
                chunk_type=chunk_data['type'],
                source_url=None  # Can be added if available
            )
            chunks.append(chunk)
        
        logger.debug(f"Created {len(chunks)} chunks for {course.course_code}")
        return chunks
    
    def process_department(self, department: str) -> List[CourseChunk]:
        """
        Process all courses for a department
        
        Args:
            department: Department name
        
        Returns:
            List of CourseChunk objects
        """
        logger.info(f"Processing {department}")
        
        # Load course dictionaries (not full Course objects to save memory)
        course_dicts = self.load_course_dicts(department)
        
        if not course_dicts:
            logger.warning(f"No courses to process for {department}")
            return []
        
        dept_chunks = []
        total = len(course_dicts)
        
        # Process each course ONE AT A TIME - create Course object, chunk it, then discard
        # This keeps memory usage low by not holding 106 Course objects in memory
        for idx, course_dict in enumerate(course_dicts, start=1):
            code = course_dict.get('course_code', 'UNKNOWN')
            
            try:
                # Create Course object from dict
                course = Course(**course_dict)
                
                # Clean course
                cleaned_course = self.clean_course(course)
                
                # Create chunks
                chunks = self.create_chunks(cleaned_course)
                dept_chunks.extend(chunks)
                
                # Explicitly delete to free memory immediately
                del course
                del cleaned_course
                
                # Force garbage collection every 10 courses to prevent memory buildup
                if idx % 10 == 0:
                    gc.collect()
                
            except Exception as e:
                logger.error(f"Error processing course {code}: {e}", exc_info=True)

            if sys.stdout.isatty():
                if idx == 1 or idx % 10 == 0 or idx == total:
                    sys.stdout.write(f"\rProcessing {department}: {idx}/{total} courses")
                    sys.stdout.flush()
            else:
                # When redirected to a log file, carriage-returns don't show incremental progress.
                # Print each course as its own line so users can see forward movement.
                code = course_dict.get('course_code', 'UNKNOWN')
                print(f"Processing {department}: {idx}/{total} ({code})")

        if sys.stdout.isatty():
            sys.stdout.write("\n")
            sys.stdout.flush()
        
        logger.info(f"Processed {total} courses into {len(dept_chunks)} chunks for {department}")
        return dept_chunks
    
    def save_chunks(self, chunks: List[CourseChunk], department: Optional[str] = None):
        """
        Save processed chunks to JSON
        
        Args:
            chunks: List of CourseChunk objects
            department: Department name (optional, if saving per department)
        """
        if not chunks:
            logger.warning("No chunks to save")
            return
        
        # Determine filename
        if department:
            filename = f"chunks_{department.replace(' ', '_').lower()}.json"
        else:
            filename = "chunks_all.json"
        
        filepath = self.processed_data_dir / filename
        
        # Convert to dict
        chunks_dict = [chunk.model_dump() for chunk in chunks]
        
        # Save
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(chunks_dict, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(chunks)} chunks to {filepath}")
    
    def process_all(self):
        """Process all departments"""
        logger.info("Starting data processing for all departments")
        
        all_chunks = []
        
        # Process ALL departments
        for department in DEPARTMENTS:
            try:
                dept_chunks = self.process_department(department)
                all_chunks.extend(dept_chunks)
                
                # Save per-department chunks
                self.save_chunks(dept_chunks, department)
                
            except Exception as e:
                logger.error(f"Error processing {department}: {e}", exc_info=True)
        
        # Save all chunks together
        self.save_chunks(all_chunks)
        
        # Save summary
        self.save_summary(all_chunks)
        
        logger.info(f"Processing completed: {len(all_chunks)} total chunks")
        return all_chunks
    
    def save_summary(self, chunks: List[CourseChunk]):
        """
        Save processing summary
        
        Args:
            chunks: List of all chunks
        """
        summary = {
            "timestamp": datetime.now().isoformat(),
            "total_chunks": len(chunks),
            "chunks_by_department": {},
            "chunks_by_type": {}
        }
        
        # Count by department
        for chunk in chunks:
            dept = chunk.metadata.department
            if dept not in summary["chunks_by_department"]:
                summary["chunks_by_department"][dept] = 0
            summary["chunks_by_department"][dept] += 1
            
            # Count by type
            chunk_type = chunk.chunk_type
            if chunk_type not in summary["chunks_by_type"]:
                summary["chunks_by_type"][chunk_type] = 0
            summary["chunks_by_type"][chunk_type] += 1
        
        # Save
        summary_file = self.processed_data_dir / "processing_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved processing summary to {summary_file}")


def main():
    """Main entry point"""
    # Keep console output small (full DEBUG logs are still written to files)
    # In processing runs, high-volume logs can overwhelm the log queue and appear to freeze.
    setup_logger("WARNING", file_log_level="WARNING", enqueue=False)
    logger.info("IUE Course Data Processor")
    
    processor = DataProcessor()
    processor.process_all()


if __name__ == "__main__":
    main()
