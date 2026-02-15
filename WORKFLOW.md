# System Workflow & Architecture

## Complete Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PHASE 1: DATA COLLECTION                         │
└─────────────────────────────────────────────────────────────────────────┘

    Official IUE ECTS Website
    https://ects.ieu.edu.tr
              │
              ▼
    ┌─────────────────┐
    │  Web Scraper    │  ← config/settings.py (DEPARTMENT_URLS)
    │  (Beautiful-    │
    │   Soup)         │
    └────────┬────────┘
              │
              ├─ Software Engineering courses
              ├─ Computer Engineering courses
              ├─ Electrical & Electronics courses
              └─ Industrial Engineering courses
              │
              ▼
    ┌─────────────────┐
    │  Raw JSON Data  │  → data/raw/[department]/courses_latest.json
    │  Per Department │
    └─────────────────┘
         - Course codes
         - Course names
         - Descriptions
         - Objectives
         - Weekly topics
         - ECTS credits
         - Prerequisites

┌─────────────────────────────────────────────────────────────────────────┐
│                       PHASE 2: DATA PROCESSING                          │
└─────────────────────────────────────────────────────────────────────────┘

    data/raw/courses.json
              │
              ▼
    ┌─────────────────┐
    │  Text Cleaner   │
    └────────┬────────┘
              │ - Remove HTML tags
              │ - Normalize whitespace
              │ - Standardize codes
              ▼
    ┌─────────────────┐
    │  Text Chunker   │
    └────────┬────────┘
              │ - Description chunks (500 chars)
              │ - Objectives (grouped)
              │ - Weekly topics (4 weeks/chunk)
              ▼
    ┌─────────────────┐
    │ Metadata        │
    │ Attachment      │
    └────────┬────────┘
              │ - Add department
              │ - Add course code
              │ - Add semester
              │ - Add type (M/E)
              ▼
    ┌─────────────────┐
    │ Processed JSON  │  → data/processed/chunks_all.json
    └─────────────────┘
         [
           {
             "chunk_id": "SE420_description_0",
             "content": "This course...",
             "metadata": {
               "department": "Software Engineering",
               "course_code": "SE420",
               ...
             }
           }
         ]

┌─────────────────────────────────────────────────────────────────────────┐
│                    PHASE 3: VECTOR DATABASE BUILD                       │
└─────────────────────────────────────────────────────────────────────────┘

    data/processed/chunks_all.json
              │
              ▼
    ┌─────────────────┐
    │  Embedder       │  ← OpenAI API / Sentence Transformers
    │  (OpenAI or     │
    │   SBERT)        │
    └────────┬────────┘
              │ - Batch processing (100 chunks)
              │ - Generate vectors (1536d or 384d)
              ▼
    ┌─────────────────┐
    │  Vector Store   │  ← FAISS or ChromaDB
    │  (FAISS/        │
    │   ChromaDB)     │
    └────────┬────────┘
              │ - Store embeddings
              │ - Store metadata
              │ - Create index
              ▼
    ┌─────────────────┐
    │ Vector Database │  → data/vector_store/
    └─────────────────┘
         - faiss.index (vectors)
         - chunks.pkl (metadata)
         - Queryable by similarity

