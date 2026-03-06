"""PDF extraction module using PyMuPDF and pdfplumber."""
import fitz  # PyMuPDF
import pdfplumber
from typing import List, Dict, Any
from pathlib import Path
from app.utils.logging import logger
from app.models.schemas import ChunkType


class PDFExtractor:
    """Extracts text and metadata from PDF files."""
    
    def __init__(self, pdf_path: str):
        """Initialize PDF extractor.
        
        Args:
            pdf_path: Path to the PDF file
        """
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        self.fitz_doc = fitz.open(str(self.pdf_path))
        self.pdfplumber_doc = pdfplumber.open(str(self.pdf_path))
        logger.info(f"Loaded PDF: {pdf_path} ({len(self.fitz_doc)} pages)")
    
    def extract_text_by_page(self) -> List[Dict[str, Any]]:
        """Extract text from each page.
        
        Returns:
            List of dicts with 'page', 'text', and 'metadata'
        """
        pages = []
        
        for page_num in range(len(self.fitz_doc)):
            page = self.fitz_doc[page_num]
            text = page.get_text()
            
            # Clean text
            text = self._clean_text(text)
            
            pages.append({
                "page": page_num + 1,  # 1-indexed
                "text": text,
                "chunk_type": ChunkType.TEXT,
                "metadata": {
                    "page_count": len(self.fitz_doc),
                    "extraction_method": "pymupdf"
                }
            })
        
        logger.info(f"Extracted text from {len(pages)} pages")
        return pages
    
    def extract_tables_by_page(self) -> List[Dict[str, Any]]:
        """Extract tables from each page using pdfplumber.
        
        Returns:
            List of dicts with table data
        """
        tables = []
        
        for page_num, page in enumerate(self.pdfplumber_doc.pages):
            page_tables = page.extract_tables()
            
            for table_idx, table in enumerate(page_tables):
                if not table or len(table) == 0:
                    continue
                
                # Convert table to structured format
                structured_table = self._structure_table(table)
                
                tables.append({
                    "page": page_num + 1,  # 1-indexed
                    "table_index": table_idx,
                    "table_data": structured_table,
                    "chunk_type": ChunkType.TABLE,
                    "metadata": {
                        "rows": len(table),
                        "cols": len(table[0]) if table else 0,
                        "extraction_method": "pdfplumber"
                    }
                })
        
        logger.info(f"Extracted {len(tables)} tables from PDF")
        return tables
    
    def _structure_table(self, table: List[List[str]]) -> Dict[str, Any]:
        """Convert raw table to structured format.
        
        Args:
            table: Raw table from pdfplumber
            
        Returns:
            Structured table with headers and rows
        """
        if not table:
            return {"headers": [], "rows": []}
        
        # First row as headers
        headers = [cell.strip() if cell else "" for cell in table[0]]
        
        # Remaining rows as data
        rows = []
        for row in table[1:]:
            cleaned_row = [cell.strip() if cell else "" for cell in row]
            rows.append(cleaned_row)
        
        return {
            "headers": headers,
            "rows": rows
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text.
        
        Args:
            text: Raw text from PDF
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def get_page_count(self) -> int:
        """Get total number of pages."""
        return len(self.fitz_doc)
    
    def close(self):
        """Close PDF documents."""
        self.fitz_doc.close()
        self.pdfplumber_doc.close()

