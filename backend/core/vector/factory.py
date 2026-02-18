from core.vector.chroma_store import ChromaStore
from core.interfaces import VectorStore
import os

def get_vector_store() -> VectorStore:
    """
    Factory to get the configured Vector Store.
    """
    # Look for a specific path if configured (for persistence), otherwise in-memory
    db_path = os.environ.get('VECTOR_DB_PATH', './data/chroma_db')
    return ChromaStore(path=db_path)
