# Technical Documentation

## System Architecture

### Overview
The IUE RAG-based Course Intelligence System is a multi-component pipeline that:
1. Scrapes official course data
2. Processes and chunks content
3. Generates embeddings
4. Stores in vector database
5. Retrieves relevant information
6. Generates grounded answers

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    Data Collection                       │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐         │
│  │  ECTS    │───▶│  Scraper │───▶│ Raw Data │         │
│  │  Website │    │  Module  │    │   JSON   │         │
│  └──────────┘    └──────────┘    └──────────┘         │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   Data Processing                        │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐         │
│  │  Cleaner │───▶│  Chunker │───▶│Processed │         │
│  │  Module  │    │  Module  │    │  Chunks  │         │
│  └──────────┘    └──────────┘    └──────────┘         │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   Vector Database                        │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐         │
│  │ Embedder │───▶│  FAISS/  │───▶│  Vector  │         │
│  │  (OpenAI)│    │ ChromaDB │    │   Store  │         │
│  └──────────┘    └──────────┘    └──────────┘         │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    RAG Pipeline                          │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐         │
│  │  Query   │───▶│ Retrieval│───▶│Generation│         │
│  │Processing│    │  Engine  │    │   (LLM)  │         │
│  └──────────┘    └──────────┘    └──────────┘         │
└─────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Web Scraping Module

**Location**: `src/scrapers/`

**Components**:
- `base_scraper.py`: Base scraper with retry logic, error handling
- `ects_scraper.py`: IUE ECTS-specific scraper
- `main.py`: Orchestrator for scraping all departments

**Key Features**:
- Robust error handling with exponential backoff
- Configurable delay between requests
- Automatic HTML parsing with BeautifulSoup
- Metadata extraction (course code, name, ECTS, etc.)
- Multi-field extraction (description, objectives, topics)

**Extracted Data**:
```python
{
  "course_code": "SE420",
  "course_name": "Machine Learning",
  "department": "Software Engineering",
  "semester": 6,
  "type": "Mandatory",
  "ects": 6,
  "description": "...",
  "objectives": [...],
  "weekly_topics": [...],
  "prerequisites": [...]
}
```

### 2. Data Processing Module

**Location**: `src/processing/`

**Components**:
- `text_cleaner.py`: HTML cleaning, normalization
- `chunker.py`: Semantic text chunking
- `pipeline.py`: Processing orchestrator

**Processing Steps**:
1. **HTML Cleaning**: Remove tags, scripts, styles
2. **Text Normalization**: Whitespace, special characters
3. **Course Code Normalization**: SE420, CE101, etc.
4. **Semantic Chunking**: Split into meaningful segments
5. **Metadata Attachment**: Add course metadata to each chunk

**Chunking Strategy**:
- Description: Character-based with sentence boundary detection
- Objectives: Keep together as single chunk
- Weekly Topics: Group by 4-week periods

**Chunk Schema**:
```python
{
  "chunk_id": "SE420_description_0",
  "content": "This course covers...",
  "metadata": {
    "department": "Software Engineering",
    "course_code": "SE420",
    "course_name": "Machine Learning",
    "semester": 6,
    "type": "Mandatory",
    "ects": 6
  },
  "chunk_type": "description"
}
```

### 3. Embedding Module

**Location**: `src/embeddings/`

**Supported Models**:
1. **OpenAI**: `text-embedding-3-small` (1536d), `text-embedding-3-large` (3072d)
2. **Sentence Transformers**: `all-MiniLM-L6-v2` (384d), others

**Features**:
- Batch processing for efficiency
- Error handling for empty texts
- Consistent dimension handling
- Factory pattern for model selection

**Usage**:
```python
from src.embeddings.embedder import get_embedder

embedder = get_embedder("openai", model="text-embedding-3-small")
embedding = embedder.embed_text("Machine learning course")
```

### 4. Vector Store Module

**Location**: `src/vectorstore/`

**Supported Stores**:

#### FAISS
- Fast similarity search
- Local storage
- L2 distance metric
- Efficient for millions of vectors

#### ChromaDB
- Persistent storage
- Built-in metadata filtering
- Easy to use
- Auto-persistence

**Features**:
- Metadata filtering by department, course code, etc.
- Top-K retrieval with similarity scores
- Save/load functionality
- Unified interface for both stores

**Usage**:
```python
from src.vectorstore.vector_store import get_vector_store

store = get_vector_store("faiss", dimension=1536)
store.add_chunks(chunks, embeddings)
results = store.search(query_embedding, top_k=10, 
                       filters={"department": "Software Engineering"})
```

### 5. RAG Pipeline

**Location**: `src/rag/`

**Pipeline Stages**:

1. **Query Processing**: Convert natural language to embedding
2. **Retrieval**: Find top-K relevant chunks
3. **Context Building**: Format retrieved chunks
4. **Prompt Engineering**: Create LLM prompt with instructions
5. **Generation**: Generate answer using LLM
6. **Verification**: Check groundedness

**Hallucination Prevention**:

Implemented through:
- Explicit instructions in system prompt
- Temperature = 0 for deterministic output
- Context-only answering requirement
- Groundedness checking
- Source citation requirement

