"""Tools for the agentic reasoning system."""
from typing import List, Dict, Any, Optional
import json
import re
from app.retrieval.retriever import Retriever
from app.models.schemas import ChunkType
from app.utils.logging import logger


class DocumentRetrieverTool:
    """Tool for retrieving document chunks."""
    
    def __init__(self, retriever: Retriever):
        """Initialize tool.
        
        Args:
            retriever: Retriever instance
        """
        self.retriever = retriever
        self.name = "document_retriever"
        self.description = "Search the vector database for relevant document chunks. Use this to find information from the Cyber Ireland 2022 Report."
    
    def execute(self, query: str, top_k: int = 5, chunk_type: Optional[str] = None) -> Dict[str, Any]:
        """Execute document retrieval.
        
        Args:
            query: Search query
            top_k: Number of results
            chunk_type: Optional 'text' or 'table'
            
        Returns:
            Dictionary with retrieved chunks
        """
        chunk_type_enum = None
        if chunk_type:
            chunk_type_enum = ChunkType.TEXT if chunk_type == "text" else ChunkType.TABLE
        
        results = self.retriever.retrieve(query, top_k=top_k, chunk_type=chunk_type_enum)
        
        return {
            "tool": self.name,
            "query": query,
            "results": results,
            "count": len(results)
        }


class TableQueryTool:
    """Tool for extracting structured values from tables."""
    
    def __init__(self, retriever: Retriever):
        """Initialize tool.
        
        Args:
            retriever: Retriever instance
        """
        self.retriever = retriever
        self.name = "table_query_tool"
        self.description = "Extract structured values from tables. Use this to find specific numerical data, percentages, or comparisons from tables in the report."
    
    def execute(self, query: str, table_context: Optional[str] = None) -> Dict[str, Any]:
        """Execute table query.
        
        Args:
            query: Description of what to find in tables
            table_context: Optional context about which table to search
            
        Returns:
            Dictionary with extracted table data
        """
        # Retrieve relevant tables
        results = self.retriever.retrieve_tables(query, top_k=3)
        
        extracted_data = []
        for result in results:
            metadata = result.get("metadata", {})
            table_meta = metadata.get("table_metadata", {})
            
            if isinstance(table_meta, str):
                try:
                    table_meta = json.loads(table_meta)
                except:
                    table_meta = {}
            
            raw_table = table_meta.get("raw_table", {})
            headers = raw_table.get("headers", [])
            rows = raw_table.get("rows", [])
            
            extracted_data.append({
                "page": metadata.get("page"),
                "table_index": table_meta.get("table_index"),
                "headers": headers,
                "rows": rows,
                "text": result.get("text", "")
            })
        
        return {
            "tool": self.name,
            "query": query,
            "tables": extracted_data,
            "count": len(extracted_data)
        }


class MathCalculatorTool:
    """Tool for executing Python math calculations."""
    
    def __init__(self):
        """Initialize tool."""
        self.name = "math_calculator"
        self.description = "Execute Python math calculations for reliable numerical computations. Use this for CAGR calculations, percentages, comparisons, and other mathematical operations."
    
    def execute(self, expression: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Execute math calculation.
        
        Args:
            expression: Python math expression to evaluate
            context: Optional context about what is being calculated
            
        Returns:
            Dictionary with calculation result
        """
        import math
        
        # Safe evaluation - only allow math operations
        allowed_names = {
            "abs": abs, "round": round, "min": min, "max": max,
            "sum": sum, "pow": pow, "sqrt": math.sqrt,
            "exp": math.exp, "log": math.log, "log10": math.log10,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "pi": math.pi, "e": math.e,
            "__builtins__": {}
        }
        
        try:
            # Replace common math notation
            expression = expression.replace("^", "**")
            
            result = eval(expression, allowed_names)
            
            return {
                "tool": self.name,
                "expression": expression,
                "result": result,
                "context": context,
                "success": True
            }
        except Exception as e:
            logger.error(f"Math calculation error: {e}")
            return {
                "tool": self.name,
                "expression": expression,
                "error": str(e),
                "success": False
            }


class CitationFormatterTool:
    """Tool for formatting citations."""
    
    def __init__(self):
        """Initialize tool."""
        self.name = "citation_formatter"
        self.description = "Format citations with page numbers and exact quotes. Use this to create verifiable citations for answers."
    
    def execute(self, chunks: List[Dict[str, Any]], max_citations: int = 5) -> Dict[str, Any]:
        """Format citations from retrieved chunks.
        
        Args:
            chunks: List of retrieved chunk dictionaries
            max_citations: Maximum number of citations to return
            
        Returns:
            Dictionary with formatted citations
        """
        from app.models.schemas import Citation, ChunkType
        
        citations = []
        seen_pages = set()
        
        for chunk in chunks[:max_citations]:
            metadata = chunk.get("metadata", {})
            page = metadata.get("page")
            chunk_type_str = metadata.get("chunk_type", "text")
            text = chunk.get("text", "")
            
            # Extract relevant quote (first 200 chars)
            quote = text[:200] + "..." if len(text) > 200 else text
            
            # Avoid duplicate page citations
            if page not in seen_pages:
                citation = Citation(
                    page=page,
                    text=quote,
                    chunk_type=ChunkType(chunk_type_str)
                )
                citations.append(citation)
                seen_pages.add(page)
        
        return {
            "tool": self.name,
            "citations": [c.dict() for c in citations],
            "count": len(citations)
        }


class ToolRegistry:
    """Registry for all available tools."""
    
    def __init__(self, retriever: Retriever):
        """Initialize tool registry.
        
        Args:
            retriever: Retriever instance
        """
        self.retriever = retriever
        self.tools = {
            "document_retriever": DocumentRetrieverTool(retriever),
            "table_query_tool": TableQueryTool(retriever),
            "math_calculator": MathCalculatorTool(),
            "citation_formatter": CitationFormatterTool()
        }
    
    def get_tool(self, name: str):
        """Get a tool by name.
        
        Args:
            name: Tool name
            
        Returns:
            Tool instance
        """
        return self.tools.get(name)
    
    def list_tools(self) -> List[Dict[str, str]]:
        """List all available tools.
        
        Returns:
            List of tool descriptions
        """
        return [
            {"name": tool.name, "description": tool.description}
            for tool in self.tools.values()
        ]

