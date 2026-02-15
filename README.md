# IUE Course Intelligence Pipeline

A production-focused RAG pipeline that scrapes IUE Engineering curriculum pages, builds a searchable vector index, and answers course-related questions with source-grounded responses.

## What It Does
- Scrapes course catalogs for four engineering departments.
- Cleans and chunks curriculum content for retrieval.
- Builds a FAISS or ChromaDB vector store.
- Runs retrieval + generation with OpenAI or local Ollama models.
- Provides CLI and Streamlit interfaces.

## Covered Departments
- Software Engineering
- Computer Engineering
- Electrical and Electronics Engineering
- Industrial Engineering

## Architecture
1. `src/scrapers/`: collect raw course data.
2. `src/processing/`: normalize text and generate chunks.
3. `src/vectorstore/`: build/search vector indexes.
4. `src/rag/`: retrieval + prompting + answer generation.
5. `src/main.py` and `src/ui/app.py`: CLI/UI interfaces.

## Requirements
- Python 3.10+
- Optional for local LLM mode: Ollama running locally
- Optional for OpenAI mode: `OPENAI_API_KEY`

## Quick Start

### 1) Clone and install
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2) Configure environment
```bash
cp .env.example .env
```

Choose one mode in `.env`:

- Local mode (no API key):
```env
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
LLM_MODEL=llama3.2:3b
```

- OpenAI mode:
```env
OPENAI_API_KEY=your_openai_api_key_here
EMBEDDING_MODEL=text-embedding-3-small
LLM_MODEL=gpt-4.1-mini
```

### 3) Run the pipeline
```bash
python -m src.scrapers.main
python -m src.processing.pipeline
python -m src.vectorstore.build_db
```

### 4) Ask questions
```bash
python -m src.main
# or
python -m src.main query "Which courses cover machine learning?"
```

### 5) (Optional) Streamlit UI
```bash
streamlit run src/ui/app.py
```

## Evaluation and Tests
```bash
python -m src.main eval
pytest tests -q
```

## Project Structure
```text
.
├── config/
├── data/
│   ├── raw/
│   ├── processed/
│   └── vector_store/
├── src/
│   ├── embeddings/
│   ├── evaluation/
│   ├── models/
│   ├── processing/
│   ├── rag/
│   ├── scrapers/
│   ├── ui/
│   ├── utils/
│   └── vectorstore/
├── tests/
├── .env.example
├── requirements.txt
└── run_pipeline.py
```

## Security Notes
- Never commit `.env`.
- Use `.env.example` for sharing configuration templates.
- Rotate API keys immediately if they were ever exposed.

## Additional Docs
- `QUICKSTART.md`
- `TECHNICAL_DOCS.md`
- `PROJECT_SUMMARY.md`
