"""Query service for handling user queries."""
from typing import Dict, Any
from app.agents.agent_graph import AgentGraph
from app.models.schemas import QueryRequest, QueryResponse
from app.utils.logging import logger, save_execution_trace


class QueryService:
    """Service for processing queries."""
    
    def __init__(self):
        """Initialize query service."""
        self.agent_graph = AgentGraph()
        logger.info("Initialized QueryService")
    
    def process_query(self, request: QueryRequest) -> QueryResponse:
        """Process a user query.
        
        Args:
            request: QueryRequest object
            
        Returns:
            QueryResponse with answer, citations, and trace
        """
        logger.info(f"Processing query: {request.query}")
        
        try:
            # Execute query through agent graph
            response = self.agent_graph.execute(request.query)
            
            # Save execution trace
            trace_data = {
                "query": request.query,
                "answer": response.answer,
                "citations": [c.dict() for c in response.citations],
                "reasoning_trace": [s.dict() for s in response.reasoning_trace],
                "execution_time": response.execution_time
            }
            save_execution_trace(trace_data)
            
            logger.info(f"Query processed successfully in {response.execution_time:.2f}s")
            return response
        
        except Exception as e:
            logger.error(f"Error processing query: {e}", exc_info=True)
            raise

