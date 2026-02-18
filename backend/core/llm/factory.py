from core.llm.gemini_provider import GeminiLLM
from core.interfaces import LLMProvider
import os

def get_llm_provider() -> LLMProvider:
    """
    Factory to get the configured LLM provider.
    Currently defaults to Gemini, but can be extended based on env vars.
    """
    api_key = os.environ.get('GOOGLE_API_KEY', '')
    return GeminiLLM(api_key=api_key)
