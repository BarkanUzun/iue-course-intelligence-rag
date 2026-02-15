# Frequently Asked Questions (FAQ)

## Setup & Installation

### Q: What are the system requirements?
**A:** 
- Python 3.8 or higher
- 4GB RAM minimum (8GB recommended)
- 2GB disk space for data and models
- Internet connection for API calls
- OpenAI API key (for GPT-4 and embeddings)

### Q: How do I get an OpenAI API key?
**A:**
1. Go to https://platform.openai.com
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy it to your `.env` file

### Q: Can I run this without OpenAI (for free)?
**A:** Partially. You can use:
- Sentence Transformers for embeddings (free, local)
- But you still need an LLM for answer generation
- Alternatives: Use local LLMs (Ollama, LM Studio) with code modifications

### Q: The setup script fails, what should I do?
**A:**
1. Check Python version: `python --version`
2. Ensure pip is updated: `pip install --upgrade pip`
3. Try installing dependencies manually: `pip install -r requirements.txt`
4. Check logs for specific error messages

## Data Collection

### Q: Where do I get the IUE course URLs?
**A:**
1. Visit https://ects.ieu.edu.tr
2. Navigate to Engineering Faculty
3. Find each department's curriculum page
4. Update `DEPARTMENT_URLS` in `config/settings.py`

### Q: The scraper isn't finding any courses, why?
**A:** Common issues:
1. **Wrong URLs**: Verify URLs in `config/settings.py`
2. **HTML Structure Changed**: Website layout may have changed
3. **CSS Selectors Wrong**: Adjust selectors in `ects_scraper.py`
4. **Network Issues**: Check internet connection
5. **Rate Limiting**: Add delay between requests

### Q: How do I customize the scraper for different HTML structure?
**A:** Edit `src/scrapers/ects_scraper.py`:
```python
# Find the right CSS selectors by inspecting the page
def extract_course_code(self, soup):
    # Adjust this selector
    code = self.safe_extract(soup, 'h1.course-code')
    return code
```

### Q: Can I scrape from multiple years (2020-2024)?
**A:** Yes, but you need separate URLs for each year:
```python
DEPARTMENT_URLS = {
    "Software Engineering": [
        "https://ects.ieu.edu.tr/.../2020",
        "https://ects.ieu.edu.tr/.../2021",
        # ... etc
    ]
}
```

## Data Processing

### Q: What is "chunking" and why is it needed?
**A:** Chunking splits long texts into smaller pieces because:
- Embedding models have token limits
- Smaller chunks = more precise retrieval
- Each chunk can be independently retrieved

### Q: How do I adjust chunk size?
**A:** In `.env`:
```
CHUNK_SIZE=500      # Characters per chunk
CHUNK_OVERLAP=50    # Overlap between chunks
```

### Q: Processing fails with encoding errors, what to do?
**A:** The system uses UTF-8. If issues persist:
1. Check your source data encoding
2. Try re-scraping with explicit UTF-8
3. Look for special characters in course descriptions

## Embeddings & Vector Store

### Q: Which embedding model should I use?
**A:**

| Model | Dimension | Cost | Speed | Quality |
|-------|-----------|------|-------|---------|
| OpenAI text-embedding-3-small | 1536 | $$ | Fast | High |
| OpenAI text-embedding-3-large | 3072 | $$$ | Medium | Highest |
| SBERT all-MiniLM-L6-v2 | 384 | Free | Very Fast | Good |

For academic use: Start with SBERT (free), upgrade to OpenAI if needed.

### Q: FAISS vs ChromaDB - which should I use?
**A:**

**Use FAISS if:**
- You want maximum speed
- Running locally
- Don't need complex filtering

**Use ChromaDB if:**
- You want persistence
- Need metadata filtering
- Want easier scaling later

### Q: Building vector DB is very slow, why?
**A:**
- **OpenAI API**: Rate limited to ~1000 requests/min
- **Solution**: Use batch processing (already implemented) or switch to SBERT
- **SBERT**: Much faster (10k+ per minute) but local CPU/GPU dependent

### Q: Vector store not found error?
**A:** Run the pipeline in order:
```bash
python -m src.scrapers.main          # 1. Scrape
python -m src.processing.pipeline    # 2. Process
python -m src.vectorstore.build_db   # 3. Build DB
```

## Querying & RAG

### Q: System says "not available" for courses that exist, why?
**A:**
1. **Not in vector store**: Course wasn't scraped or processed
2. **Poor retrieval**: Query doesn't match semantically
3. **Filter too strict**: Check department filters
4. **Chunks not indexed**: Rebuild vector database

### Q: How do I improve retrieval quality?
**A:**
1. Increase `TOP_K_RESULTS` in `.env`
2. Use better embedding model (OpenAI large)
3. Adjust chunking parameters
4. Add more course metadata

### Q: Answers are too generic/vague?
**A:**
1. Increase context: `TOP_K_RESULTS=15`
2. Use GPT-4 instead of GPT-3.5
3. Improve chunk quality (better descriptions)
4. Add more detailed prompts

### Q: How does hallucination prevention work?
**A:** Multiple layers:
1. **Explicit instructions**: "Only use provided context"
2. **Temperature 0**: Deterministic output
3. **Source citation**: Must reference sources
4. **Verification**: Post-generation checking
5. **Trap questions**: Test with fake queries

### Q: System generates wrong department names?
**A:**
- Departments are in prompt: System knows valid ones
- If wrong: Check retrieved chunks' metadata
- May indicate retrieval issue

## Evaluation