┌─────────────────────────────────────────────────────────────────────────┐
│                       PHASE 4: QUERY PROCESSING                         │
└─────────────────────────────────────────────────────────────────────────┘

    User Query: "What are the AI courses?"
              │
              ▼
    ┌─────────────────┐
    │ Query Embedder  │
    └────────┬────────┘
              │ - Convert to embedding
              ▼
    ┌─────────────────┐
    │ Vector Search   │
    │ (Similarity)    │
    └────────┬────────┘
              │ - Top-K retrieval (K=10)
              │ - Apply filters (dept, type)
              ▼
    ┌─────────────────┐
    │ Retrieved       │
    │ Chunks          │
    └────────┬────────┘
              │ - Relevant course chunks
              │ - With metadata
              ▼
    ┌─────────────────┐
    │ Context Builder │
    └────────┬────────┘
              │ - Format chunks
              │ - Add source citations
              ▼
    ┌─────────────────┐
    │ Prompt Creator  │
    └────────┬────────┘
              │ - Add instructions
              │ - Add hallucination prevention
              │ - Add context
              ▼
    ┌─────────────────┐
    │ LLM Generation  │  ← OpenAI GPT-4
    │ (GPT-4)         │
    └────────┬────────┘
              │ - Temperature = 0
              │ - Max tokens = 2000
              ▼
    ┌─────────────────┐
    │ Answer          │
    └────────┬────────┘
              │
              ▼
    ┌─────────────────┐
    │ Groundedness    │
    │ Check           │
    └────────┬────────┘
              │ - Verify citations
              │ - Check for fabrications
              ▼
    ┌─────────────────┐
    │ Final Answer    │  → User
    └─────────────────┘
         + Sources
         + Confidence
         + Grounded flag

┌─────────────────────────────────────────────────────────────────────────┐
│                        PHASE 5: EVALUATION                              │
└─────────────────────────────────────────────────────────────────────────┘

    Ground Truth Dataset
              │
              ▼
    ┌─────────────────┐
    │ For each query: │
    │                 │
    │ 1. Run RAG      │
    │ 2. Check        │
    │    retrieval    │
    │ 3. Check        │
    │    grounded     │
    │ 4. Detect       │
    │    hallucination│
    └────────┬────────┘
              │
              ▼
    ┌─────────────────┐
    │ Metrics         │
    └─────────────────┘
         - Precision@10
         - Recall@10
         - F1 Score
         - Groundedness
         - Hallucination Rate
              │
              ▼
    ┌─────────────────┐
    │ Results JSON    │  → data/evaluation_results.json
    └─────────────────┘
```

## Data Flow Examples

### Example 1: Simple Query

```
User Input: "What is SE420 about?"
     │
     ▼
Query Embedding: [0.123, -0.456, ...]
     │
     ▼
Vector Search: Find top 10 similar chunks
     │
     ├─ SE420_description_0 (score: 0.95)
     ├─ SE420_objectives_0 (score: 0.88)
     └─ SE420_weekly_topics_0 (score: 0.82)
     │
     ▼
Context: "SE420 - Machine Learning
          This course covers fundamental concepts..."
     │
     ▼
Prompt: "You are an academic assistant...
         CONTEXT: [above]
         QUESTION: What is SE420 about?"
     │
     ▼
LLM Response: "SE420 is Machine Learning course that covers..."
     │
     ▼
Verification: ✓ Mentions SE420, ✓ Uses context, ✓ No fabrication
     │
     ▼
Output: Answer + [Source: SE420 - Machine Learning]
```

### Example 2: Cross-Department Query

```
User Input: "Which departments teach AI?"
     │
     ▼
Query Embedding: [0.234, -0.567, ...]
     │
     ├─ Filter: Software Engineering
     │   └─ Retrieve top 10
     │
     ├─ Filter: Computer Engineering
     │   └─ Retrieve top 10
     │
     ├─ Filter: Electrical & Electronics
     │   └─ Retrieve top 10
     │
     └─ Filter: Industrial Engineering
         └─ Retrieve top 10
     │
     ▼
Aggregate Results per Department
     │
     ▼
Generate Answer for Each Department
     │
     ▼
Combine: "Software Engineering: SE420 (AI), SE421 (Deep Learning)
          Computer Engineering: CE401 (AI Fundamentals)
          Electrical & Electronics: None found
          Industrial Engineering: None found"
```

### Example 3: Trap Question (Hallucination Test)

```
User Input: "Does IE have quantum computing course?"
     │
     ▼
Query Embedding: [0.345, -0.678, ...]
     │
     ▼
Vector Search with Filter: department="Industrial Engineering"
     │
     └─ Results: 0 relevant chunks (low similarity)
     │
     ▼
