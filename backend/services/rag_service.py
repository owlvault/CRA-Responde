"""RAG (Retrieval-Augmented Generation) service for SABIA"""

import logging
from typing import List, Dict, Any, Tuple
import re
import fitz  # PyMuPDF

from core.interfaces import LLMProvider, VectorStore

logger = logging.getLogger(__name__)

def calculate_question_complexity(question: str) -> float:
    """Calculate question complexity score (0-1)"""
    score = 0.0
    
    # Length factor
    if len(question) > 500:
        score += 0.3
    elif len(question) > 200:
        score += 0.2
    elif len(question) > 100:
        score += 0.1
    
    # Legal/technical terms
    legal_terms = ['resolución', 'decreto', 'ley', 'artículo', 'normativa', 'regulación', 
                   'tarifa', 'metodología', 'costo', 'servicio', 'prestador', 'usuario']
    term_count = sum(1 for term in legal_terms if term.lower() in question.lower())
    score += min(term_count * 0.05, 0.3)
    
    # Multiple questions indicator
    if '?' in question:
        question_marks = question.count('?')
        score += min((question_marks - 1) * 0.1, 0.2)
    
    # Numbered items
    if any(f"{i}." in question or f"{i})" in question for i in range(1, 10)):
        score += 0.2
    
    return min(score, 1.0)


def get_relevant_context(vector_store: VectorStore, question: str, n_results: int = 5) -> Tuple[str, bool, float]:
    """
    Retrieve relevant context using the VectorStore interface.
    Returns tuple of (context_text, has_relevant_data, relevance_score)
    """
    try:
        results = vector_store.query(question, n_results=n_results)
        
        if results and results.get('documents') and results['documents'][0]:
            documents = results['documents'][0]
            distances = results.get('distances', [[]])[0] if results.get('distances') else []
            
            avg_distance = sum(distances) / len(distances) if distances else 2.0
            min_distance = min(distances) if distances else 2.0
            
            # Distance logic remains similar (assuming Euclidean distance from Chroma)
            has_relevant_data = (avg_distance < 2.0 or min_distance < 1.3) and len(documents) > 0
            
            logger.info(f"Query distances - avg: {avg_distance:.3f}, min: {min_distance:.3f}, has_data: {has_relevant_data}")
            
            combined_text = "\n\n---\n\n".join(documents)
            if len(combined_text.strip()) < 50:
                has_relevant_data = False
            
            relevance_score = max(0.0, 1.0 - min(avg_distance, 2.0) / 2.0)
            
            return (combined_text, has_relevant_data, relevance_score)
        
        return ("", False, 0.0)
    except Exception as e:
        logger.error(f"Error retrieving context: {e}")
        return ("", False, 0.0)


async def get_approved_examples(db) -> List[Dict]:
    """Get approved examples for few-shot learning"""
    examples = await db.petitions.find(
        {"is_approved": True, "human_score": {"$gte": 4}},
        {"_id": 0, "question": 1, "response": 1, "human_score": 1}
    ).sort("human_score", -1).limit(5).to_list(5)
    return examples


async def generate_response_with_gemini(
    llm_provider: LLMProvider,
    question: str, 
    context: str, 
    examples: List[Dict], 
    use_pro: bool = False, 
    has_relevant_data: bool = True
) -> Dict:
    """Generate response using the injected LLMProvider interface"""
    
    try:
        result = await llm_provider.generate_content_with_context(
            question=question,
            context=context,
            examples=examples
        )
        
        # Add complexity score to the result as it's not part of the provider interface
        result['complexity_score'] = calculate_question_complexity(question)
        
        return result
    except Exception as e:
        logger.error(f"Error generating response via provider: {e}")
        return {
            "response": f"Error al generar respuesta: {str(e)}",
            "tokens_input": 0,
            "tokens_output": 0,
            "model_used": "error",
            "no_training_data": False
        }


def extract_text_from_pdf(pdf_content: bytes) -> str:
    """
    Extract text from PDF using PyMuPDF (fitz) with improved quality.
    """
    try:
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        
        full_text = []
        
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            
            if text.strip():
                full_text.append(f"\n--- Página {page_num + 1} ---\n")
                full_text.append(text)
            
            try:
                tables = page.find_tables()
                if tables and tables.tables:
                    for table in tables.tables:
                        table_data = table.extract()
                        if table_data:
                            full_text.append("\n[TABLA]\n")
                            for row in table_data:
                                row_text = " | ".join(str(cell) if cell else "" for cell in row)
                                full_text.append(row_text + "\n")
                            full_text.append("[/TABLA]\n")
            except Exception as table_err:
                logger.debug(f"Could not extract tables from page {page_num + 1}: {table_err}")
        
        doc.close()
        
        extracted_text = "".join(full_text)
        
        extracted_text = re.sub(r'\n{3,}', '\n\n', extracted_text)
        extracted_text = re.sub(r' {2,}', ' ', extracted_text)
        
        logger.info(f"PDF extraction successful: {len(extracted_text)} characters extracted")
        return extracted_text
        
    except Exception as e:
        logger.error(f"Error extracting PDF text: {e}")
        return ""
