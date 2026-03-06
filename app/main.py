"""FastAPI backend for Cyber Ireland Report Query System."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.services.query_service import QueryService
from app.models.schemas import QueryRequest, QueryResponse
from app.utils.logging import logger
from app.config import settings

# Initialize FastAPI app
app = FastAPI(
    title="Cyber Ireland 2022 Report Query System",
    description="Agentic backend for querying the Cyber Ireland 2022 Report",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize query service
query_service = QueryService()


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting Cyber Ireland Query System API")
    logger.info(f"Vector DB: {settings.CHROMA_DB_PATH}")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Cyber Ireland 2022 Report Query System",
        "version": "1.0.0",
        "endpoints": {
            "query": "/query (POST)"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest) -> QueryResponse:
    """Query endpoint for answering questions about the report.
    
    Args:
        request: QueryRequest with user question
        
    Returns:
        QueryResponse with answer, citations, and reasoning trace
    """
    try:
        if not request.query or not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        response = query_service.process_query(request)
        return response
    
    except Exception as e:
        logger.error(f"Error in /query endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True
    )

