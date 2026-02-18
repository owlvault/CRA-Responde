import logging
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
from core.interfaces import VectorStore

logger = logging.getLogger(__name__)

class ChromaStore(VectorStore):
    def __init__(self, collection_name: str = "knowledge_base", path: str = None):
        try:
            if path:
                self.client = chromadb.PersistentClient(path=path)
            else:
                self.client = chromadb.Client(Settings(anonymized_telemetry=False))
                
            try:
                self.collection = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata={"description": "Base de conocimiento para SABIA"}
                )
            except:
                self.collection = self.client.create_collection(name=collection_name)
                
            self.collection_name = collection_name
            logger.info(f"ChromaDB initialized with collection: {collection_name}")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            self.client = None
            self.collection = None

    def add_documents(self, documents: List[str], metadatas: List[Dict[str, Any]], ids: List[str]):
        if not self.collection:
            logger.error("Chroma collection not initialized")
            return
            
        try:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
        except Exception as e:
            logger.error(f"Error adding documents to Chroma: {e}")
            raise

    def query(self, query_text: str, n_results: int = 5) -> Dict[str, Any]:
        if not self.collection:
            return {"documents": [], "distances": []}
            
        try:
            count = self.collection.count()
            if count == 0:
                return {"documents": [], "distances": []}
                
            results = self.collection.query(
                query_texts=[query_text],
                n_results=min(n_results, count),
                include=['documents', 'distances']
            )
            return results
        except Exception as e:
            logger.error(f"Error querying Chroma: {e}")
            return {"documents": [], "distances": []}

    def count(self) -> int:
        if not self.collection:
            return 0
        return self.collection.count()

    def delete_document(self, doc_id: str):
        if not self.collection:
            return
        try:
            # Chroma delete by where metadata
            self.collection.delete(where={"doc_id": doc_id})
        except Exception as e:
            logger.error(f"Error deleting document from Chroma: {e}")

    def clear(self):
        if not self.client:
            return
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(name=self.collection_name)
        except Exception as e:
            logger.error(f"Error clearing Chroma collection: {e}")
            # Try to recreate if deleted
            try:
                self.collection = self.client.create_collection(name=self.collection_name)
            except:
                pass