### Q: What do the evaluation metrics mean?
**A:**
- **Precision@K**: Of retrieved items, how many are relevant?
- **Recall@K**: Of relevant items, how many were retrieved?
- **F1 Score**: Harmonic mean of precision and recall
- **Groundedness**: Is answer based on retrieved context?
- **Hallucination Rate**: % of queries with fabricated info

### Q: How do I create ground truth data?
**A:**
```python
from src.evaluation.evaluator import GroundTruth

gt = GroundTruth(
    query="What is SE420 about?",
    expected_answer="Machine Learning course",
    relevant_course_codes=["SE420"],
    department="Software Engineering",
    is_trap_question=False
)
```

Manually verify against official curriculum.

### Q: My hallucination rate is high, how to fix?
**A:**
1. Check prompt instructions
2. Verify temperature = 0
3. Test with more trap questions
4. Review LLM model quality
5. Ensure proper context formatting

## Performance

### Q: Queries are slow (>10 seconds), why?
**A:**
- **LLM Generation**: GPT-4 can take 3-5 seconds
- **Solution**: Use GPT-3.5-turbo (faster, lower quality)
- **Network**: Check internet connection
- **Retrieval**: Usually not the bottleneck (<100ms)

### Q: Can I cache frequent queries?
**A:** Yes, add caching:
```python
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_query(query_str, dept):
    return pipeline.query(query_str, dept)
```

### Q: How to handle multiple concurrent users?
**A:**
1. Deploy as web service (Flask/FastAPI)
2. Use connection pooling
3. Implement request queuing
4. Consider API rate limits
5. Add caching layer (Redis)

## Errors & Troubleshooting

### Q: "Module not found" errors?
**A:**
```bash
# Activate virtual environment
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Q: OpenAI API errors?
**A:**
- **401 Unauthorized**: Check API key in `.env`
- **429 Rate Limit**: Slow down requests, wait
- **500 Server Error**: OpenAI issue, retry later

### Q: Out of memory errors?
**A:**
1. Process departments separately
2. Reduce batch size in embeddings
3. Use FAISS instead of loading all in memory
4. Close unused applications

### Q: Where are error logs?
**A:** Check `logs/` directory:
- `iue_rag_*.log`: All activity
- `errors_*.log`: Errors only

## Customization

### Q: How do I add more departments?
**A:**
1. Add to `DEPARTMENTS` in `config/settings.py`
2. Add URLs to `DEPARTMENT_URLS`
3. Re-run scraper and processing

### Q: Can I use a different LLM?
**A:** Yes, modify `src/rag/pipeline.py`:
```python
# Replace OpenAI client with your LLM
# Examples: Anthropic Claude, Cohere, Local models
```

### Q: How to add more metadata fields?
**A:**
1. Update `CourseMetadata` in `src/models/course.py`
2. Update scraper extraction
3. Rebuild database

### Q: Can I add a web interface?
**A:** Yes, create Flask/FastAPI app:
```python
from flask import Flask, request
from src.rag.pipeline import RAGPipeline

app = Flask(__name__)
pipeline = RAGPipeline()

@app.route('/query', methods=['POST'])
def query():
    q = request.json['query']
    result = pipeline.query(q)
    return result.model_dump()
```

## Academic & Compliance

### Q: Is this production-ready?
**A:** Yes for academic use. For production:
- Add authentication
- Implement monitoring
- Add rate limiting
- Deploy to cloud
- Add backup system

### Q: How to ensure no hallucination?
**A:** No system is 100%, but we:
1. Use temperature 0
2. Explicit prompt instructions
3. Source verification
4. Regular evaluation
5. Human review of outputs

### Q: Can I cite this system in my paper?
**A:** Yes, include:
- System description
- Architecture details
- Evaluation metrics
- Limitations
- Source code reference

### Q: Data privacy concerns?
**A:**
- Public IUE data: No privacy issues
- API calls: Check OpenAI privacy policy
- Local models: Complete privacy

## Best Practices

### Q: How often should I update the data?
**A:** Depends on curriculum changes:
- Before each semester: Recommended
- When courses added/removed: Required
- Weekly: Unnecessary

### Q: Backup strategy?
**A:**
```bash
# Backup data
tar -czf backup_$(date +%Y%m%d).tar.gz data/

# Backup vector store
cp -r data/vector_store backup_vectorstore/

# Version control code
git commit -am "Snapshot"
```

### Q: Testing strategy?
**A:**
1. Unit tests: `pytest tests/`
2. Integration: Test full pipeline
3. Evaluation: Run ground truth tests
4. User testing: Try diverse queries
5. Edge cases: Trap questions

## Getting Help

### Q: I followed all steps but still have issues, what now?
**A:**
1. Run diagnostics: `python getting_started.py`
2. Check logs in `logs/` directory
3. Review error messages carefully
4. Verify each pipeline step completed
5. Check documentation in order:
   - README.md
   - QUICKSTART.md
   - TECHNICAL_DOCS.md
   - This FAQ

### Q: Where can I find code examples?
**A:**
- `examples/usage_examples.py`: Comprehensive examples
- `getting_started.py`: Setup validation
- `run_pipeline.py`: Complete pipeline
- Individual module files: Docstrings

### Q: How to contribute improvements?
**A:**
1. Fork repository
2. Create feature branch
3. Test thoroughly
4. Document changes
5. Submit pull request

---

**Still have questions?**
- Check the logs: `logs/`
- Review code comments
- Inspect examples
- Run `python getting_started.py` for diagnostics
