# Cyber Ireland 2022 Report Query System

A production-grade agentic RAG (Retrieval-Augmented Generation) system that transforms the static "Cyber Ireland 2022 Report" PDF into a dynamic, queryable intelligence system with multi-step reasoning capabilities.

## 🎯 Features

- **Factual Accuracy**: Citation validation and source verification
- **Deterministic Reasoning**: Temperature=0 for consistent results
- **Traceable Outputs**: Detailed execution traces for every query
- **Verifiable Citations**: Page numbers and exact quotes from the document
- **Mathematical Accuracy**: Python execution tool for reliable calculations
- **Multi-Step Reasoning**: Agentic architecture with planning, retrieval, execution, and verification

## 🏗️ Architecture

```
User Query
    ↓
FastAPI Backend (/query)
    ↓
Query Service
    ↓
Agentic Reasoning Layer
    ├─ Planning
    ├─ Retrieval → Vector Store (ChromaDB)
    ├─ Tool Execution
    │   ├─ Document Retriever
    │   ├─ Table Query Tool
    │   ├─ Math Calculator
    │   └─ Citation Formatter
    ├─ Answer Generation (Gemini 2.5 Flash)
    └─ Verification
    ↓
Response (Answer + Citations + Trace)
```

## 📁 Project Structure

```
Patronous/
├── app/
│   ├── main.py                 # FastAPI backend
│   ├── config.py               # Configuration
│   │
│   ├── agents/
│   │   ├── reasoning_agent.py  # Multi-step reasoning agent
│   │   ├── agent_graph.py      # Agent orchestration
│   │   └── tools.py            # Agent tools
│   │
│   ├── retrieval/
│   │   ├── vector_store.py     # ChromaDB integration
│   │   └── retriever.py        # Semantic search
│   │
│   ├── etl/
│   │   ├── extract_pdf.py      # PDF extraction (text + tables)
│   │   ├── chunking.py         # Document chunking
│   │   ├── embeddings.py       # Embedding generation
│   │   └── pipeline.py         # Complete ETL pipeline
│   │
│   ├── services/
│   │   └── query_service.py    # Query processing
│   │
│   ├── models/
│   │   └── schemas.py          # Pydantic models
│   │
│   └── utils/
│       └── logging.py           # Structured logging
│
├── data/
│   ├── raw/                     # Raw PDF files
│   └── processed/               # Vector database
│
├── tests/
│   └── evaluation_queries.py    # Test suite
│
├── logs/                         # Execution traces
│
├── query.py                      # Interactive query script
├── run_etl.py                    # ETL pipeline runner
├── requirements.txt              # Dependencies
└── README.md                     # This file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

The system uses **Google Gemini 2.5 Flash** by default. The API key is already configured in `app/config.py`. To use a different key, set:

```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your-key-here"

# Linux/Mac
export GEMINI_API_KEY="your-key-here"
```

### 3. Process the PDF

Run the ETL pipeline to extract, chunk, and embed the document:

```bash
python run_etl.py
```

This will:
- Extract text and tables from the PDF
- Chunk content with metadata (page numbers, types)
- Generate embeddings using BGE-large-en (local model)
- Store in ChromaDB vector database

**Note**: First run downloads the BGE model (~1.3GB), which may take a few minutes.

### 4. Start the API Server

```bash
python -m app.main
```

Server starts at `http://localhost:8000`

### 5. Query the System

**Interactive Mode:**
```bash
python query.py
```

Then type your questions:
```
💬 Your question: What is the total number of jobs reported?
```

**Direct Query:**
```bash
python query.py "What is the total number of jobs reported?"
```

**Using curl:**
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "What is the total number of jobs reported?"}'
```

**Using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"query": "What is the total number of jobs reported?"}
)

result = response.json()
print(result["answer"])
print(f"Citations: {result['citations']}")
```

## 📡 API Endpoints

### POST `/query`

Query the RAG system with a question.

**Request:**
```json
{
    "query": "What is the total number of jobs reported?"
}
```

**Response:**
```json
{
    "answer": "The total number of jobs reported is X,XXX...",
    "citations": [
        {
            "page": 15,
            "text": "Exact quote from document...",
            "chunk_type": "text"
        }
    ],
    "reasoning_trace": [
        {
            "step_type": "planning",
            "description": "Created execution plan",
            "timestamp": "2024-01-01T12:00:00"
        }
    ],
    "execution_time": 2.45
}
```

