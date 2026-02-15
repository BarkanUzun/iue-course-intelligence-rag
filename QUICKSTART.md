# Quick Start Guide

## Overview
This guide will help you get the IUE RAG-based Course Intelligence System up and running quickly.

## Prerequisites
- Python 3.8 or higher
- OpenAI API key
- Internet connection for scraping IUE ECTS website

## Installation

### 1. Setup Environment

Run the setup script:
```bash
python setup.py
```

This will:
- Check Python version
- Create virtual environment
- Install all dependencies
- Create necessary directories
- Generate .env file

### 2. Configure API Key

Edit `.env` file and add your OpenAI API key:
```
OPENAI_API_KEY=your_actual_api_key_here
```

### 3. Update Department URLs

Edit `config/settings.py` and update the `DEPARTMENT_URLS` dictionary with actual IUE ECTS URLs for each department.

Example:
```python
DEPARTMENT_URLS = {
    "Software Engineering": [
        "https://ects.ieu.edu.tr/en/curriculum/software-engineering"
    ],
    # ... add other departments
}
```

## Running the System

### Step 1: Scrape Course Data

```bash
python -m src.scrapers.main
```

This will:
- Scrape all course pages from IUE ECTS
- Save raw data to `data/raw/`
- Generate scraping summary

### Step 2: Process Data

```bash
python -m src.processing.pipeline
```

This will:
- Clean HTML and text
- Normalize course information
- Chunk content semantically
- Save processed data to `data/processed/`

### Step 3: Build Vector Database

```bash
python -m src.vectorstore.build_db
```

This will:
- Generate embeddings for all chunks
- Build FAISS or ChromaDB vector store
- Save to `data/vector_store/`

### Step 4: Query the System

#### Interactive Mode
```bash
python -m src.main
```

Then use commands like:
```
query What are the AI courses?
dept Software Engineering What is SE420 about?
cross Which departments teach machine learning?
topic data structures
count programming
eval
```

#### Command Line Mode
```bash
# Single query
python -m src.main query "What is machine learning course about?"

# Run evaluation
python -m src.main eval
```

## Example Queries

### Single Department
```
dept Software Engineering What are the machine learning courses?
```

### Cross-Department
```
cross Which departments offer artificial intelligence courses?
```

### Topic Search
```
topic algorithms
```

### Counting
```
count elective courses
```

### Trap Question (Hallucination Test)
```
query Does Industrial Engineering have a course on quantum computing?
```

Expected answer: Should say NO or "not available"

## Troubleshooting

### Issue: OpenAI API Error
**Solution**: Check your API key in `.env` file

### Issue: No courses found
**Solution**: 
1. Verify department URLs in `config/settings.py`
2. Check scraping logs in `logs/`
3. Ensure internet connection

### Issue: Import errors
**Solution**: Make sure you activated the virtual environment:
```bash
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows
```

### Issue: Vector store not found
**Solution**: Run the pipeline in order:
1. Scraping
2. Processing
3. Vector DB building

## Configuration Options

### Embeddings
In `.env`, choose embedding model:
```
# OpenAI
EMBEDDING_MODEL=text-embedding-3-small

# Or Sentence Transformers (local, free)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

### Vector Store
Choose between FAISS (local) or ChromaDB:
```
VECTOR_STORE_TYPE=faiss
# or
VECTOR_STORE_TYPE=chromadb
```

### Retrieval
Adjust retrieval parameters:
```
TOP_K_RESULTS=10
CHUNK_SIZE=500
CHUNK_OVERLAP=50
```

## File Structure

```
Se420project0/
├── src/
│   ├── scrapers/       # Web scraping
│   ├── processing/     # Data cleaning & chunking
│   ├── embeddings/     # Embedding generation
│   ├── vectorstore/    # Vector database
│   ├── rag/           # RAG pipeline
│   ├── evaluation/    # Evaluation framework
│   └── main.py        # Main interface
├── data/
│   ├── raw/           # Scraped data
│   ├── processed/     # Processed chunks
│   └── vector_store/  # Vector database
├── config/            # Configuration
├── logs/              # Application logs
└── examples/          # Usage examples
```

## Next Steps

1. **Customize Scrapers**: Adjust scraping logic in `src/scrapers/ects_scraper.py` based on actual IUE ECTS HTML structure

2. **Fine-tune Chunking**: Modify chunking parameters in `config/settings.py` for optimal retrieval

3. **Create Ground Truth**: Add real test cases in `src/evaluation/evaluator.py` based on actual curriculum

4. **Expand Evaluation**: Add more evaluation metrics and test cases

## Support

For issues or questions:
- Check logs in `logs/` directory
- Review `README.md` for detailed documentation
- Inspect example code in `examples/usage_examples.py`

## Academic Usage

This system is designed for academic research and evaluation. Ensure:
- All data comes from official IUE sources
- No fabricated information
- Proper citation of sources
- Hallucination prevention is active
