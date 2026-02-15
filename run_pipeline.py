#!/usr/bin/env python3
"""
Complete pipeline runner - runs all steps in sequence
"""
import sys
import time
from pathlib import Path

def print_header(text):
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80 + "\n")

def print_step(number, text):
    print(f"\n{'─'*80}")
    print(f"  STEP {number}: {text}")
    print(f"{'─'*80}\n")

def check_prerequisites():
    """Check if prerequisites are met"""
    print_header("CHECKING PREREQUISITES")
    
    # Check .env
    if not Path(".env").exists():
        print("❌ .env file not found")
        print("   Run: python setup.py")
        return False
    print("✓ .env file exists")
    
    # Check model prerequisites (OpenAI only required if selected)
    from dotenv import load_dotenv
    import os
    load_dotenv()

    from config.settings import EMBEDDING_MODEL, LLM_MODEL

    def is_ollama_model(model_name: str) -> bool:
        model_name = (model_name or "").strip().lower()
        return model_name.startswith((
            "llama",
            "mistral",
            "phi",
            "qwen",
            "gemma",
            "deepseek",
        ))

    needs_openai_key = ("text-embedding" in (EMBEDDING_MODEL or "")) or (not is_ollama_model(LLM_MODEL))

    if needs_openai_key:
        key = os.getenv("OPENAI_API_KEY", "")
        if not key or "your_openai_api_key_here" in key:
            print("❌ OpenAI API key not configured (required for selected models)")
            print("   Either set OPENAI_API_KEY in .env or switch to local models:")
            print("   - EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2")
            print("   - LLM_MODEL=llama3.2:3b")
            return False
        print("✓ OpenAI API key configured")
    else:
        # Local-only mode: ensure Ollama is reachable.
        try:
            import requests
            requests.get("http://localhost:11434/api/tags", timeout=2)
            print("✓ Ollama running")
        except Exception:
            print("❌ Ollama not running")
            print("   Start it, then re-run this script:")
            print("   brew services start ollama")
            return False
    
    # Check URLs
    from config.settings import DEPARTMENT_URLS
    placeholder_found = False
    for dept, urls in DEPARTMENT_URLS.items():
        for url in urls:
            # Only warn on obvious placeholders, not on valid single-URL configs.
            if "type/read/id" in url or "example.com" in url:
                placeholder_found = True
                break
    
    if placeholder_found:
        print("⚠️  Department URLs may need updating")
        print("   Check config/settings.py DEPARTMENT_URLS")
        response = input("\n   Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return False
    print("✓ URLs configured")
    
    return True

def run_scraper():
    """Run the scraper"""
    print_step(1, "SCRAPING COURSE DATA")
    
    try:
        from src.scrapers.main import main as scraper_main
        scraper_main()
        print("\n✓ Scraping completed")
        return True
    except Exception as e:
        print(f"\n❌ Scraping failed: {e}")
        return False

def run_processor():
    """Run the data processor"""
    print_step(2, "PROCESSING DATA")
    
    try:
        from src.processing.pipeline import main as processor_main
        processor_main()
        print("\n✓ Processing completed")
        return True
    except Exception as e:
        print(f"\n❌ Processing failed: {e}")
        return False

def build_vector_db():
    """Build vector database"""
    print_step(3, "BUILDING VECTOR DATABASE")
    
    try:
        from src.vectorstore.build_db import main as builder_main
        builder_main()
        print("\n✓ Vector database built")
        return True
    except Exception as e:
        print(f"\n❌ Vector DB build failed: {e}")
        return False

def run_test_query():
    """Run a test query"""
    print_step(4, "TESTING SYSTEM")
    
    try:
        from src.rag.pipeline import RAGPipeline
        
        pipeline = RAGPipeline()
        result = pipeline.query("What courses are available?", top_k=3)
        
        print("Test Query: What courses are available?")
        print(f"\nAnswer: {result.answer[:200]}...")
        print(f"\nRetrieved: {len(result.retrieved_chunks)} chunks")
        print(f"Sources: {len(result.sources)} courses")
        
        print("\n✓ System test passed")
        return True
    except Exception as e:
        print(f"\n❌ System test failed: {e}")
        return False

def main():
    """Main pipeline runner"""
    print_header("IUE RAG SYSTEM - COMPLETE PIPELINE")
    
    print("This script will run the complete pipeline:")
    print("  1. Scrape course data from IUE ECTS")
    print("  2. Process and chunk the data")
    print("  3. Build vector database with embeddings")
    print("  4. Test the system with a sample query")
    
    print("\n⚠️  This may take 15-30 minutes depending on:")
    print("     - Number of courses")
    print("     - Network speed")
    print("     - API rate limits")
    
    response = input("\nContinue? (y/n): ")
    if response.lower() != 'y':
        print("\nAborted.")
        return
    
    # Check prerequisites
    if not check_prerequisites():
        print("\n❌ Prerequisites not met. Please fix and try again.")
        sys.exit(1)
    
    start_time = time.time()
    
    # Run pipeline steps
    steps = [
        ("Scraping", run_scraper),
        ("Processing", run_processor),
        ("Vector DB Build", build_vector_db),
        ("System Test", run_test_query)
    ]
    
    results = {}
    
    for step_name, step_func in steps:
        success = step_func()
        results[step_name] = success
        
        if not success:
            print(f"\n❌ Pipeline failed at: {step_name}")
            print("\nCompleted steps:")
            for name, result in results.items():
                status = "✓" if result else "✗"
                print(f"  {status} {name}")
            sys.exit(1)
        
        # Small delay between steps
        time.sleep(2)
    
    elapsed_time = time.time() - start_time
    
    # Summary
    print_header("PIPELINE COMPLETE!")
    
    print("All steps completed successfully:")
    for name in results.keys():
        print(f"  ✓ {name}")
    
    print(f"\nTotal time: {elapsed_time/60:.1f} minutes")
    
    print("\n" + "─"*80)
    print("NEXT STEPS")
    print("─"*80)
    
    print("\n1. Run interactive mode:")
    print("   python -m src.main")
    
    print("\n2. Run a direct query:")
    print("   python -m src.main query 'What are the AI courses?'")
    
    print("\n3. Run evaluation:")
    print("   python -m src.main eval")
    
    print("\n4. View examples:")
    print("   python examples/usage_examples.py")
    
    print("\n" + "="*80)
    print("System is ready for use!")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
