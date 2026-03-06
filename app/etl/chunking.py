"""Text chunking strategies for document processing."""
from typing import List, Dict, Any
from app.models.schemas import DocumentChunk, ChunkType
from app.config import settings
from app.utils.logging import logger


class DocumentChunker:
    """Chunks documents with semantic awareness and metadata preservation."""
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        """Initialize chunker.
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
    
    def chunk_text_pages(self, pages: List[Dict[str, Any]]) -> List[DocumentChunk]:
        """Chunk text pages into smaller segments.
        
        Args:
            pages: List of page dicts with 'page', 'text', 'chunk_type'
            
        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        
        for page_data in pages:
            page_num = page_data["page"]
            text = page_data["text"]
            chunk_type = page_data.get("chunk_type", ChunkType.TEXT)
            
            # Split into sentences for better chunking
            sentences = self._split_into_sentences(text)
            
            # Create chunks
            page_chunks = self._create_chunks_from_sentences(
                sentences, page_num, chunk_type, page_data.get("metadata", {})
            )
            
            chunks.extend(page_chunks)
        
        logger.info(f"Created {len(chunks)} text chunks from {len(pages)} pages")
        return chunks
    
    def chunk_tables(self, tables: List[Dict[str, Any]]) -> List[DocumentChunk]:
        """Convert tables into chunked format.
        
        Args:
            tables: List of table dicts
            
        Returns:
            List of DocumentChunk objects for tables
        """
        chunks = []
        
        for table_data in tables:
            page_num = table_data["page"]
            table_idx = table_data["table_index"]
            structured_table = table_data["table_data"]
            
            # Convert table to text representation
            table_text = self._table_to_text(structured_table)
            
            chunk = DocumentChunk(
                text=table_text,
                page=page_num,
                source="Cyber Ireland 2022 Report",
                chunk_type=ChunkType.TABLE,
                table_metadata={
                    "table_index": table_idx,
                    "headers": structured_table["headers"],
                    "row_count": len(structured_table["rows"]),
                    "col_count": len(structured_table["headers"]),
                    "raw_table": structured_table
                },
                chunk_id=f"table_{page_num}_{table_idx}"
            )
            
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} table chunks")
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences.
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        import re
        
        # Simple sentence splitting (can be enhanced with NLTK)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _create_chunks_from_sentences(
        self,
        sentences: List[str],
        page_num: int,
        chunk_type: ChunkType,
        metadata: Dict[str, Any]
    ) -> List[DocumentChunk]:
        """Create chunks from sentences with overlap.
        
        Args:
            sentences: List of sentences
            page_num: Page number
            chunk_type: Type of chunk
            metadata: Additional metadata
            
        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        current_chunk = []
        current_size = 0
        chunk_idx = 0
        
        for sentence in sentences:
            sentence_size = len(sentence)
            
            # If adding this sentence would exceed chunk size, finalize current chunk
            if current_size + sentence_size > self.chunk_size and current_chunk:
                chunk_text = " ".join(current_chunk)
                chunk = DocumentChunk(
                    text=chunk_text,
                    page=page_num,
                    source="Cyber Ireland 2022 Report",
                    chunk_type=chunk_type,
                    chunk_id=f"text_{page_num}_{chunk_idx}",
                    section_title=metadata.get("section_title")
                )
                chunks.append(chunk)
                chunk_idx += 1
                
                # Start new chunk with overlap
                overlap_sentences = self._get_overlap_sentences(current_chunk)
                current_chunk = overlap_sentences + [sentence]
                current_size = sum(len(s) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_size += sentence_size
        
        # Add final chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunk = DocumentChunk(
                text=chunk_text,
                page=page_num,
                source="Cyber Ireland 2022 Report",
                chunk_type=chunk_type,
                chunk_id=f"text_{page_num}_{chunk_idx}",
                section_title=metadata.get("section_title")
            )
            chunks.append(chunk)
        
        return chunks
    
    def _get_overlap_sentences(self, sentences: List[str]) -> List[str]:
        """Get sentences for overlap based on overlap size.
        
        Args:
            sentences: Current chunk sentences
            
        Returns:
            Overlap sentences
        """
        overlap_text = ""
        overlap_sentences = []
        
        # Take sentences from the end until we reach overlap size
        for sentence in reversed(sentences):
            if len(overlap_text) + len(sentence) <= self.chunk_overlap:
                overlap_sentences.insert(0, sentence)
                overlap_text = sentence + " " + overlap_text
            else:
                break
        
        return overlap_sentences
    
    def _table_to_text(self, table: Dict[str, Any]) -> str:
        """Convert structured table to text representation.
        
        Args:
            table: Structured table with headers and rows
            
        Returns:
            Text representation of table
        """
        headers = table.get("headers", [])
        rows = table.get("rows", [])
        
        # Create text representation
        text_parts = []
        
        # Headers
        if headers:
            text_parts.append("Table Headers: " + " | ".join(headers))
        
        # Rows
        for row_idx, row in enumerate(rows):
            row_text = f"Row {row_idx + 1}: " + " | ".join(row)
            text_parts.append(row_text)
        
        return "\n".join(text_parts)

