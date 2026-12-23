"""
Document processing for medical knowledge ingestion
Handles text extraction, chunking, and preprocessing
"""
import re
import logging
from typing import List, Dict
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DocumentChunk:
    """Represents a chunk of a document"""
    content: str
    metadata: Dict
    source: str
    source_url: str = None


class DocumentProcessor:
    """
    Process medical documents for vector storage
    """
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize document processor
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Overlap between chunks for context preservation
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def process_document(
        self,
        content: str,
        metadata: Dict,
        source: str,
        source_url: str = None
    ) -> List[DocumentChunk]:
        """
        Process a document into chunks
        
        Args:
            content: Document text
            metadata: Document metadata (title, category, etc.)
            source: Source name
            source_url: URL to source
            
        Returns:
            List of document chunks
        """
        # Clean text
        cleaned_text = self._clean_text(content)
        
        # Split into chunks
        chunks = self._chunk_text(cleaned_text)
        
        # Create DocumentChunk objects
        document_chunks = []
        for i, chunk_text in enumerate(chunks):
            chunk_metadata = metadata.copy()
            chunk_metadata["chunk_index"] = i
            chunk_metadata["total_chunks"] = len(chunks)
            
            document_chunks.append(DocumentChunk(
                content=chunk_text,
                metadata=chunk_metadata,
                source=source,
                source_url=source_url
            ))
        
        logger.info(f"Processed document into {len(document_chunks)} chunks: {metadata.get('title', 'Untitled')}")
        return document_chunks
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:()\-\']', ' ', text)
        
        # Remove multiple spaces
        text = re.sub(r' +', ' ', text)
        
        return text.strip()
    
    def _chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Input text
            
        Returns:
            List of text chunks
        """
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings near the chunk boundary
                sentence_end = max(
                    text.rfind('. ', start, end),
                    text.rfind('! ', start, end),
                    text.rfind('? ', start, end)
                )
                
                if sentence_end > start:
                    end = sentence_end + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - self.chunk_overlap
        
        return chunks
    
    def extract_key_terms(self, text: str) -> List[str]:
        """
        Extract key medical terms from text
        Simple keyword extraction for now
        
        Args:
            text: Input text
            
        Returns:
            List of key terms
        """
        # Common medical terms to look for
        medical_keywords = [
            "diabetes", "hypertension", "heart", "blood pressure",
            "cholesterol", "cancer", "treatment", "medication",
            "symptom", "diagnosis", "therapy", "disease",
            "infection", "virus", "bacteria", "immune"
        ]
        
        text_lower = text.lower()
        found_terms = []
        
        for keyword in medical_keywords:
            if keyword in text_lower:
                found_terms.append(keyword)
        
        return found_terms
