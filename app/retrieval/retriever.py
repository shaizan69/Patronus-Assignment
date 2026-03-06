"""Retrieval system with semantic search and metadata filtering."""
from typing import List, Dict, Any, Optional
from app.retrieval.vector_store import VectorStore
from app.etl.embeddings import EmbeddingGenerator
from app.models.schemas import DocumentChunk, ChunkType
from app.config import settings
from app.utils.logging import logger


class Retriever:
    """Retrieval system for document chunks."""
    
    def __init__(self):
        """Initialize retriever."""
        self.vector_store = VectorStore()
        self.embedder = EmbeddingGenerator()
    
    def retrieve(
        self,
        query: str,
        top_k: int = None,
        chunk_type: Optional[ChunkType] = None,
        page_range: Optional[tuple] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant chunks for a query.
        
        Args:
            query: Search query
            top_k: Number of results to return
            chunk_type: Filter by chunk type (text/table)
            page_range: Optional (min_page, max_page) tuple
            
        Returns:
            List of retrieved chunks with metadata
        """
        # Generate query embedding
        query_embedding = self.embedder.generate_single_embedding(query)
        
        # Build metadata filter
        filter_metadata = None
        if chunk_type or page_range:
            filter_metadata = {}
            if chunk_type:
                filter_metadata["chunk_type"] = chunk_type.value
            if page_range:
                # ChromaDB doesn't support range queries directly
                # We'll filter after retrieval
                pass
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k or settings.TOP_K_RETRIEVAL,
            filter_metadata=filter_metadata
        )
        
        # Apply page range filter if needed
        if page_range:
            min_page, max_page = page_range
            results = [
                r for r in results
                if min_page <= r["metadata"]["page"] <= max_page
            ]
        
        logger.info(f"Retrieved {len(results)} chunks for query: {query[:50]}...")
        return results
    
    def retrieve_tables(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve table chunks specifically.
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            List of table chunks
        """
        return self.retrieve(query, top_k=top_k, chunk_type=ChunkType.TABLE)
    
    def retrieve_text(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve text chunks specifically.
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            List of text chunks
        """
        return self.retrieve(query, top_k=top_k, chunk_type=ChunkType.TEXT)

