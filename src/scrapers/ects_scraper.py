"""
ECTS scraper for IUE course information
"""
import re
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper
from src.models.course import Course, CourseMetadata
from src.utils.logger import get_logger
from config.settings import IUE_ECTS_BASE_URL, DEPARTMENTS

logger = get_logger(__name__)


class ECTSScraper(BaseScraper):
    """Scraper for IUE ECTS course pages"""
    
    def __init__(self, department: str):
        super().__init__()
        if department not in DEPARTMENTS:
            raise ValueError(f"Invalid department: {department}")
        self.department = department
        self.base_url = IUE_ECTS_BASE_URL
        self.courses: List[Course] = []
    
    def get_department_code(self) -> str:
        """Get department abbreviation code"""
        dept_codes = {
            "Software Engineering": "SE",
            "Computer Engineering": "CE",
            "Electrical & Electronics Engineering": "EE",
            "Industrial Engineering": "IE"
        }
        return dept_codes.get(self.department, "")
    
    def find_course_links(self, start_url: str) -> List[str]:
        """
        Find all course page links for the department
        
        Args:
            start_url: Starting URL for department curriculum
        
        Returns:
            List of course page URLs
        """
        soup = self.fetch_page(start_url)
        if not soup:
            return []
        
        course_links = []
        
        # Look for syllabus links - IUE uses pattern: syllabus/type/read/id/COURSECODE
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)
            
            # Check if this is a syllabus link
            if 'syllabus' in href.lower() and '/read/id/' in href:
                # Convert relative URL to absolute
                if href.startswith('http'):
                    full_url = href
                elif href.startswith('/'):
                    # Get the base domain from the curriculum URL
                    from urllib.parse import urlparse
                    parsed = urlparse(start_url)
                    base_domain = f"{parsed.scheme}://{parsed.netloc}"
                    full_url = f"{base_domain}{href}"
                else:
                    # Relative URL - need to add /en/ for English version
                    from urllib.parse import urlparse
                    parsed = urlparse(start_url)
                    base_domain = f"{parsed.scheme}://{parsed.netloc}"
                    full_url = f"{base_domain}/en/{href}"
                
                if full_url not in course_links:
                    course_links.append(full_url)
                    logger.debug(f"Found course link: {text} -> {full_url}")
        
        logger.info(f"Found {len(course_links)} course links for {self.department}")
        return course_links
    
    def extract_course_code(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """Extract course code from page"""
        # Try multiple selectors
        selectors = [
            'h1', 'h2', '.course-code', '#course-code',
            '.page-header', '.course-title'
        ]
        
        for selector in selectors:
            text = self.safe_extract(soup, selector)
            # Look for pattern like "SE 420" or "SE420" or "CE 101", etc.
            match = re.search(r'([A-Z]{2,4})\s*(\d{3,4})', text)
            if match:
                # Return without space
                return f"{match.group(1)}{match.group(2)}"
        
        # Try to extract from URL - pattern like SE+420
        match = re.search(r'id/([A-Z]{2,4})\+?(\d{3,4})', url)
        if match:
            return f"{match.group(1)}{match.group(2)}"
        
        return None
    
    def extract_course_name(self, soup: BeautifulSoup) -> str:
        """Extract course name"""
        # IUE uses first table for course name
        tables = soup.find_all('table')
        if tables:
            first_table = tables[0]
            rows = first_table.find_all('tr')
            if rows:
                cells = rows[0].find_all(['th', 'td'])
                if len(cells) >= 2:
                    return cells[1].get_text(strip=True)
        
        # Fallback
        h1 = self.safe_extract(soup, 'h1')
        if h1:
            h1 = re.sub(r'[A-Z]{2,4}\s*\d{3,4}\s*\|?\s*', '', h1)
            return h1
        
        return "Unknown Course"
    
    def extract_semester(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract semester information"""
        text = soup.get_text().lower()
        
        # Look for "semester X" or "term X"
        match = re.search(r'(?:semester|term)\s*:?\s*(\d+)', text)
        if match:
            return int(match.group(1))
        
        return None
    
    def extract_course_type(self, soup: BeautifulSoup) -> str:
        """Extract whether course is Mandatory or Elective"""
        text = soup.get_text().lower()
        
        if 'mandatory' in text or 'compulsory' in text or 'zorunlu' in text:
            return "Mandatory"
        elif 'elective' in text or 'seçmeli' in text:
            return "Elective"
        
        return "Unknown"
    
    def extract_ects(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract ECTS credits"""
        # IUE uses second table for credits (Code, Semester, Theory, Lab, Local Credits, ECTS)
        tables = soup.find_all('table')
        if len(tables) >= 2:
            second_table = tables[1]
            rows = second_table.find_all('tr')
            if len(rows) >= 2:  # Header + data
                cells = rows[1].find_all(['th', 'td'])
                if len(cells) >= 6:  # ECTS is 6th column
                    try:
                        return int(cells[5].get_text(strip=True))
                    except:
                        pass
        
        return None
    
    def extract_local_credits(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract local credits"""
        text = soup.get_text()
        
        # Look for "Local Credits: X" or "Kredi: X"
        match = re.search(r'(?:Local\s+Credits?|Kredi)\s*:?\s*(\d+)', text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        
        return None
    
    def extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract course description"""
        # IUE uses fourth table for objectives and description
        tables = soup.find_all('table')
        if len(tables) >= 4:
            fourth_table = tables[3]
            rows = fourth_table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    header = cells[0].get_text(strip=True)
                    if 'Course Description' in header or 'Description' in header:
                        desc = cells[1].get_text(strip=True)
                        if len(desc) > 30:
                            return desc
        
        return None
    
    def extract_objectives(self, soup: BeautifulSoup) -> List[str]:
        """Extract course objectives and learning outcomes"""
        objectives = []
        
        # IUE uses fourth table for objectives and learning outcomes
        tables = soup.find_all('table')
        if len(tables) >= 4:
            fourth_table = tables[3]
            rows = fourth_table.find_all('tr')
            
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    header = cells[0].get_text(strip=True)
                    
                    # Extract course objectives
                    if 'Course Objectives' in header or 'Objectives' in header:
                        content = cells[1].get_text(strip=True)
                        if len(content) > 20:
                            objectives.append(content)
                    
                    # Extract learning outcomes (nested table structure)
                    elif 'Learning Outcomes' in header or 'Learning Outcome' in header:
                        # Check for nested table
                        nested_tables = cells[1].find_all('table')
                        if nested_tables:
                            nested_table = nested_tables[0]
                            nested_rows = nested_table.find_all('tr')
                            
                            # Skip header row (row 0 and 1 are headers)
                            for nested_row in nested_rows[2:]:
                                nested_cells = nested_row.find_all(['th', 'td'])
                                # LO name in cell 0, description in cell 1
                                if len(nested_cells) >= 2:
                                    lo_name = nested_cells[0].get_text(strip=True)
                                    lo_desc = nested_cells[1].get_text(strip=True)
                                    
                                    # Clean up description
                                    lo_desc = re.sub(r'^will\s+be\s+able\s+to\s+', '', lo_desc, flags=re.IGNORECASE)
                                    
                                    if len(lo_desc) > 20:
                                        objectives.append(f"{lo_name}: {lo_desc}")
                        else:
                            # Fallback: parse plain text
                            content = cells[1].get_text(strip=True)
                            parts = re.split(r'LO\d+', content)
                            for part in parts:
                                part = part.strip()
                                part = re.sub(r'^will\s+be\s+able\s+to\s+', '', part, flags=re.IGNORECASE)
                                if len(part) > 20:
                                    objectives.append(part)
        
        return objectives
    
    def extract_weekly_topics(self, soup: BeautifulSoup) -> List[str]:
        """Extract weekly course topics"""
        topics = []
        
        # IUE uses table 7 for weekly schedule (Week | Subjects | Required Materials | Learning Outcome)
        tables = soup.find_all('table')
        if len(tables) >= 7:
            weekly_table = tables[6]  # 7th table (index 6)
            rows = weekly_table.find_all('tr')[1:]  # Skip header
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    week = cells[0].get_text(strip=True)
                    subject = cells[1].get_text(strip=True)
                    if subject and subject not in ['Review of the Semester', 'Ara Sınav']:
                        topics.append(f"Week {week}: {subject}")
        
        return topics
    
    def extract_prerequisites(self, soup: BeautifulSoup) -> List[str]:
        """Extract prerequisite courses"""
        text = soup.get_text()
        prerequisites = []
        
        # Look for prerequisite section
        match = re.search(r'prerequisite[s]?\s*:?\s*([^\n.]+)', text, re.IGNORECASE)
        if match:
            prereq_text = match.group(1)
            # Extract course codes
            prerequisites = re.findall(r'[A-Z]{2}\d{3,4}', prereq_text)
        
        return prerequisites
    
    def scrape_course_page(self, url: str) -> Optional[Course]:
        """
        Scrape a single course page
        
        Args:
            url: Course page URL
        
        Returns:
            Course object or None if scraping failed
        """
        soup = self.fetch_page(url)
        if not soup:
            return None
        
        try:
            # Extract all fields
            course_code = self.extract_course_code(soup, url)
            if not course_code:
                logger.warning(f"Could not extract course code from {url}")
                return None
            
            course_name = self.extract_course_name(soup)
            semester = self.extract_semester(soup)
            course_type = self.extract_course_type(soup)
            ects = self.extract_ects(soup)
            local_credits = self.extract_local_credits(soup)
            description = self.extract_description(soup)
            objectives = self.extract_objectives(soup)
            weekly_topics = self.extract_weekly_topics(soup)
            prerequisites = self.extract_prerequisites(soup)
            
            # Create metadata
            metadata = CourseMetadata(
                department=self.department,
                course_code=course_code,
                course_name=course_name,
                semester=semester,
                type=course_type,
                ects=ects,
                local_credits=local_credits,
                prerequisites=prerequisites
            )
            
            # Create course object
            course = Course(
                metadata=metadata,
                course_code=course_code,
                course_name=course_name,
                description=description,
                objectives=objectives,
                weekly_topics=weekly_topics,
                raw_html=str(soup)
            )
            
            logger.info(f"Successfully scraped: {course_code} - {course_name}")
            return course
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}", exc_info=True)
            return None
    
    def scrape(self, start_url: Optional[str] = None) -> List[Course]:
        """
        Main scraping method
        
        Args:
            start_url: Starting URL for department (optional)
        
        Returns:
            List of Course objects
        """
        if not start_url:
            logger.error("No start URL provided")
            return []

        # Reset per run to avoid accidental accumulation when scrape() is called multiple times
        self.courses = []
        
        logger.info(f"Starting scrape for {self.department}")
        
        # Find all course links
        course_links = self.find_course_links(start_url)
        
        # Scrape each course
        for url in course_links:
            course = self.scrape_course_page(url)
            if course:
                self.courses.append(course)
        
        logger.info(f"Scraped {len(self.courses)} courses for {self.department}")
        return self.courses
