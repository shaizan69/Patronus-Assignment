"""Pydantic models for request/response schemas."""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class ChunkType(str, Enum):
    """Types of document chunks."""
    TEXT = "text"
    TABLE = "table"


class DocumentChunk(BaseModel):
    """Represents a chunk of the document."""
    text: str
    page: int
    source: str = "Cyber Ireland 2022 Report"
    chunk_type: ChunkType
    section_title: Optional[str] = None
    table_metadata: Optional[Dict[str, Any]] = None
    chunk_id: Optional[str] = None


class Citation(BaseModel):
    """Citation with page number and exact quote."""
    page: int
    text: str
    chunk_type: ChunkType = ChunkType.TEXT


class ReasoningStep(BaseModel):
    """A single step in the reasoning process."""
    step_type: str  # "planning", "retrieval", "tool_usage", "calculation", "verification"
    description: str
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    query: str = Field(..., description="User question to answer")


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    answer: str = Field(..., description="Final answer to the query")
    citations: List[Citation] = Field(default_factory=list, description="Source citations")
    reasoning_trace: List[ReasoningStep] = Field(default_factory=list, description="Execution trace")
    confidence: Optional[float] = Field(None, description="Confidence score (0-1)")
    execution_time: Optional[float] = Field(None, description="Execution time in seconds")


class TableData(BaseModel):
    """Structured table data."""
    page: int
    table_index: int
    headers: List[str]
    rows: List[List[str]]
    metadata: Optional[Dict[str, Any]] = None