**Prompt Template**:
```
You are an academic course information assistant...

CRITICAL RULES:
1. Answer ONLY based on provided context
2. If information not in context, say "not available"
3. NEVER fabricate course names or codes
4. For trap questions, answer NO explicitly
...

CONTEXT:
[Retrieved chunks]

QUESTION:
[User query]
```

**Query Types Supported**:
1. Single department: Filtered retrieval
2. Cross-department: Query each dept separately
3. Topic-based: Semantic search
4. Counting: Count unique courses
5. Trap questions: Hallucination testing

### 6. Evaluation Framework

**Location**: `src/evaluation/`

**Metrics**:

1. **Retrieval Accuracy**:
   - Precision@K: Relevant retrieved / Total retrieved
   - Recall@K: Relevant retrieved / Total relevant
   - F1 Score: Harmonic mean of precision and recall

2. **Groundedness Score**:
   - Source citation presence
   - Course code mentions
   - Consistency with retrieved chunks

3. **Hallucination Rate**:
   - Trap question detection
   - Fabricated course detection
   - Inconsistency detection

**Evaluation Process**:
```python
from src.evaluation.evaluator import RAGEvaluator, GroundTruth

ground_truth = GroundTruth(
    query="What are ML courses?",
    expected_answer="...",
    relevant_course_codes=["SE420", "CE401"],
    department="Software Engineering",
    is_trap_question=False
)

evaluator = RAGEvaluator(pipeline)
result = evaluator.evaluate_query(ground_truth)
```

## Data Models

### CourseMetadata
```python
class CourseMetadata(BaseModel):
    department: str
    course_code: str
    course_name: str
    semester: Optional[int]
    type: str  # Mandatory/Elective
    ects: Optional[int]
    local_credits: Optional[int]
    prerequisites: Optional[List[str]]
    curriculum_year: Optional[int]
```

### Course
```python
class Course(BaseModel):
    metadata: CourseMetadata
    course_code: str
    course_name: str
    description: Optional[str]
    objectives: Optional[List[str]]
    weekly_topics: Optional[List[str]]
    learning_outcomes: Optional[List[str]]
```

### CourseChunk
```python
class CourseChunk(BaseModel):
    chunk_id: str
    content: str
    metadata: CourseMetadata
    chunk_type: str
    source_url: Optional[str]
```

### QueryResult
```python
class QueryResult(BaseModel):
    query: str
    answer: str
    retrieved_chunks: List[CourseChunk]
    sources: List[str]
    confidence: Optional[float]
    is_grounded: bool
```

## Configuration

### Environment Variables (.env)
```
OPENAI_API_KEY=...
VECTOR_STORE_TYPE=faiss
EMBEDDING_MODEL=text-embedding-3-small
LLM_MODEL=gpt-4-turbo-preview
LLM_TEMPERATURE=0.0
TOP_K_RESULTS=10
CHUNK_SIZE=500
CHUNK_OVERLAP=50
```

### Settings (config/settings.py)
- Department list
- Curriculum years
- Base URLs
- Department-specific URLs
- Data paths

## Performance Considerations

### Scraping
- Delay: 1 second between requests (configurable)
- Retry: 3 attempts with exponential backoff
- Rate limiting: Respect server limits

### Processing
- Batch size: 100 chunks for embedding
- Chunking: 500 chars with 50 overlap
- Memory: Process departments separately

### Retrieval
- Top-K: 10 results (adjustable)
- Filtering: Use metadata for efficiency
- Caching: Consider caching frequent queries

### LLM
- Temperature: 0.0 for consistency
- Max tokens: 2000
- Model: GPT-4 Turbo for best quality

## Error Handling

### Scraping Errors
- Network errors: Retry with backoff
- Parsing errors: Log and skip
- Missing fields: Use defaults

### Processing Errors
- Invalid data: Skip and log
- Empty chunks: Filter out
- Encoding issues: UTF-8 handling

### RAG Errors
- Empty retrieval: Return "not found"
- API errors: Retry or fallback
- Invalid input: Validate and sanitize

## Logging

Logs stored in `logs/`:
- `iue_rag_*.log`: All activity
- `errors_*.log`: Errors only

Log levels:
- DEBUG: Detailed debugging
- INFO: Normal operation
- WARNING: Issues that don't stop execution
- ERROR: Errors requiring attention

## Testing

### Unit Tests
```bash
pytest tests/
```

### Integration Tests
```bash
pytest tests/integration/
```

### Evaluation
```bash
python -m src.main eval
```

## Deployment Considerations

### Production Checklist
- [ ] API keys secured
- [ ] Error handling robust
- [ ] Logging configured
- [ ] Vector store backed up
- [ ] Rate limiting implemented
- [ ] Monitoring setup
- [ ] Documentation complete

### Scaling
- Distributed scraping: Multiple workers
- Vector store: Use Pinecone/Weaviate for cloud
- Caching: Redis for query cache
- Load balancing: Multiple API instances

## Maintenance

### Regular Tasks
- Update course data: Run scraper periodically
- Rebuild vector store: After data updates
- Monitor performance: Check logs and metrics
- Update ground truth: As curriculum changes

### Troubleshooting
- Check logs first
- Verify data pipeline order
- Test with simple queries
- Use evaluation to track quality
