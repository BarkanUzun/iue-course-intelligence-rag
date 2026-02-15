"""
Models for course data structures
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class CourseMetadata(BaseModel):
    """Metadata schema for each course chunk"""
    department: str = Field(..., description="Engineering department name")
    course_code: str = Field(..., description="Official course code (e.g., SE420)")
    course_name: str = Field(..., description="Full course name")
    semester: Optional[int] = Field(None, description="Semester number (1-8)")
    type: str = Field(..., description="Mandatory or Elective")
    ects: Optional[int] = Field(None, description="ECTS credits")
    local_credits: Optional[int] = Field(None, description="Local credits")
    prerequisites: Optional[List[str]] = Field(default_factory=list, description="Prerequisite course codes")
    curriculum_year: Optional[int] = Field(None, description="Curriculum year (2020-2024)")


class Course(BaseModel):
    """Full course information"""
    metadata: CourseMetadata
    course_code: str
    course_name: str
    description: Optional[str] = None
    objectives: Optional[List[str]] = Field(default_factory=list)
    weekly_topics: Optional[List[str]] = Field(default_factory=list)
    learning_outcomes: Optional[List[str]] = Field(default_factory=list)
    assessment_methods: Optional[Dict[str, Any]] = Field(default_factory=dict)
    textbooks: Optional[List[str]] = Field(default_factory=list)
    raw_html: Optional[str] = None


class CourseChunk(BaseModel):
    """Chunked course content with metadata"""
    chunk_id: str = Field(..., description="Unique chunk identifier")
    content: str = Field(..., description="Text content of the chunk")
    metadata: CourseMetadata
    chunk_type: str = Field(..., description="Type: description, objectives, weekly_topics, etc.")
    source_url: Optional[str] = None


class QueryResult(BaseModel):
    """RAG query result"""
    query: str
    answer: str
    retrieved_chunks: List[CourseChunk]
    sources: List[str]
    confidence: Optional[float] = None
    is_grounded: bool = True
