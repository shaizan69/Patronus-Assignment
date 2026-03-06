"""LangGraph-style agent orchestration."""
from typing import Dict, Any, List
from app.agents.reasoning_agent import ReasoningAgent
from app.agents.tools import ToolRegistry
from app.retrieval.retriever import Retriever
from app.models.schemas import QueryResponse
from app.utils.logging import logger


class AgentGraph:
    """Agent orchestration graph for multi-step reasoning."""
    
    def __init__(self):
        """Initialize agent graph."""
        self.retriever = Retriever()
        self.tool_registry = ToolRegistry(self.retriever)
        self.agent = ReasoningAgent(self.tool_registry)
        logger.info("Initialized AgentGraph")
    
    def execute(self, query: str) -> QueryResponse:
        """Execute query through agent graph.
        
        Args:
            query: User query
            
        Returns:
            QueryResponse with answer and trace
        """
        logger.info(f"AgentGraph executing query: {query}")
        return self.agent.execute_query(query)

