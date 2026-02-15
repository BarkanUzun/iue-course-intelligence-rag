"""
Main scraper orchestrator
"""
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from src.scrapers.ects_scraper import ECTSScraper
from src.models.course import Course
from src.utils.logger import get_logger, setup_logger
from config.settings import DEPARTMENTS, DEPARTMENT_URLS, RAW_DATA_PATH

logger = get_logger(__name__)


class ScraperOrchestrator:
    """Orchestrates scraping across all departments"""
    
    def __init__(self):
        self.departments = DEPARTMENTS
        self.output_dir = Path(RAW_DATA_PATH)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.all_courses: Dict[str, List[Course]] = {}
    
    def scrape_department(self, department: str) -> List[Course]:
        """
        Scrape all courses for a specific department
        
        Args:
            department: Department name
        
        Returns:
            List of Course objects
        """
        logger.info("=" * 50)
        logger.info(f"Starting scrape for: {department}")
        logger.info("=" * 50)
        
        scraper = ECTSScraper(department)
        courses = []
        
        # Get URLs for this department
        urls = DEPARTMENT_URLS.get(department, [])
        
        if not urls:
            logger.warning(f"No URLs configured for {department}")
            return []
        
        # Scrape from each URL
        for url in urls:
            logger.info(f"Scraping URL: {url}")
            dept_courses = scraper.scrape(url)
            courses.extend(dept_courses)
        
        scraper.close()
        
        logger.info(f"Completed scraping {department}: {len(courses)} courses")
        return courses
    
    def save_courses(self, department: str, courses: List[Course]):
        """
        Save scraped courses to JSON file
        
        Args:
            department: Department name
            courses: List of Course objects
        """
        if not courses:
            logger.warning(f"No courses to save for {department}")
            return
        
        # Create department-specific directory
        dept_dir = self.output_dir / department.replace(' ', '_').lower()
        dept_dir.mkdir(parents=True, exist_ok=True)
        
        # Save as JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = dept_dir / f"courses_{timestamp}.json"
        
        # Convert to dict
        courses_dict = [course.model_dump() for course in courses]
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(courses_dict, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(courses)} courses to {filename}")
        
        # Also save a "latest" version
        latest_filename = dept_dir / "courses_latest.json"
        with open(latest_filename, 'w', encoding='utf-8') as f:
            json.dump(courses_dict, f, indent=2, ensure_ascii=False)
    
    def scrape_all(self):
        """Scrape all departments"""
        logger.info("Starting scraping for all departments")
        
        for department in self.departments:
            try:
                courses = self.scrape_department(department)
                self.all_courses[department] = courses
                self.save_courses(department, courses)
            except Exception as e:
                logger.error(f"Error scraping {department}: {e}", exc_info=True)
        
        # Save summary
        self.save_summary()
        
        logger.info("="*50)
        logger.info("Scraping completed for all departments")
        logger.info("="*50)
    
    def save_summary(self):
        """Save scraping summary"""
        summary = {
            "timestamp": datetime.now().isoformat(),
            "departments": {},
            "total_courses": 0
        }
        
        for dept, courses in self.all_courses.items():
            summary["departments"][dept] = {
                "course_count": len(courses),
                "course_codes": [c.course_code for c in courses]
            }
            summary["total_courses"] += len(courses)
        
        summary_file = self.output_dir / "scraping_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved scraping summary to {summary_file}")
        logger.info(f"Total courses scraped: {summary['total_courses']}")


def main():
    """Main entry point"""
    setup_logger("INFO")
    logger.info("IUE Course Data Scraper")
    
    orchestrator = ScraperOrchestrator()
    orchestrator.scrape_all()


if __name__ == "__main__":
    main()
