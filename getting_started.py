"""
Getting Started Example - Run this after setup to test the system
"""

print("="*80)
print("IUE RAG SYSTEM - GETTING STARTED")
print("="*80)

# Check if setup is complete
import os
from pathlib import Path

print("\n1. Checking setup...")

# Check if .env exists
if not Path(".env").exists():
    print("❌ .env file not found. Run: python setup.py")
    exit(1)
else:
    print("✓ .env file exists")

# Check if OpenAI key is set
from dotenv import load_dotenv
load_dotenv()

embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
llm_model = os.getenv("LLM_MODEL", "gpt-4-turbo-preview")

def is_ollama_model(model_name: str) -> bool:
    model_name = (model_name or "").strip().lower()
    return model_name.startswith(("llama", "mistral", "phi", "qwen", "gemma", "deepseek"))

needs_openai_key = ("text-embedding" in embedding_model) or (not is_ollama_model(llm_model))

if needs_openai_key:
    key = os.getenv("OPENAI_API_KEY")
    if not key or key == "your_openai_api_key_here":
        print("❌ OpenAI API key not configured in .env file")
        print("   Please edit .env and add your API key")
        exit(1)
    print("✓ OpenAI API key configured")
else:
    print("✓ OpenAI API key not required (local model mode)")

# Check if data directories exist
data_dirs = ["data/raw", "data/processed", "data/vector_store", "logs"]
for dir_path in data_dirs:
    if Path(dir_path).exists():
        print(f"✓ {dir_path} exists")
    else:
        print(f"⚠️  {dir_path} missing (will be created)")

print("\n2. Testing imports...")
try:
    from src.scrapers.ects_scraper import ECTSScraper
    from src.processing.pipeline import DataProcessor
    from src.embeddings.embedder import get_embedder
    from src.vectorstore.vector_store import get_vector_store
    from src.rag.pipeline import RAGPipeline
    from src.evaluation.evaluator import RAGEvaluator
    print("✓ All imports successful")
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("   Run: pip install -r requirements.txt")
    exit(1)

print("\n3. Testing embedder...")
try:
    from config.settings import EMBEDDING_MODEL
    # Auto-detect embedder type from model name
    if "sentence-transformers" in EMBEDDING_MODEL or "all-MiniLM" in EMBEDDING_MODEL:
        embedder = get_embedder("sentence-transformer", model_name=EMBEDDING_MODEL)
        print(f"✓ Using local embedder: {EMBEDDING_MODEL}")
    else:
        embedder = get_embedder("openai", model=EMBEDDING_MODEL)
        print(f"✓ Using OpenAI embedder: {EMBEDDING_MODEL}")
    
    test_embedding = embedder.embed_text("test")
    print(f"✓ Embedder working (dimension: {len(test_embedding)})")
except Exception as e:
    print(f"❌ Embedder error: {e}")
    exit(1)

print("\n4. Checking for existing data...")

# Check if we have processed data
processed_file = Path("data/processed/chunks_all.json")
if processed_file.exists():
    print("✓ Processed data found")
    
    # Check if vector store exists
    vector_store_path = Path("data/vector_store")
    if (vector_store_path / "faiss.index").exists() or (vector_store_path / "chroma.sqlite3").exists():
        print("✓ Vector store found")
        
        print("\n5. Testing RAG pipeline...")
        try:
            pipeline = RAGPipeline()
            print("✓ RAG pipeline initialized")
            
            print("\n6. Running test query...")
            test_query = "What courses are available?"
            result = pipeline.query(test_query, top_k=3)
            
            print(f"\nQuery: {test_query}")
            print(f"Answer: {result.answer[:200]}...")
            print(f"Retrieved: {len(result.retrieved_chunks)} chunks")
            print(f"Sources: {len(result.sources)} courses")
            
            print("\n" + "="*80)
            print("✅ SYSTEM IS READY!")
            print("="*80)
            print("\nNext steps:")
            print("  - Run: python -m src.main (interactive mode)")
            print("  - Or: python -m src.main query 'your question'")
            print("  - Or: python -m src.main eval (run evaluation)")
            
        except Exception as e:
            print(f"❌ Pipeline error: {e}")
            print("\nThis might be because:")
            print("  - Vector store is not built yet")
            print("  - Data is missing")
            print("\nRun the pipeline in order:")
            print("  1. python -m src.scrapers.main")
            print("  2. python -m src.processing.pipeline")
            print("  3. python -m src.vectorstore.build_db")
    else:
        print("⚠️  Vector store not found")
        print("\nRun: python -m src.vectorstore.build_db")
else:
    print("⚠️  No processed data found")
    print("\nYou need to run the data pipeline:")
    print("\nStep 1: Configure department URLs in config/settings.py")
    print("Step 2: Run scraper - python -m src.scrapers.main")
    print("Step 3: Run processor - python -m src.processing.pipeline")
    print("Step 4: Build vector DB - python -m src.vectorstore.build_db")
    print("\nNote: The scraper needs actual IUE ECTS URLs to work.")
    print("      Update config/settings.py with real URLs first.")

print("\n" + "="*80)
print("For more help, see:")
print("  - README.md: Project overview")
print("  - QUICKSTART.md: Step-by-step guide")
print("  - TECHNICAL_DOCS.md: Detailed documentation")
print("  - examples/usage_examples.py: Code examples")
print("="*80)
