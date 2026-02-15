#!/usr/bin/env python3
"""
Setup and run script for IUE RAG System
"""
import os
import sys
import subprocess
from pathlib import Path


def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")


def check_python_version():
    """Check if Python version is compatible"""
    print_section("Checking Python Version")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        sys.exit(1)
    
    print(f"✓ Python {version.major}.{version.minor}.{version.micro} detected")


def setup_environment():
    """Setup virtual environment and install dependencies"""
    print_section("Setting Up Environment")
    
    # Check if venv exists
    venv_path = Path("venv")
    
    if not venv_path.exists():
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✓ Virtual environment created")
    else:
        print("✓ Virtual environment already exists")
    
    # Determine pip path
    if sys.platform == "win32":
        pip_path = venv_path / "Scripts" / "pip"
    else:
        pip_path = venv_path / "bin" / "pip"
    
    # Install dependencies
    print("\nInstalling dependencies...")
    subprocess.run([str(pip_path), "install", "--upgrade", "pip"], check=True)
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], check=True)
    print("✓ Dependencies installed")


def setup_config():
    """Setup configuration file"""
    print_section("Setting Up Configuration")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("✓ .env file already exists")
        return
    
    if env_example.exists():
        print("Creating .env from .env.example...")
        with open(env_example, 'r') as src:
            content = src.read()
        
        with open(env_file, 'w') as dst:
            dst.write(content)
        
        print("✓ .env file created")
        print("\n⚠️  IMPORTANT: Edit .env file and add your OpenAI API key!")
        print("   OPENAI_API_KEY=your_key_here")
    else:
        print("❌ .env.example not found")


def create_directories():
    """Create necessary directories"""
    print_section("Creating Directories")
    
    directories = [
        "data/raw",
        "data/processed",
        "data/vector_store",
        "logs"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"✓ {dir_path}")


def show_next_steps():
    """Show next steps to user"""
    print_section("Setup Complete!")
    
    print("Next Steps:")
    print("\n1. Configure your API key:")
    print("   Edit .env file and add your OpenAI API key")
    
    print("\n2. Update department URLs:")
    print("   Edit config/settings.py and update DEPARTMENT_URLS with actual IUE ECTS URLs")
    
    print("\n3. Run the pipeline:")
    print("   a) Scrape data:")
    print("      python -m src.scrapers.main")
    
    print("\n   b) Process data:")
    print("      python -m src.processing.pipeline")
    
    print("\n   c) Build vector database:")
    print("      python -m src.vectorstore.build_db")
    
    print("\n   d) Run the system:")
    print("      python -m src.main")
    
    print("\n4. Or run in interactive mode:")
    print("   python -m src.main")
    
    print("\n5. Run evaluation:")
    print("   python -m src.main eval")
    
    print("\n" + "="*80)
    print("For more information, see README.md")
    print("="*80 + "\n")


def main():
    """Main setup function"""
    print("\n" + "="*80)
    print("  IUE ENGINEERING FACULTY RAG SYSTEM - SETUP")
    print("  Izmir University of Economics")
    print("="*80)
    
    try:
        check_python_version()
        create_directories()
        setup_environment()
        setup_config()
        show_next_steps()
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error during setup: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
