"""
Knowledge base ingestion script
Processes medical documents and adds them to the vector store
"""
import asyncio
import logging
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from ai.knowledge_base.ingestion.document_processor import DocumentProcessor
from ai.knowledge_base.embeddings.embedding_service import embedding_service
from ai.knowledge_base.retrieval.vector_store import VectorStore
from ai.knowledge_base.ingestion.sources.medlineplus_scraper import (
    get_sample_medical_knowledge,
    get_emergency_knowledge
)
from backend.app.core.database import connect_to_mongo, get_database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def ingest_knowledge_base():
    """
    Main ingestion function
    Processes all medical knowledge and adds to vector store
    """
    logger.info("Starting knowledge base ingestion...")
    
    # Connect to MongoDB
    await connect_to_mongo()
    db = get_database()
    knowledge_collection = db.medical_knowledge
    
    # Initialize components
    processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
    vector_store = VectorStore(knowledge_collection)
    
    # Get sample medical knowledge
    medical_docs = get_sample_medical_knowledge()
    emergency_docs = get_emergency_knowledge()
    all_docs = medical_docs + emergency_docs
    
    logger.info(f"Processing {len(all_docs)} documents...")
    
    # Process each document
    total_chunks = 0
    documents_to_insert = []
    
    for doc in all_docs:
        # Process document into chunks
        chunks = processor.process_document(
            content=doc["content"],
            metadata={
                "title": doc["title"],
                "category": doc["category"],
                "keywords": doc["keywords"]
            },
            source=doc["source"],
            source_url=doc.get("source_url")
        )
        
        # Generate embeddings for each chunk
        for chunk in chunks:
            embedding = embedding_service.generate_embedding(chunk.content)
            
            documents_to_insert.append({
                "content": chunk.content,
                "embedding": embedding,
                "metadata": chunk.metadata,
                "source": chunk.source,
                "source_url": chunk.source_url
            })
            
            total_chunks += 1
    
    # Insert all documents in batch
    if documents_to_insert:
        await vector_store.add_documents_batch(documents_to_insert)
        logger.info(f"Successfully ingested {total_chunks} chunks from {len(all_docs)} documents")
    
    # Display statistics
    count = await vector_store.get_document_count()
    sources = await vector_store.get_sources_stats()
    
    logger.info(f"\nKnowledge Base Statistics:")
    logger.info(f"Total chunks: {count}")
    logger.info(f"Sources:")
    for source, count in sources.items():
        logger.info(f"  - {source}: {count} chunks")
    
    logger.info("\nKnowledge base ingestion complete!")


async def clear_knowledge_base():
    """Clear all documents from knowledge base"""
    logger.info("Clearing knowledge base...")
    
    await connect_to_mongo()
    db = get_database()
    knowledge_collection = db.medical_knowledge
    
    result = await knowledge_collection.delete_many({})
    logger.info(f"Deleted {result.deleted_count} documents")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Medical knowledge base ingestion")
    parser.add_argument("--clear", action="store_true", help="Clear knowledge base before ingesting")
    args = parser.parse_args()
    
    async def main():
        if args.clear:
            await clear_knowledge_base()
        await ingest_knowledge_base()
    
    asyncio.run(main())
