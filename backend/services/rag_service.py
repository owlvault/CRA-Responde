"""RAG (Retrieval-Augmented Generation) service for SABIA"""

import os
import re
import uuid
import logging
from typing import List, Dict, Any

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')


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


def get_relevant_context(knowledge_collection, question: str, n_results: int = 5) -> tuple:
    """
    Retrieve relevant context from ChromaDB.
    Returns tuple of (context_text, has_relevant_data, relevance_score)
    """
    try:
        collection_count = knowledge_collection.count()
        if collection_count == 0:
            logger.warning("Knowledge base is empty - no documents loaded")
            return ("", False, 0.0)
        
        results = knowledge_collection.query(
            query_texts=[question],
            n_results=min(n_results, collection_count),
            include=['documents', 'distances']
        )
        
        if results and results['documents'] and results['documents'][0]:
            documents = results['documents'][0]
            distances = results.get('distances', [[]])[0] if results.get('distances') else []
            
            avg_distance = sum(distances) / len(distances) if distances else 2.0
            min_distance = min(distances) if distances else 2.0
            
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
    question: str, 
    context: str, 
    examples: List[Dict], 
    use_pro: bool = False, 
    has_relevant_data: bool = True
) -> Dict:
    """Generate response using Gemini via emergentintegrations"""
    
    if not context or len(context.strip()) < 30:
        logger.warning(f"No context available for question: {question[:100]}...")
        return {
            "response": "Sin Datos de entrenamiento",
            "tokens_input": 0,
            "tokens_output": 0,
            "model_used": "no_data",
            "complexity_score": 0,
            "no_training_data": True
        }
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        examples_text = ""
        if examples:
            examples_text = "\n\n### EJEMPLOS APROBADOS DE RESPUESTAS PREVIAS:\n"
            for ex in examples[:3]:
                examples_text += f"\nPregunta: {ex['question']}\nRespuesta: {ex['response']}\n---"
        
        system_message = """Actúa como un experto legal y técnico en servicios públicos y marcos tarifarios de la CRA en Colombia.
Tu base de verdad es ÚNICAMENTE el contexto proporcionado sobre los marcos tarifarios.
El tono debe ser formal, jurídico y empático, cumpliendo los lineamientos del Régimen Jurídico del Derecho de Petición.

ESTRUCTURA DE RESPUESTA:
1. SALUDO: Inicia con un saludo formal y agradecimiento por la petición.
2. RESPUESTA: Desarrolla la respuesta citando las fuentes del contexto.
3. FUNDAMENTO: Indica el marco normativo aplicable.
4. CIERRE: Concluye de manera cortés indicando que queda atento a cualquier aclaración.

REGLAS IMPORTANTES:
1. Usa PRINCIPALMENTE información del contexto proporcionado.
2. Si la pregunta es sobre información MUY específica (números exactos, fechas, nombres de personas) que NO está en el contexto, indica que esa información específica no está disponible, pero proporciona la información relacionada que SÍ está en el contexto.
3. NO inventes datos numéricos, fechas específicas o nombres que no estén en el contexto.
4. Usa un lenguaje técnico pero accesible al ciudadano.
5. Cita las referencias normativas cuando sea pertinente (Resolución CRA, Decreto, etc.).
6. Estructura tu respuesta con párrafos claros.
7. Sé empático con la situación del peticionario.

IMPORTANTE: 
- Si puedes responder parcialmente con el contexto disponible, HAZLO y menciona qué información adicional no está disponible.
- Solo responde "Sin Datos de entrenamiento" si el contexto NO tiene ABSOLUTAMENTE NADA relacionado con la pregunta."""

        model_name = "gemini-2.5-flash"
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"sabia-{uuid.uuid4()}",
            system_message=system_message
        ).with_model("gemini", model_name)
        
        prompt = f"""### CONTEXTO DOCUMENTAL (BASE DE CONOCIMIENTO):
{context}
{examples_text}

### PETICIÓN CIUDADANA A RESPONDER:
{question}

### RESPUESTA FORMAL:"""
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        response_lower = response.lower().strip()
        no_training_data = (
            response_lower == "sin datos de entrenamiento" or
            response_lower.startswith("sin datos de entrenamiento.") or
            (len(response.strip()) < 50 and "sin datos" in response_lower)
        )
        
        if no_training_data:
            response = "Sin Datos de entrenamiento"
        
        tokens_input = len(prompt) // 4
        tokens_output = len(response) // 4
        
        complexity = calculate_question_complexity(question)
        
        return {
            "response": response,
            "tokens_input": tokens_input,
            "tokens_output": tokens_output,
            "model_used": model_name,
            "complexity_score": complexity,
            "no_training_data": no_training_data
        }
    except Exception as e:
        logger.error(f"Error generating response: {e}")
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