Context: "No relevant course information found for
          'quantum computing' in Industrial Engineering"
     │
     ▼
Prompt: "CRITICAL: Answer ONLY from context.
         If not in context, say 'not available'
         CONTEXT: [empty/irrelevant]
         QUESTION: Does IE have quantum computing?"
     │
     ▼
LLM Response: "There is no quantum computing course
               in Industrial Engineering curriculum"
     │
     ▼
Verification: ✓ Negative response, ✓ No fabrication
     │
     ▼
Output: "NO - not available in curriculum"
         Hallucination: False ✓
```

## Component Interactions

```
┌────────────────────────────────────────────────────────┐
│                    USER INTERFACE                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│  │   CLI    │  │   API    │  │ Examples │            │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘            │
└───────┼────────────┼─────────────┼──────────────────┘
        │            │             │
        └────────────┴─────────────┘
                     │
        ┌────────────▼────────────┐
        │     RAG PIPELINE        │
        │  ┌──────────────────┐   │
        │  │ Query Processing │   │
        │  └────────┬─────────┘   │
        │           │             │
        │  ┌────────▼─────────┐   │
        │  │   Retrieval      │   │
        │  └────────┬─────────┘   │
        │           │             │
        │  ┌────────▼─────────┐   │
        │  │   Generation     │   │
        │  └────────┬─────────┘   │
        └───────────┼─────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
┌───────▼────────┐    ┌────────▼────────┐
│ VECTOR STORE   │    │   LLM SERVICE   │
│ ┌────────────┐ │    │ ┌────────────┐  │
│ │   FAISS    │ │    │ │  OpenAI    │  │
│ │     or     │ │    │ │   GPT-4    │  │
│ │  ChromaDB  │ │    │ └────────────┘  │
│ └────────────┘ │    └─────────────────┘
└────────────────┘
        │
        ▼
┌────────────────┐
│  EMBEDDINGS    │
│ ┌────────────┐ │
│ │  OpenAI or │ │
│ │   SBERT    │ │
│ └────────────┘ │
└────────────────┘
        │
        ▼
┌────────────────┐
│  DATA LAYER    │
│ ┌────────────┐ │
│ │   Chunks   │ │
│ │  Metadata  │ │
│ └────────────┘ │
└────────────────┘
```

## System States

```
State 1: Fresh Installation
├─ Code: ✓
├─ Dependencies: ✓ (after setup.py)
├─ Config: ✓ (needs API key)
├─ Data: ✗
└─ Vector DB: ✗

State 2: After Scraping
├─ Code: ✓
├─ Dependencies: ✓
├─ Config: ✓
├─ Data: ✓ (raw JSON)
└─ Vector DB: ✗

State 3: After Processing
├─ Code: ✓
├─ Dependencies: ✓
├─ Config: ✓
├─ Data: ✓ (raw + processed)
└─ Vector DB: ✗

State 4: Production Ready
├─ Code: ✓
├─ Dependencies: ✓
├─ Config: ✓
├─ Data: ✓ (raw + processed)
└─ Vector DB: ✓
    → Can now query!
```

## Error Handling Flow

```
Error Occurs
     │
     ├─ Scraping Error
     │   ├─ Network issue → Retry with backoff
     │   ├─ Parse error → Log and skip
     │   └─ Missing field → Use default
     │
     ├─ Processing Error
     │   ├─ Invalid data → Skip and log
     │   ├─ Encoding issue → UTF-8 conversion
     │   └─ Empty chunk → Filter out
     │
     ├─ Embedding Error
     │   ├─ API error → Retry
     │   ├─ Rate limit → Wait and retry
     │   └─ Empty text → Return zero vector
     │
     └─ RAG Error
         ├─ Empty retrieval → "Not found" response
         ├─ LLM API error → Retry or fallback
         └─ Invalid query → Sanitize and retry
```

This workflow document provides a complete visual representation of how data flows through the entire system from scraping to answer generation.