### GET `/health`

Health check endpoint.

### GET `/`

API information and available endpoints.

## 🔧 Configuration

Edit `app/config.py` to customize:

- **LLM Provider**: `gemini` (default), `openai`, or `anthropic`
- **LLM Model**: `gemini-2.5-flash` (default)
- **Embedding Model**: `bge-large-en` (local, default) or `text-embedding-3-small` (OpenAI)
- **Chunk Size**: 1000 characters (default)
- **Top-K Retrieval**: 5 chunks (default)

## 📊 Example Queries

### Verification Challenge
```
What is the total number of jobs reported, and where exactly is this stated?
```

### Data Synthesis
```
Compare the concentration of 'Pure-Play' cybersecurity firms in the South-West against the National Average.
```

### Forecasting
```
Based on our 2022 baseline and the stated 2030 job target, what is the required compound annual growth rate (CAGR) to hit that goal?
```

### General Questions
```
What are the main findings of the report?
What regions have the highest concentration of cybersecurity firms?
What challenges does the cybersecurity sector face?
```

## 🧪 Testing

Run the evaluation test suite:

```bash
python tests/evaluation_queries.py
```

This executes three test queries and validates:
- Answer accuracy
- Citation presence
- Numerical verification
- Calculation correctness

## 📝 Observability

### Execution Traces

All queries are logged to `logs/execution_traces.json` with:
- Full query and answer
- All reasoning steps
- Tool usage
- Citations
- Execution time

### Application Logs

Structured logs are written to:
- Console (INFO level)
- `logs/app.log` (DEBUG level)

## 🏛️ Technical Details

### ETL Pipeline

- **PDF Extraction**: PyMuPDF (text) + pdfplumber (tables)
- **Chunking**: Semantic chunking with 200-character overlap
- **Embeddings**: BGE-large-en (1024 dimensions, local)
- **Storage**: ChromaDB (persistent vector database)

### Agentic Reasoning

- **Planning**: LLM creates execution plan
- **Retrieval**: Semantic search with metadata filtering
- **Tool Execution**: Document retriever, table query, math calculator, citation formatter
- **Answer Generation**: Gemini 2.5 Flash with context
- **Verification**: Validates answer against retrieved sources

### Tools

1. **document_retriever**: Semantic search with type/page filtering
2. **table_query_tool**: Extracts structured data from tables
3. **math_calculator**: Safe Python execution for calculations
4. **citation_formatter**: Generates verifiable citations

## ⚠️ Limitations

- **Table Parsing**: Complex or poorly formatted tables may not parse correctly
- **PDF Quality**: Scanned PDFs may have extraction errors
- **Vector DB**: ChromaDB performance degrades with very large collections (>1M chunks)
- **LLM Rate Limits**: May require queuing for high traffic

## 🔄 Production Improvements

- Add reranking for better precision
- Implement caching for frequent queries
- Add monitoring and alerting
- Support multiple PDFs
- Implement feedback loop for answer quality

## 📦 Dependencies

- **FastAPI**: Web framework
- **ChromaDB**: Vector database
- **PyMuPDF**: PDF text extraction
- **pdfplumber**: PDF table extraction
- **sentence-transformers**: Local embeddings (BGE)
- **google-generativeai**: Gemini API client
- **Pydantic**: Data validation

See `requirements.txt` for complete list.

## 🐛 Troubleshooting

**"ModuleNotFoundError: No module named 'fitz'"**
- Install PyMuPDF: `pip install PyMuPDF`

**"GEMINI_API_KEY not set"**
- API key is configured in `app/config.py` by default
- Or set environment variable: `$env:GEMINI_API_KEY="your-key"`

**"Connection refused"**
- Make sure server is running: `python -m app.main`
- Check port (default: 8000)

**Slow first query**
- BGE model downloads on first use (~1.3GB)
- Subsequent queries are faster

**Empty vector database**
- Run ETL pipeline: `python run_etl.py`

## 📄 License

This project is for demonstration purposes.

---

**Built with:** Python 3.11+, FastAPI, ChromaDB, Gemini 2.5 Flash, BGE-large-en
