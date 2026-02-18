import os
import logging
import google.generativeai as genai
from typing import List, Dict, Any, Optional
from core.interfaces import LLMProvider

logger = logging.getLogger(__name__)

class GeminiLLM(LLMProvider):
    def __init__(self, api_key: str, default_model: str = "models/gemini-2.5-flash-thinking-exp-0121"):
        self.api_key = api_key
        self.default_model = default_model
        if not api_key:
            logger.warning("Gemini API Key not provided")
        else:
            genai.configure(api_key=api_key)

    async def generate_response(
        self, 
        prompt: str, 
        system_instruction: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        try:
            model = genai.GenerativeModel(
                model_name=model_name or self.default_model,
                system_instruction=system_instruction
            )
            response = await model.generate_content_async(
                prompt,
                generation_config=genai.GenerationConfig(temperature=temperature)
            )
            return response.text
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    async def generate_content_with_context(
        self,
        question: str,
        context: str,
        examples: List[Dict[str, str]] = []
    ) -> Dict[str, Any]:
        
        # Check if context is empty
        if not context or len(context.strip()) < 30:
            return {
                "response": "Sin Datos de entrenamiento",
                "tokens_input": 0,
                "tokens_output": 0,
                "model_used": "no_data",
                "no_training_data": True
            }

        examples_text = ""
        if examples:
            examples_text = "\n\n### EJEMPLOS APROBADOS DE RESPUESTAS PREVIAS:\n"
            for ex in examples:
                examples_text += f"\nPregunta: {ex.get('question', '')}\nRespuesta: {ex.get('response', '')}\n---"

        system_instruction = """Actúa como un experto legal y técnico en servicios públicos y marcos tarifarios de la CRA en Colombia.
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

        prompt = f"""### CONTEXTO DOCUMENTAL (BASE DE CONOCIMIENTO):
{context}
{examples_text}

### PETICIÓN CIUDADANA A RESPONDER:
{question}

### RESPUESTA FORMAL:"""

        try:
            response_text = await self.generate_response(
                prompt=prompt,
                system_instruction=system_instruction,
                model_name=self.default_model
            )
            
            # Check for no data response
            response_lower = response_text.lower().strip()
            no_training_data = (
                response_lower == "sin datos de entrenamiento" or
                response_lower.startswith("sin datos de entrenamiento.") or
                (len(response_text.strip()) < 50 and "sin datos" in response_lower)
            )
            
            if no_training_data:
                response_text = "Sin Datos de entrenamiento"

            # Rough token estimation
            tokens_input = len(prompt) // 4
            tokens_output = len(response_text) // 4

            return {
                "response": response_text,
                "tokens_input": tokens_input,
                "tokens_output": tokens_output,
                "model_used": self.default_model,
                "no_training_data": no_training_data
            }

        except Exception as e:
            logger.error(f"Error in Gemini RAG generation: {e}")
            return {
                "response": f"Error al generar respuesta: {str(e)}",
                "tokens_input": 0,
                "tokens_output": 0,
                "model_used": "error",
                "no_training_data": False
            }
