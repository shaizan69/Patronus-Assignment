"""Complete ETL pipeline for PDF ingestion."""
from pathlib import Path
from typing import List
from app.etl.extract_pdf import PDFExtractor
from app.etl.chunking import DocumentChunker
from app.etl.embeddings import EmbeddingGenerator
from app.retrieval.vector_store import VectorStore
from app.models.schemas import DocumentChunk
from app.config import settings
from app.utils.logging import logger


class ETLPipeline:
    """Complete ETL pipeline for processing PDF documents."""
    
    def __init__(self, pdf_path: str = None):
        """Initialize ETL pipeline.
        
        Args:
            pdf_path: Path to PDF file
        """
        self.pdf_path = pdf_path or settings.PDF_PATH
        self.extractor = None
        self.chunker = DocumentChunker()
        self.embedder = EmbeddingGenerator()
        self.vector_store = VectorStore()
    
    def run(self) -> int:
        """Execute the complete ETL pipeline.
        
        Returns:
            Number of chunks stored
        """
        logger.info("Starting ETL pipeline")
        
        try:
            # Step 1: Extract
            logger.info("Step 1: Extracting PDF content")
            self.extractor = PDFExtractor(self.pdf_path)
            text_pages = self.extractor.extract_text_by_page()
            tables = self.extractor.extract_tables_by_page()
            
            # Step 2: Transform and Chunk
            logger.info("Step 2: Chunking documents")
            text_chunks = self.chunker.chunk_text_pages(text_pages)
            table_chunks = self.chunker.chunk_tables(tables)
            all_chunks = text_chunks + table_chunks
            
            logger.info(f"Created {len(all_chunks)} total chunks ({len(text_chunks)} text, {len(table_chunks)} table)")
            
            # Step 3: Generate Embeddings
            logger.info("Step 3: Generating embeddings")
            embeddings = self.embedder.generate_embeddings(all_chunks)
            
            # Step 4: Store in Vector Database
            logger.info("Step 4: Storing in vector database")
            self.vector_store.store_chunks(all_chunks, embeddings)
            
            logger.info(f"ETL pipeline completed. Stored {len(all_chunks)} chunks")
            
            return len(all_chunks)
        
        finally:
            if self.extractor:
                self.extractor.close()
    
    def get_chunk_count(self) -> int:
        """Get number of chunks in vector store."""
        return self.vector_store.get_chunk_count()


if __name__ == "__main__":
    # Run ETL pipeline
    pipeline = ETLPipeline()
    chunk_count = pipeline.run()
    print(f"Successfully processed {chunk_count} chunks")

