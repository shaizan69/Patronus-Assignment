"""Vector store implementation using ChromaDB."""
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from pathlib import Path
from app.models.schemas import DocumentChunk
from app.config import settings
from app.utils.logging import logger


class VectorStore:
    """Vector database for storing and retrieving document chunks."""
    
    def __init__(self, db_path: str = None, collection_name: str = None):
        """Initialize vector store.
        
        Args:
            db_path: Path to ChromaDB database
            collection_name: Name of the collection
        """
        self.db_path = Path(db_path or settings.CHROMA_DB_PATH)
        self.collection_name = collection_name or settings.COLLECTION_NAME
        
        # Create directory if needed
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Loaded existing collection: {self.collection_name}")
        except Exception:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Cyber Ireland 2022 Report"}
            )
            logger.info(f"Created new collection: {self.collection_name}")
    
    def store_chunks(self, chunks: List[DocumentChunk], embeddings: List[List[float]]):
        """Store document chunks with embeddings.
        
        Args:
            chunks: List of DocumentChunk objects
            embeddings: List of embedding vectors
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings must have same length")
        
        # Prepare data for ChromaDB
        ids = [chunk.chunk_id or f"chunk_{i}" for i, chunk in enumerate(chunks)]
        texts = [chunk.text for chunk in chunks]
        metadatas = []
        
        for chunk in chunks:
            metadata = {
                "page": chunk.page,
                "source": chunk.source,
                "chunk_type": chunk.chunk_type.value,
            }
            if chunk.section_title:
                metadata["section_title"] = chunk.section_title
            if chunk.table_metadata:
                # Store table metadata as JSON string
                import json
                metadata["table_metadata"] = json.dumps(chunk.table_metadata)
            
            metadatas.append(metadata)
        
        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        
        logger.info(f"Stored {len(chunks)} chunks in vector store")
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of search results with chunks and metadata
        """
        top_k = top_k or settings.TOP_K_RETRIEVAL
        
        # Build where clause for filtering
        where = None
        if filter_metadata:
            where = filter_metadata
        
        # Perform search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where
        )
        
        # Format results
        formatted_results = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                result = {
                    "chunk_id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else None
                }
                
                # Parse table metadata if present
                if "table_metadata" in result["metadata"]:
                    import json
                    try:
                        result["metadata"]["table_metadata"] = json.loads(
                            result["metadata"]["table_metadata"]
                        )
                    except json.JSONDecodeError:
                        pass
                
                formatted_results.append(result)
        
        return formatted_results
    
    def get_chunk_count(self) -> int:
        """Get total number of chunks in the collection."""
        return self.collection.count()
    
    def clear_collection(self):
        """Clear all chunks from the collection."""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Cyber Ireland 2022 Report"}
            )
            logger.info("Cleared collection")
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")

