"""Quick script to run the ETL pipeline."""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from app.etl.pipeline import ETLPipeline
from app.config import settings
from app.utils.logging import logger

if __name__ == "__main__":
    print("=" * 80)
    print("CYBER IRELAND REPORT - ETL PIPELINE")
    print("=" * 80)
    print(f"PDF Path: {settings.PDF_PATH}")
    print(f"Vector DB: {settings.CHROMA_DB_PATH}")
    print()
    
    try:
        pipeline = ETLPipeline()
        chunk_count = pipeline.run()
        
        print()
        print("=" * 80)
        print(f"SUCCESS: Processed {chunk_count} chunks")
        print("=" * 80)
        print(f"Vector database stored at: {settings.CHROMA_DB_PATH}")
        print("\nYou can now start the API server with: python -m app.main")
    
    except Exception as e:
        logger.error(f"ETL pipeline failed: {e}", exc_info=True)
        print(f"\nERROR: {e}")
        sys.exit(1)

