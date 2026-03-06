"""Structured logging configuration."""
import logging
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from app.config import settings


def setup_logging():
    """Configure structured logging."""
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Create logger
    logger = logging.getLogger("cyber_ireland_query")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler
    log_file = log_dir / "app.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    return logger


def save_execution_trace(trace_data: Dict[str, Any]):
    """Save execution trace to JSON file."""
    trace_file = Path(settings.TRACE_FILE)
    trace_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Load existing traces
    traces = []
    if trace_file.exists():
        try:
            with open(trace_file, 'r', encoding='utf-8') as f:
                traces = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            traces = []
    
    # Add timestamp
    trace_data["timestamp"] = datetime.utcnow().isoformat()
    
    # Append new trace
    traces.append(trace_data)
    
    # Save
    with open(trace_file, 'w', encoding='utf-8') as f:
        json.dump(traces, f, indent=2, ensure_ascii=False)


# Initialize logger
logger = setup_logging()

