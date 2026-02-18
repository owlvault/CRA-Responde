from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class LLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    @abstractmethod
    async def generate_response(
        self, 
        prompt: str, 
        system_instruction: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Generate a response from the LLM"""
        pass

    @abstractmethod
    async def generate_content_with_context(
        self,
        question: str,
        context: str,
        examples: List[Dict[str, str]] = []
    ) -> Dict[str, Any]:
        """Generate a response using context (RAG pattern)"""
        pass

class VectorStore(ABC):
    """Abstract base class for Vector Store providers"""
    
    @abstractmethod
    def add_documents(self, documents: List[str], metadatas: List[Dict[str, Any]], ids: List[str]):
        """Add documents to the vector store"""
        pass

    @abstractmethod
    def query(self, query_text: str, n_results: int = 5) -> Dict[str, Any]:
        """Query the vector store"""
        pass
        
    @abstractmethod
    def count(self) -> int:
        """Count documents in the store"""
        pass

    @abstractmethod
    def delete_document(self, doc_id: str):
        """Delete a document and its chunks from the store"""
        pass

    @abstractmethod
    def clear(self):
        """Clear all documents from the store"""
        pass
