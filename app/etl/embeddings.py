"""Embedding generation for document chunks."""
from typing import List, Union
import numpy as np
from app.config import settings
from app.utils.logging import logger
from app.models.schemas import DocumentChunk


class EmbeddingGenerator:
    """Generates embeddings for document chunks."""
    
    def __init__(self, model_name: str = None):
        """Initialize embedding generator.
        
        Args:
            model_name: Name of embedding model to use
        """
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the embedding model."""
        if self.model_name == "text-embedding-3-small":
            # OpenAI embeddings
            try:
                from openai import OpenAI
                api_key = settings.OPENAI_API_KEY
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not set")
                self.client = OpenAI(api_key=api_key)
                self.dimension = 1536
                logger.info("Initialized OpenAI text-embedding-3-small")
            except ImportError:
                raise ImportError("openai package required for text-embedding-3-small")
        elif self.model_name == "bge-large-en":
            # BGE embeddings (local)
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer('BAAI/bge-large-en-v1.5')
                self.dimension = 1024
                logger.info("Initialized BGE-large-en model")
            except ImportError:
                raise ImportError("sentence-transformers package required for bge-large-en")
        else:
            raise ValueError(f"Unsupported embedding model: {self.model_name}")
    
    def generate_embeddings(self, chunks: List[DocumentChunk]) -> List[List[float]]:
        """Generate embeddings for document chunks.
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            List of embedding vectors
        """
        texts = [chunk.text for chunk in chunks]
        
        if self.model_name == "text-embedding-3-small":
            embeddings = self._generate_openai_embeddings(texts)
        else:
            embeddings = self._generate_bge_embeddings(texts)
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        return embeddings
    
    def _generate_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenAI API.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        
        # Batch process (OpenAI supports up to 2048 texts per request)
        batch_size = 100
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = self.client.embeddings.create(
                    model=self.model_name,
                    input=batch
                )
                # Handle both old (1.x) and new (2.x) API response formats
                if hasattr(response, 'data'):
                    batch_embeddings = [item.embedding for item in response.data]
                else:
                    # New API format
                    batch_embeddings = [item.embedding for item in response]
                embeddings.extend(batch_embeddings)
            except Exception as e:
                logger.error(f"Error generating OpenAI embeddings: {e}")
                raise
        
        return embeddings
    
    def _generate_bge_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using BGE model.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = self.model.encode(texts, show_progress_bar=True)
        return embeddings.tolist()
    
    def generate_single_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        if self.model_name == "text-embedding-3-small":
            response = self.client.embeddings.create(
                model=self.model_name,
                input=[text]
            )
            return response.data[0].embedding
        else:
            embedding = self.model.encode([text])
            return embedding[0].tolist()

