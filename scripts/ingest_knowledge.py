"""
Quick ingestion script for medical knowledge base
Run from project root: python scripts/ingest_knowledge.py
"""
import sys
import os
import asyncio
from dotenv import load_dotenv

# Add project root and backend to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'backend'))

# Load environment variables from backend/.env
backend_env = os.path.join(project_root, 'backend', '.env')
if os.path.exists(backend_env):
    load_dotenv(backend_env)
    print(f"✓ Loaded environment from: {backend_env}")
else:
    print(f"⚠️  Warning: .env file not found at {backend_env}")

from ai.knowledge_base.ingestion.ingest_knowledge import ingest_knowledge_base, clear_knowledge_base


async def main():
    """Run ingestion"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest medical knowledge base")
    parser.add_argument("--clear", action="store_true", help="Clear existing knowledge before ingesting")
    args = parser.parse_args()
    
    print("=" * 60)
    print("MEDICAL KNOWLEDGE BASE INGESTION")
    print("=" * 60)
    
    if args.clear:
        print("\n⚠️  Clearing existing knowledge base...")
        await clear_knowledge_base()
    
    print("\n📚 Starting ingestion...")
    await ingest_knowledge_base()
    
    print("\n✅ Ingestion complete!")
    print("\nYou can now use RAG-enhanced chatbot.")


if __name__ == "__main__":
    asyncio.run(main())
