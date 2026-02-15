"""
Configuration module for IUE RAG System
Loads environment variables and provides configuration constants
"""
import os
from typing import Literal
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Vector Store Configuration
VECTOR_STORE_TYPE: Literal["faiss", "chromadb"] = os.getenv("VECTOR_STORE_TYPE", "faiss")
VECTOR_STORE_PATH = os.getenv("VECTOR_STORE_PATH", "./data/vector_store")

# Embedding Model Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# LLM Configuration
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4-turbo-preview")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2000"))

# Retrieval Configuration
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "10"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))

# Scraping Configuration
SCRAPE_DELAY = float(os.getenv("SCRAPE_DELAY", "1.0"))
RETRY_ATTEMPTS = int(os.getenv("RETRY_ATTEMPTS", "3"))

# IUE Specific Configuration
DEPARTMENTS = [
    "Software Engineering",
    "Computer Engineering",
    "Electrical & Electronics Engineering",
    "Industrial Engineering"
]

CURRICULUM_YEARS = [2020, 2021, 2022, 2023, 2024]

# Base URLs
IUE_ECTS_BASE_URL = "https://ects.ieu.edu.tr"

# Department URL patterns
DEPARTMENT_URLS = {
    "Software Engineering": [
        "https://se.ieu.edu.tr/en/curr"
    ],
    "Computer Engineering": [
        "https://ce.ieu.edu.tr/en/curr"
    ],
    "Electrical & Electronics Engineering": [
        "https://eee.ieu.edu.tr/en/curr"
    ],
    "Industrial Engineering": [
        "https://ie.ieu.edu.tr/en/curr"
    ]
}

# Data paths
RAW_DATA_PATH = "./data/raw"
PROCESSED_DATA_PATH = "./data/processed"
LOGS_PATH = "./logs"

# Metadata Schema Keys
METADATA_KEYS = [
    "department",
    "course_code",
    "course_name",
    "semester",
    "type",
    "ects"
]
