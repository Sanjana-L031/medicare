"""
Vector Store abstraction for semantic search
Supports MongoDB Atlas Vector Search
"""
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Abstract vector store for medical knowledge retrieval
    Uses MongoDB for storage and vector search
    """
    
    def __init__(self, collection):
        """
        Initialize vector store
        
        Args:
            collection: MongoDB collection for vector storage
        """
        self.collection = collection
    
    async def add_document(
        self,
        content: str,
        embedding: List[float],
        metadata: Dict,
        source: str,
        source_url: Optional[str] = None
    ) -> str:
        """
        Add a document with its embedding to the vector store
        
        Args:
            content: Document text content
            embedding: Vector embedding
            metadata: Additional metadata (title, category, etc.)
            source: Source name (MedlinePlus, NIH, etc.)
            source_url: URL to source document
            
        Returns:
            Document ID
        """
        try:
            document = {
                "content": content,
                "embedding": embedding,
                "metadata": metadata,
                "source": source,
                "source_url": source_url,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            result = await self.collection.insert_one(document)
            logger.info(f"Added document from {source}: {metadata.get('title', 'Untitled')}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Error adding document: {str(e)}")
            raise
    
    async def add_documents_batch(
        self,
        documents: List[Dict]
    ) -> List[str]:
        """
        Add multiple documents in batch
        
        Args:
            documents: List of document dictionaries with content, embedding, metadata, source
            
        Returns:
            List of document IDs
        """
        try:
            if not documents:
                return []
            
            # Add timestamps
            for doc in documents:
                doc["created_at"] = datetime.utcnow()
                doc["updated_at"] = datetime.utcnow()
            
            result = await self.collection.insert_many(documents)
            logger.info(f"Added {len(documents)} documents in batch")
            return [str(id) for id in result.inserted_ids]
            
        except Exception as e:
            logger.error(f"Error adding documents batch: {str(e)}")
            raise
    
    async def similarity_search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        min_score: float = 0.7,
        source_filter: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Perform similarity search using vector embeddings
        
        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            min_score: Minimum similarity score threshold
            source_filter: Optional list of sources to filter by
            
        Returns:
            List of relevant documents with scores
        """
        try:
            # Build aggregation pipeline for vector search
            pipeline = []
            
            # Add source filter if specified
            if source_filter:
                pipeline.append({
                    "$match": {"source": {"$in": source_filter}}
                })
            
            # For now, use simple cosine similarity calculation
            # In production with MongoDB Atlas, use $vectorSearch
            # This is a fallback implementation
            all_docs = await self.collection.find(
                {"source": {"$in": source_filter}} if source_filter else {}
            ).to_list(length=1000)
            
            # Calculate cosine similarity
            results = []
            for doc in all_docs:
                if "embedding" in doc:
                    score = self._cosine_similarity(query_embedding, doc["embedding"])
                    if score >= min_score:
                        results.append({
                            "content": doc["content"],
                            "metadata": doc.get("metadata", {}),
                            "source": doc["source"],
                            "source_url": doc.get("source_url"),
                            "score": float(score)
                        })
            
            # Sort by score and return top_k
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {str(e)}")
            return []
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            import numpy as np
            v1 = np.array(vec1)
            v2 = np.array(vec2)
            
            dot_product = np.dot(v1, v2)
            norm1 = np.linalg.norm(v1)
            norm2 = np.linalg.norm(v2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {str(e)}")
            return 0.0
    
    async def get_document_count(self) -> int:
        """Get total number of documents in vector store"""
        try:
            count = await self.collection.count_documents({})
            return count
        except Exception as e:
            logger.error(f"Error getting document count: {str(e)}")
            return 0
    
    async def get_sources_stats(self) -> Dict[str, int]:
        """Get statistics about documents per source"""
        try:
            pipeline = [
                {"$group": {"_id": "$source", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            
            results = await self.collection.aggregate(pipeline).to_list(length=100)
            return {item["_id"]: item["count"] for item in results}
            
        except Exception as e:
            logger.error(f"Error getting source stats: {str(e)}")
            return {}
    
    async def clear_source(self, source: str) -> int:
        """
        Clear all documents from a specific source
        
        Args:
            source: Source name to clear
            
        Returns:
            Number of documents deleted
        """
        try:
            result = await self.collection.delete_many({"source": source})
            logger.info(f"Cleared {result.deleted_count} documents from source: {source}")
            return result.deleted_count
        except Exception as e:
            logger.error(f"Error clearing source: {str(e)}")
            return 0
