from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, BackgroundTasks, Depends, Header
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import json
import hashlib
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import hdbscan
import chromadb
from chromadb.config import Settings
import aiofiles
import asyncio
from jose import JWTError, jwt
from passlib.context import CryptContext
import fitz  # PyMuPDF for PDF extraction

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
if not SECRET_KEY:
    import secrets
    SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning("JWT_SECRET_KEY not set, using auto-generated key (will change on restart)")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer()

# Directories
DATA_INPUT_DIR = ROOT_DIR / 'datainput'
DATA_OUTPUT_DIR = ROOT_DIR / 'dataoutput'
KNOWLEDGE_DIR = ROOT_DIR / 'knowledge'
STATE_FILE = ROOT_DIR / 'state.json'

for d in [DATA_INPUT_DIR, DATA_OUTPUT_DIR, KNOWLEDGE_DIR]:
    d.mkdir(exist_ok=True)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# ChromaDB for RAG (in-memory, needs to be reloaded on startup)
chroma_client = chromadb.Client(Settings(anonymized_telemetry=False))
try:
    knowledge_collection = chroma_client.get_or_create_collection(
        name="knowledge_base",
        metadata={"description": "Base de conocimiento para SABIA"}
    )
except:
    knowledge_collection = chroma_client.create_collection(name="knowledge_base")

# Flag to track if knowledge base has been loaded
knowledge_base_loaded = False

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# ML Lite Mode - use random sampling instead of HDBSCAN clustering (for resource-constrained environments)
ML_LITE_MODE = os.environ.get('ML_LITE_MODE', 'false').lower() == 'true'

app = FastAPI(title="SABIA API - CRA", version="3.2.0", description="Asistente IA de la CRA para responder inquietudes ciudadanas sobre marcos tarifarios")
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== PYDANTIC MODELS ==============

# --- User Models ---
class UserRole:
    ADMIN = "admin"
    VALIDATOR = "validator"

class UserCreate(BaseModel):
    email: str
    password: str
    name: str
    role: str = UserRole.VALIDATOR

class UserLogin(BaseModel):
    email: str
    password: str

class UserModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    role: str = UserRole.VALIDATOR
    hashed_password: str
    is_active: bool = True
    assigned_petitions: List[str] = []  # IDs of petitions assigned to this validator
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    assigned_petitions_count: int = 0
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class ConfigModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cost_per_million_input: float = 0.075  # Gemini Flash default
    cost_per_million_output: float = 0.30
    similarity_threshold: float = 0.85
    max_iterations: int = 5
    sample_size_per_iteration: int = 15
    quality_threshold: float = 4.0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ConfigUpdate(BaseModel):
    cost_per_million_input: Optional[float] = None
    cost_per_million_output: Optional[float] = None
    similarity_threshold: Optional[float] = None
    max_iterations: Optional[int] = None
    sample_size_per_iteration: Optional[int] = None
    quality_threshold: Optional[float] = None

class PetitionModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str
    question_hash: str
    cluster_id: Optional[int] = None
    response: Optional[str] = None
    ai_score: Optional[float] = None
    human_score: Optional[float] = None
    iteration_generated: Optional[int] = None
    is_approved: bool = False
    is_cached: bool = False
    tokens_input: int = 0
    tokens_output: int = 0
    cost: float = 0.0
    assigned_to: Optional[str] = None  # User ID of assigned validator
    validated_by: Optional[str] = None  # User ID who validated
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class IterationModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    iteration_number: int
    status: str = "pending"  # pending, in_progress, awaiting_feedback, completed
    total_questions: int = 0
    processed_questions: int = 0
    avg_quality: float = 0.0
    total_cost: float = 0.0
    total_tokens_input: int = 0
    total_tokens_output: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DocumentModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    doc_type: str  # methodology, legal, training
    content: str
    chunks_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProcessStateModel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = "main_state"
    current_iteration: int = 0
    total_petitions: int = 0
    processed_petitions: int = 0
    unique_petitions: int = 0
    cached_responses: int = 0
    total_cost_estimated: float = 0.0
    total_cost_real: float = 0.0
    input_file_hash: Optional[str] = None
    status: str = "idle"  # idle, processing, awaiting_feedback, completed, aborted
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FeedbackItem(BaseModel):
    petition_id: str
    score: float  # 0-5

class FeedbackBatch(BaseModel):
    iteration_id: str
    feedbacks: List[FeedbackItem]

class StatsResponse(BaseModel):
    total_petitions: int
    unique_petitions: int
    processed_petitions: int
    cached_responses: int
    current_iteration: int
    avg_quality: float
    total_cost_estimated: float
    total_cost_real: float
    status: str
    iterations: List[Dict[str, Any]]
    quality_by_iteration: List[Dict[str, Any]]
    cost_by_iteration: List[Dict[str, Any]]

# ============== UTILITY FUNCTIONS ==============

def compute_hash(text: str) -> str:
    return hashlib.md5(text.strip().lower().encode()).hexdigest()

# ============== AUTHENTICATION FUNCTIONS ==============

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_user_by_email(email: str) -> Optional[Dict]:
    return await db.users.find_one({"email": email.lower()}, {"_id": 0})

async def get_user_by_id(user_id: str) -> Optional[Dict]:
    return await db.users.find_one({"id": user_id}, {"_id": 0})

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict:
    """Extract and validate user from JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    
    user = await get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    if not user.get("is_active", True):
        raise HTTPException(status_code=401, detail="Usuario desactivado")
    return user

async def get_current_admin(current_user: Dict = Depends(get_current_user)) -> Dict:
    """Require admin role"""
    if current_user.get("role") != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Acceso denegado. Se requiere rol de administrador.")
    return current_user

async def get_optional_user(authorization: Optional[str] = Header(None)) -> Optional[Dict]:
    """Get user if token provided, None otherwise (for public endpoints)"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.replace("Bearer ", "")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id:
            return await get_user_by_id(user_id)
    except:
        pass
    return None

async def create_default_admin():
    """Create default admin user if no users exist"""
    count = await db.users.count_documents({})
    if count == 0:
        admin = UserModel(
            email="admin@sirp-aseo.com",
            name="Administrador",
            role=UserRole.ADMIN,
            hashed_password=get_password_hash("admin123")
        )
        doc = admin.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        logger.info("Default admin user created: admin@sirp-aseo.com / admin123")

async def get_config() -> ConfigModel:
    doc = await db.config.find_one({"id": "main_config"}, {"_id": 0})
    if doc:
        if isinstance(doc.get('updated_at'), str):
            doc['updated_at'] = datetime.fromisoformat(doc['updated_at'])
        return ConfigModel(**doc)
    config = ConfigModel(id="main_config")
    doc = config.model_dump()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.config.insert_one(doc)
    return config

async def get_state() -> ProcessStateModel:
    doc = await db.process_state.find_one({"id": "main_state"}, {"_id": 0})
    if doc:
        if isinstance(doc.get('last_updated'), str):
            doc['last_updated'] = datetime.fromisoformat(doc['last_updated'])
        return ProcessStateModel(**doc)
    state = ProcessStateModel()
    doc = state.model_dump()
    doc['last_updated'] = doc['last_updated'].isoformat()
    await db.process_state.insert_one(doc)
    return state

async def update_state(updates: Dict[str, Any]):
    updates['last_updated'] = datetime.now(timezone.utc).isoformat()
    await db.process_state.update_one(
        {"id": "main_state"},
        {"$set": updates},
        upsert=True
    )

def calculate_question_complexity(question: str) -> float:
    """Calculate question complexity score (0-1)"""
    complexity = 0.0
    
    # Length factor
    if len(question) > 500:
        complexity += 0.3
    elif len(question) > 200:
        complexity += 0.15
    
    # Legal terms indicator
    legal_terms = ['normativa', 'ley', 'decreto', 'resolución', 'artículo', 'parágrafo', 
                   'jurisprudencia', 'constitución', 'regulación', 'sanción']
    term_count = sum(1 for term in legal_terms if term.lower() in question.lower())
    complexity += min(0.3, term_count * 0.1)
    
    # Multiple questions indicator
    question_marks = question.count('?')
    if question_marks > 2:
        complexity += 0.2
    elif question_marks > 1:
        complexity += 0.1
    
    # Technical terms
    technical_terms = ['tarifa', 'metodología', 'costo', 'subsidio', 'estratificación',
                       'aprovechamiento', 'disposición final', 'barrido', 'recolección']
    tech_count = sum(1 for term in technical_terms if term.lower() in question.lower())
    complexity += min(0.2, tech_count * 0.05)
    
    return min(1.0, complexity)

async def select_model_for_question(question: str, cluster_quality: float = None) -> str:
    """Select appropriate model based on question complexity and historical quality"""
    complexity = calculate_question_complexity(question)
    
    # Default thresholds
    if cluster_quality is not None and cluster_quality < 3.0:
        # Low historical quality - use more powerful model
        return "gemini-2.5-flash"  # Could escalate to Pro if available
    
    if complexity > 0.7:
        return "gemini-2.5-flash"  # High complexity
    
    return "gemini-2.5-flash"  # Default - most cost effective

async def generate_response_with_gemini(question: str, context: str, examples: List[Dict], use_pro: bool = False, has_relevant_data: bool = True) -> Dict:
    """Generate response using Gemini via emergentintegrations"""
    
    # Only return "Sin Datos" if there's truly no context at all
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
        
        # Check if response indicates no data - be more strict about this detection
        response_lower = response.lower().strip()
        no_training_data = (
            response_lower == "sin datos de entrenamiento" or
            response_lower.startswith("sin datos de entrenamiento.") or
            (len(response.strip()) < 50 and "sin datos" in response_lower)
        )
        
        # If the model says there's no data, standardize the response
        if no_training_data:
            response = "Sin Datos de entrenamiento"
        
        # Estimate tokens (rough approximation)
        tokens_input = len(prompt) // 4
        tokens_output = len(response) // 4
        
        # Calculate complexity for metrics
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

def cluster_questions_hdbscan(questions: List[str], min_cluster_size: int = 3, use_lite_mode: bool = False) -> Dict[str, Any]:
    """
    Cluster questions using HDBSCAN for intelligent sampling.
    Returns cluster assignments and representative samples from each cluster.
    
    Args:
        questions: List of questions to cluster
        min_cluster_size: Minimum cluster size
        use_lite_mode: If True, skip ML and use random sampling (for limited resources)
    """
    if len(questions) < min_cluster_size:
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "too_few_samples"}
    
    # Lite mode for resource-constrained environments
    if use_lite_mode or len(questions) > 5000:
        logger.info(f"Using lite mode for {len(questions)} questions (random sampling)")
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "lite_random"}
    
    try:
        # Vectorize questions using TF-IDF
        vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words=None,  # Keep Spanish stopwords for now
            ngram_range=(1, 2),
            min_df=1
        )
        tfidf_matrix = vectorizer.fit_transform(questions)
        
        # Apply HDBSCAN clustering
        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=1,
            metric='euclidean',
            cluster_selection_method='eom'
        )
        cluster_labels = clusterer.fit_predict(tfidf_matrix.toarray())
        
        n_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
        
        # Get cluster statistics
        cluster_counts = {}
        for label in cluster_labels:
            cluster_counts[label] = cluster_counts.get(label, 0) + 1
        
        logger.info(f"HDBSCAN clustering: {n_clusters} clusters found, {cluster_counts.get(-1, 0)} noise points")
        
        return {
            "clusters": cluster_labels.tolist(),
            "n_clusters": n_clusters,
            "cluster_counts": cluster_counts,
            "method": "hdbscan"
        }
    except MemoryError:
        logger.warning("MemoryError in HDBSCAN - falling back to random sampling")
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "memory_fallback"}
    except Exception as e:
        logger.error(f"Error in HDBSCAN clustering: {e}")
        # Fallback to simple clustering
        return {"clusters": [-1] * len(questions), "n_clusters": 0, "method": "error_fallback"}

def select_representative_samples(petitions: List[Dict], cluster_info: Dict, sample_size: int) -> List[str]:
    """
    Select representative samples from each cluster for balanced iteration sampling.
    Ensures diversity by picking from different clusters proportionally.
    """
    cluster_labels = cluster_info.get("clusters", [])
    n_clusters = cluster_info.get("n_clusters", 0)
    
    if n_clusters == 0 or len(cluster_labels) != len(petitions):
        # Fallback to random sampling
        indices = np.random.choice(len(petitions), min(sample_size, len(petitions)), replace=False)
        return [petitions[i]['id'] for i in indices]
    
    # Group petitions by cluster
    clusters = {}
    noise_points = []
    
    for i, (petition, label) in enumerate(zip(petitions, cluster_labels)):
        if label == -1:
            noise_points.append(petition['id'])
        else:
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(petition['id'])
    
    selected_ids = []
    
    # Calculate samples per cluster (proportional distribution)
    if clusters:
        total_clustered = sum(len(c) for c in clusters.values())
        samples_per_cluster = max(1, sample_size // (n_clusters + 1))  # +1 for noise
        
        # Select from each cluster
        for cluster_id, petition_ids in clusters.items():
            n_select = min(samples_per_cluster, len(petition_ids))
            selected = np.random.choice(petition_ids, n_select, replace=False).tolist()
            selected_ids.extend(selected)
    
    # Add some noise points for diversity
    remaining_slots = sample_size - len(selected_ids)
    if remaining_slots > 0 and noise_points:
        n_noise = min(remaining_slots, len(noise_points))
        noise_selected = np.random.choice(noise_points, n_noise, replace=False).tolist()
        selected_ids.extend(noise_selected)
    
    # If still need more, randomly select from unselected petitions
    if len(selected_ids) < sample_size:
        all_ids = [p['id'] for p in petitions]
        unselected = [pid for pid in all_ids if pid not in selected_ids]
        if unselected:
            additional = min(sample_size - len(selected_ids), len(unselected))
            additional_ids = np.random.choice(unselected, additional, replace=False).tolist()
            selected_ids.extend(additional_ids)
    
    logger.info(f"Selected {len(selected_ids)} samples from {n_clusters} clusters + {len(noise_points)} noise points")
    
    return selected_ids[:sample_size]

def get_relevant_context(question: str, n_results: int = 5) -> tuple:
    """
    Retrieve relevant context from ChromaDB.
    Returns tuple of (context_text, has_relevant_data, relevance_score)
    """
    global knowledge_base_loaded
    
    try:
        # Check if knowledge base is empty
        collection_count = knowledge_collection.count()
        if collection_count == 0:
            logger.warning("Knowledge base is empty - no documents loaded")
            return ("", False, 0.0)
        
        results = knowledge_collection.query(
            query_texts=[question],
            n_results=min(n_results, collection_count),  # Don't request more than available
            include=['documents', 'distances']
        )
        
        if results and results['documents'] and results['documents'][0]:
            documents = results['documents'][0]
            distances = results.get('distances', [[]])[0] if results.get('distances') else []
            
            # Calculate average relevance (lower distance = more relevant)
            # ChromaDB uses L2 distance with default embeddings
            avg_distance = sum(distances) / len(distances) if distances else 2.0
            min_distance = min(distances) if distances else 2.0
            
            # More permissive threshold: 
            # - avg_distance < 2.0 means at least some documents are somewhat related
            # - OR min_distance < 1.3 means at least one document is fairly relevant
            # These thresholds are more appropriate for legal/regulatory text
            has_relevant_data = (avg_distance < 2.0 or min_distance < 1.3) and len(documents) > 0
            
            # Log distances for debugging
            logger.info(f"Query distances - avg: {avg_distance:.3f}, min: {min_distance:.3f}, has_data: {has_relevant_data}")
            
            # Check if documents have meaningful content
            combined_text = "\n\n---\n\n".join(documents)
            if len(combined_text.strip()) < 50:
                has_relevant_data = False
            
            # Calculate relevance score (0-1, higher is better)
            relevance_score = max(0.0, 1.0 - min(avg_distance, 2.0) / 2.0)
            
            return (combined_text, has_relevant_data, relevance_score)
        
        return ("", False, 0.0)
    except Exception as e:
        logger.error(f"Error retrieving context: {e}")
        return ("", False, 0.0)

async def get_approved_examples() -> List[Dict]:
    """Get approved examples for few-shot learning"""
    examples = await db.petitions.find(
        {"is_approved": True, "human_score": {"$gte": 4}},
        {"_id": 0, "question": 1, "response": 1, "human_score": 1}
    ).sort("human_score", -1).limit(5).to_list(5)
    return examples

def extract_text_from_pdf(pdf_content: bytes) -> str:
    """
    Extract text from PDF using PyMuPDF (fitz) with improved quality.
    Handles text-based PDFs, maintains structure, and extracts tables.
    """
    try:
        # Open PDF from bytes
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        
        full_text = []
        
        for page_num, page in enumerate(doc):
            # Extract text with layout preservation
            text = page.get_text("text")
            
            if text.strip():
                # Add page marker for reference
                full_text.append(f"\n--- Página {page_num + 1} ---\n")
                full_text.append(text)
            
            # Try to extract tables if present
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
        
        # Clean up the text
        # Remove excessive whitespace while preserving paragraph structure
        import re
        extracted_text = re.sub(r'\n{3,}', '\n\n', extracted_text)
        extracted_text = re.sub(r' {2,}', ' ', extracted_text)
        
        logger.info(f"PDF extraction successful: {len(extracted_text)} characters extracted")
        return extracted_text
        
    except Exception as e:
        logger.error(f"Error extracting PDF text: {e}")
        return ""

# ============== API ENDPOINTS ==============

@api_router.get("/")
async def root():
    return {"message": "SIRP-Aseo API v2.0", "status": "operational", "auth": "enabled"}

@api_router.get("/health")
async def health_check():
    """Health check endpoint with database verification"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "unknown",
        "auth": "enabled",
        "version": "3.2.0"
    }
    
    # Check database connection
    try:
        await db.command("ping")
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status

# ============== AUTHENTICATION ENDPOINTS ==============

@api_router.post("/auth/register", response_model=UserResponse)
async def register_user(user_data: UserCreate, current_admin: Dict = Depends(get_current_admin)):
    """Register a new user (admin only)"""
    # Check if email exists
    existing = await get_user_by_email(user_data.email)
    if existing:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    # Validate role
    if user_data.role not in [UserRole.ADMIN, UserRole.VALIDATOR]:
        raise HTTPException(status_code=400, detail="Rol inválido")
    
    user = UserModel(
        email=user_data.email.lower(),
        name=user_data.name,
        role=user_data.role,
        hashed_password=get_password_hash(user_data.password)
    )
    
    doc = user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc)
    
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        assigned_petitions_count=0,
        created_at=user.created_at
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Login and get access token"""
    # Create default admin if no users exist
    await create_default_admin()
    
    user = await get_user_by_email(credentials.email)
    if not user or not verify_password(credentials.password, user['hashed_password']):
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    
    if not user.get('is_active', True):
        raise HTTPException(status_code=401, detail="Usuario desactivado")
    
    access_token = create_access_token(data={"sub": user['id'], "role": user['role']})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user['id'],
            email=user['email'],
            name=user['name'],
            role=user['role'],
            is_active=user.get('is_active', True),
            assigned_petitions_count=len(user.get('assigned_petitions', [])),
            created_at=datetime.fromisoformat(user['created_at']) if isinstance(user['created_at'], str) else user['created_at']
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: Dict = Depends(get_current_user)):
    """Get current user information"""
    return UserResponse(
        id=current_user['id'],
        email=current_user['email'],
        name=current_user['name'],
        role=current_user['role'],
        is_active=current_user.get('is_active', True),
        assigned_petitions_count=len(current_user.get('assigned_petitions', [])),
        created_at=datetime.fromisoformat(current_user['created_at']) if isinstance(current_user['created_at'], str) else current_user['created_at']
    )

# ============== USER MANAGEMENT ENDPOINTS (Admin only) ==============

@api_router.get("/users", response_model=List[UserResponse])
async def list_users(current_admin: Dict = Depends(get_current_admin)):
    """List all users (admin only)"""
    users = await db.users.find({}, {"_id": 0, "hashed_password": 0}).to_list(100)
    result = []
    for u in users:
        result.append(UserResponse(
            id=u['id'],
            email=u['email'],
            name=u['name'],
            role=u['role'],
            is_active=u.get('is_active', True),
            assigned_petitions_count=len(u.get('assigned_petitions', [])),
            created_at=datetime.fromisoformat(u['created_at']) if isinstance(u['created_at'], str) else u['created_at']
        ))
    return result

@api_router.put("/users/{user_id}/toggle-active")
async def toggle_user_active(user_id: str, current_admin: Dict = Depends(get_current_admin)):
    """Toggle user active status (admin only)"""
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Prevent admin from deactivating themselves
    if user_id == current_admin['id']:
        raise HTTPException(status_code=400, detail="No puede desactivarse a sí mismo")
    
    new_status = not user.get('is_active', True)
    await db.users.update_one({"id": user_id}, {"$set": {"is_active": new_status}})
    
    return {"message": f"Usuario {'activado' if new_status else 'desactivado'}", "is_active": new_status}

@api_router.delete("/users/{user_id}")
async def delete_user(user_id: str, current_admin: Dict = Depends(get_current_admin)):
    """Delete a user (admin only)"""
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    if user_id == current_admin['id']:
        raise HTTPException(status_code=400, detail="No puede eliminarse a sí mismo")
    
    # Unassign petitions from this user
    await db.petitions.update_many(
        {"assigned_to": user_id},
        {"$set": {"assigned_to": None}}
    )
    
    await db.users.delete_one({"id": user_id})
    return {"message": "Usuario eliminado"}

@api_router.post("/users/{user_id}/assign-petitions")
async def assign_petitions_to_user(user_id: str, petition_ids: List[str], current_admin: Dict = Depends(get_current_admin)):
    """Assign petitions to a validator (admin only)"""
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    if user['role'] != UserRole.VALIDATOR:
        raise HTTPException(status_code=400, detail="Solo se pueden asignar peticiones a validadores")
    
    # Update petitions
    for pid in petition_ids:
        await db.petitions.update_one(
            {"id": pid},
            {"$set": {"assigned_to": user_id}}
        )
    
    # Update user's assigned list
    current_assigned = user.get('assigned_petitions', [])
    new_assigned = list(set(current_assigned + petition_ids))
    await db.users.update_one({"id": user_id}, {"$set": {"assigned_petitions": new_assigned}})
    
    return {"message": f"{len(petition_ids)} peticiones asignadas", "total_assigned": len(new_assigned)}

@api_router.post("/users/auto-assign-iteration/{iteration_number}")
async def auto_assign_iteration_petitions(iteration_number: int, current_admin: Dict = Depends(get_current_admin)):
    """Auto-distribute iteration petitions among validators (admin only)"""
    # Get all validators
    validators = await db.users.find({"role": UserRole.VALIDATOR, "is_active": True}, {"_id": 0}).to_list(100)
    if not validators:
        raise HTTPException(status_code=400, detail="No hay validadores activos")
    
    # Get petitions from iteration
    petitions = await db.petitions.find(
        {"iteration_generated": iteration_number, "response": {"$ne": None}, "assigned_to": None},
        {"_id": 0, "id": 1}
    ).to_list(1000)
    
    if not petitions:
        raise HTTPException(status_code=400, detail="No hay peticiones sin asignar en esta iteración")
    
    # Distribute evenly
    petition_ids = [p['id'] for p in petitions]
    assignments = {v['id']: [] for v in validators}
    
    for i, pid in enumerate(petition_ids):
        validator_id = validators[i % len(validators)]['id']
        assignments[validator_id].append(pid)
    
    # Apply assignments
    for validator_id, pids in assignments.items():
        if pids:
            for pid in pids:
                await db.petitions.update_one({"id": pid}, {"$set": {"assigned_to": validator_id}})
            
            # Update validator's list
            validator = await get_user_by_id(validator_id)
            current = validator.get('assigned_petitions', [])
            await db.users.update_one(
                {"id": validator_id},
                {"$set": {"assigned_petitions": list(set(current + pids))}}
            )
    
    return {
        "message": f"{len(petition_ids)} peticiones distribuidas entre {len(validators)} validadores",
        "distribution": {v['name']: len(assignments[v['id']]) for v in validators}
    }

# ============== VALIDATOR ENDPOINTS ==============

@api_router.get("/validator/my-petitions")
async def get_my_assigned_petitions(current_user: Dict = Depends(get_current_user)):
    """Get petitions assigned to current validator"""
    if current_user['role'] == UserRole.ADMIN:
        # Admins see all petitions awaiting feedback
        petitions = await db.petitions.find(
            {"response": {"$ne": None}},
            {"_id": 0}
        ).to_list(1000)
    else:
        # Validators only see their assigned petitions
        petitions = await db.petitions.find(
            {"assigned_to": current_user['id']},
            {"_id": 0}
        ).to_list(1000)
    
    for p in petitions:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    
    return {
        "petitions": petitions,
        "total": len(petitions),
        "pending_validation": sum(1 for p in petitions if p.get('human_score') is None)
    }

@api_router.post("/validator/submit-feedback")
async def validator_submit_feedback(feedback: FeedbackBatch, current_user: Dict = Depends(get_current_user)):
    """Submit feedback for assigned petitions"""
    iteration = await db.iterations.find_one({"id": feedback.iteration_id}, {"_id": 0})
    if not iteration:
        raise HTTPException(status_code=404, detail="Iteración no encontrada")
    
    scores = []
    config = await get_config()
    
    for fb in feedback.feedbacks:
        # Verify petition is assigned to this user (or user is admin)
        petition = await db.petitions.find_one({"id": fb.petition_id}, {"_id": 0})
        if not petition:
            continue
        
        if current_user['role'] != UserRole.ADMIN and petition.get('assigned_to') != current_user['id']:
            continue  # Skip petitions not assigned to this validator
        
        scores.append(fb.score)
        is_approved = fb.score >= config.quality_threshold
        
        await db.petitions.update_one(
            {"id": fb.petition_id},
            {"$set": {
                "human_score": fb.score,
                "is_approved": is_approved,
                "validated_by": current_user['id']
            }}
        )
    
    if not scores:
        raise HTTPException(status_code=400, detail="No se encontraron peticiones válidas para calificar")
    
    avg_quality = sum(scores) / len(scores)
    
    # Check if all petitions in iteration are validated
    total_in_iter = await db.petitions.count_documents({"iteration_generated": iteration['iteration_number']})
    validated_in_iter = await db.petitions.count_documents({
        "iteration_generated": iteration['iteration_number'],
        "human_score": {"$ne": None}
    })
    
    if validated_in_iter >= total_in_iter:
        # All validated, update iteration status
        all_scores = await db.petitions.find(
            {"iteration_generated": iteration['iteration_number'], "human_score": {"$ne": None}},
            {"_id": 0, "human_score": 1}
        ).to_list(1000)
        
        overall_avg = sum(p['human_score'] for p in all_scores) / len(all_scores)
        
        await db.iterations.update_one(
            {"id": feedback.iteration_id},
            {"$set": {"status": "completed", "avg_quality": round(overall_avg, 2)}}
        )
        
        # Update state
        state = await get_state()
        if overall_avg >= config.quality_threshold and state.current_iteration >= 2:
            await update_state({"status": "ready_for_production"})
        else:
            await update_state({"status": "ready"})
    
    return {
        "message": "Feedback registrado",
        "validated_count": len(scores),
        "avg_quality": round(avg_quality, 2),
        "approved_count": sum(1 for s in scores if s >= config.quality_threshold),
        "iteration_progress": f"{validated_in_iter}/{total_in_iter}"
    }
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# --- Configuration ---
@api_router.get("/config", response_model=ConfigModel)
async def get_configuration():
    return await get_config()

@api_router.put("/config", response_model=ConfigModel)
async def update_configuration(config_update: ConfigUpdate):
    config = await get_config()
    update_data = config_update.model_dump(exclude_unset=True)
    if update_data:
        update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
        await db.config.update_one({"id": "main_config"}, {"$set": update_data})
    return await get_config()

# --- State ---
@api_router.get("/state", response_model=ProcessStateModel)
async def get_process_state():
    return await get_state()

@api_router.post("/state/reset")
async def reset_state():
    await db.process_state.delete_many({})
    await db.petitions.delete_many({})
    await db.iterations.delete_many({})
    state = ProcessStateModel()
    doc = state.model_dump()
    doc['last_updated'] = doc['last_updated'].isoformat()
    await db.process_state.insert_one(doc)
    return {"message": "Estado reiniciado correctamente"}

# --- File Upload ---
@api_router.post("/upload-excel")
async def upload_excel(file: UploadFile = File(...)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Formato de archivo no válido. Use Excel (.xlsx o .xls)")
    
    file_path = DATA_INPUT_DIR / file.filename
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Read and process Excel
    try:
        df = pd.read_excel(file_path)
        logger.info(f"Excel loaded with columns: {list(df.columns)}")
        logger.info(f"Total rows: {len(df)}")
        
        # ============ VALIDACIÓN DE ESTRUCTURA ============
        if df.empty:
            raise HTTPException(status_code=400, detail="El archivo Excel está vacío")
        
        if len(df.columns) < 1:
            raise HTTPException(status_code=400, detail="El archivo Excel no tiene columnas válidas")
        
        # Find the question column - multiple detection strategies
        question_col = None
        detection_method = None
        
        # Strategy 1: Look for columns with common question-related names
        question_keywords = ['pregunta', 'question', 'consulta', 'peticion', 'solicitud', 'modelo', 'unica', 'descripcion']
        for col in df.columns:
            col_lower = str(col).lower()
            if any(kw in col_lower for kw in question_keywords):
                question_col = col
                detection_method = f"keyword_match:{col}"
                logger.info(f"Found question column by keyword: {col}")
                break
        
        # Strategy 2: Column H (index 7) as specified in requirements
        if question_col is None and len(df.columns) > 7:
            potential_col = df.columns[7]
            # Validate that column H has text content
            if df[potential_col].dtype == 'object' and df[potential_col].notna().sum() > 0:
                question_col = potential_col
                detection_method = "column_H_index"
                logger.info(f"Using column H (index 7): {question_col}")
        
        # Strategy 3: First text column with longest average content
        if question_col is None:
            text_cols = []
            for col in df.columns:
                if df[col].dtype == 'object':
                    non_null = df[col].dropna()
                    if len(non_null) > 0:
                        avg_len = non_null.astype(str).str.len().mean()
                        text_cols.append((col, avg_len, len(non_null)))
            if text_cols:
                # Prefer columns with more content and more non-null values
                best_col = max(text_cols, key=lambda x: (x[1] * 0.7 + x[2] * 0.3))
                question_col = best_col[0]
                detection_method = f"longest_text:{question_col}"
                logger.info(f"Using longest text column: {question_col}")
        
        # Strategy 4: Fallback to first column
        if question_col is None:
            question_col = df.columns[0]
            detection_method = "fallback_first"
            logger.info(f"Fallback to first column: {question_col}")
        
        # ============ VALIDACIÓN DE CONTENIDO ============
        # Check if the detected column has valid content
        valid_questions = df[question_col].dropna()
        valid_questions = valid_questions[valid_questions.astype(str).str.strip() != '']
        valid_questions = valid_questions[valid_questions.astype(str) != 'nan']
        
        if len(valid_questions) == 0:
            raise HTTPException(
                status_code=400, 
                detail=f"La columna '{question_col}' no contiene preguntas válidas. "
                       f"Asegúrese de que el archivo tenga datos en la columna correcta."
            )
        
        # Warn if less than 50% of rows have valid questions
        validity_rate = len(valid_questions) / len(df) * 100
        if validity_rate < 50:
            logger.warning(f"Low validity rate: {validity_rate:.1f}% of rows have valid questions")
        
        # Process petitions
        file_hash = compute_hash(content.decode('latin-1', errors='ignore'))
        existing_state = await get_state()
        
        # Clear previous petitions if new file
        if existing_state.input_file_hash != file_hash:
            await db.petitions.delete_many({})
        
        petitions = []
        unique_hashes = set()
        skipped_rows = 0
        
        for idx, row in df.iterrows():
            question = str(row[question_col]).strip()
            if not question or question == 'nan' or question == 'None' or len(question) < 10:
                skipped_rows += 1
                continue
            
            q_hash = compute_hash(question)
            if q_hash not in unique_hashes:
                unique_hashes.add(q_hash)
                petition = PetitionModel(
                    question=question,
                    question_hash=q_hash
                )
                petitions.append(petition.model_dump())
        
        # Save to database
        if petitions:
            for p in petitions:
                p['created_at'] = p['created_at'].isoformat()
            await db.petitions.insert_many(petitions)
        
        # Update state
        config = await get_config()
        estimated_chars = sum(len(p['question']) for p in petitions)
        estimated_tokens = estimated_chars * 1.5
        estimated_cost = (estimated_tokens / 1_000_000) * config.cost_per_million_input * 2
        
        await update_state({
            "total_petitions": len(df),
            "unique_petitions": len(petitions),
            "processed_petitions": 0,
            "cached_responses": 0,
            "current_iteration": 0,
            "total_cost_estimated": round(estimated_cost, 4),
            "total_cost_real": 0.0,
            "input_file_hash": file_hash,
            "status": "ready"
        })
        
        # Calculate duplicates
        duplicates_found = len(df) - len(petitions) - skipped_rows
        
        return {
            "message": "Archivo procesado correctamente",
            "total_rows": len(df),
            "unique_petitions": len(petitions),
            "duplicates_found": duplicates_found,
            "skipped_rows": skipped_rows,
            "validity_rate": round(len(petitions) / max(len(df), 1) * 100, 1),
            "estimated_cost": round(estimated_cost, 4),
            "file_hash": file_hash,
            "column_detected": str(question_col),
            "detection_method": detection_method,
            "columns_available": list(df.columns)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing Excel: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error procesando archivo: {str(e)}. Verifique que el archivo sea un Excel válido con datos.")

# --- Documents (Knowledge Base) ---
@api_router.post("/documents")
async def upload_document(file: UploadFile = File(...), doc_type: str = "methodology"):
    """Upload a single document to the knowledge base"""
    content = await file.read()
    text_content = content.decode('utf-8', errors='ignore')
    
    # Chunk the document
    chunk_size = 1000
    chunks = [text_content[i:i+chunk_size] for i in range(0, len(text_content), chunk_size)]
    
    doc = DocumentModel(
        name=file.filename,
        doc_type=doc_type,
        content=text_content,
        chunks_count=len(chunks)
    )
    
    # Save to MongoDB
    doc_dict = doc.model_dump()
    doc_dict['created_at'] = doc_dict['created_at'].isoformat()
    await db.documents.insert_one(doc_dict)
    
    # Add to ChromaDB
    ids = [f"{doc.id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"doc_id": doc.id, "doc_type": doc_type, "chunk_index": i} for i in range(len(chunks))]
    
    knowledge_collection.add(
        documents=chunks,
        ids=ids,
        metadatas=metadatas
    )
    
    return {
        "message": "Documento agregado a la base de conocimiento",
        "document_id": doc.id,
        "chunks_created": len(chunks)
    }

@api_router.post("/documents/batch")
async def upload_multiple_documents(files: List[UploadFile] = File(...), doc_type: str = "methodology"):
    """Upload multiple documents to the knowledge base at once"""
    results = []
    total_chunks = 0
    errors = []
    
    for file in files:
        try:
            content = await file.read()
            
            # Detect file type and extract text
            filename_lower = file.filename.lower()
            
            if filename_lower.endswith('.pdf'):
                # Use PyMuPDF for high-quality PDF extraction
                text_content = extract_text_from_pdf(content)
                if not text_content or len(text_content.strip()) < 100:
                    # PDF extraction failed - don't store garbage
                    errors.append({
                        "filename": file.filename, 
                        "error": "No se pudo extraer texto del PDF. El archivo puede estar protegido, escaneado (imagen) o corrupto."
                    })
                    continue
            elif filename_lower.endswith(('.docx', '.doc')):
                # For Word documents - basic extraction
                text_content = content.decode('utf-8', errors='ignore')
            else:
                # Text-based files (txt, md, etc.)
                text_content = content.decode('utf-8', errors='ignore')
            
            if len(text_content.strip()) < 10:
                errors.append({"filename": file.filename, "error": "Archivo vacío o sin contenido legible"})
                continue
            
            # Improved chunking with semantic boundaries
            chunk_size = 1500  # Larger chunks for better context
            overlap = 200  # More overlap for continuity
            chunks = []
            
            # Try to split on paragraph boundaries
            paragraphs = text_content.split('\n\n')
            current_chunk = ""
            
            for para in paragraphs:
                if len(current_chunk) + len(para) < chunk_size:
                    current_chunk += para + "\n\n"
                else:
                    if len(current_chunk.strip()) > 50:
                        chunks.append(current_chunk.strip())
                    current_chunk = para + "\n\n"
            
            # Add the last chunk
            if len(current_chunk.strip()) > 50:
                chunks.append(current_chunk.strip())
            
            # If paragraph splitting didn't work well, fall back to character-based
            if len(chunks) == 0:
                for i in range(0, len(text_content), chunk_size - overlap):
                    chunk = text_content[i:i + chunk_size]
                    if len(chunk.strip()) > 50:
                        chunks.append(chunk)
            
            if not chunks:
                errors.append({"filename": file.filename, "error": "No se pudieron generar fragmentos válidos"})
                continue
            
            doc = DocumentModel(
                name=file.filename,
                doc_type=doc_type,
                content=text_content[:10000],  # Store first 10k chars for preview
                chunks_count=len(chunks)
            )
            
            # Save document metadata to MongoDB
            doc_dict = doc.model_dump()
            doc_dict['created_at'] = doc_dict['created_at'].isoformat()
            await db.documents.insert_one(doc_dict)
            
            # Save chunks to MongoDB for persistence (ChromaDB is in-memory)
            chunks_to_store = [
                {
                    "id": f"{doc.id}_chunk_{i}",
                    "doc_id": doc.id,
                    "doc_type": doc_type,
                    "filename": file.filename,
                    "chunk_index": i,
                    "content": chunk
                }
                for i, chunk in enumerate(chunks)
            ]
            if chunks_to_store:
                await db.chunks.insert_many(chunks_to_store)
            
            # Add to ChromaDB
            ids = [f"{doc.id}_chunk_{i}" for i in range(len(chunks))]
            metadatas = [{"doc_id": doc.id, "doc_type": doc_type, "chunk_index": i, "filename": file.filename} for i in range(len(chunks))]
            
            knowledge_collection.add(
                documents=chunks,
                ids=ids,
                metadatas=metadatas
            )
            
            total_chunks += len(chunks)
            results.append({
                "filename": file.filename,
                "document_id": doc.id,
                "chunks_created": len(chunks),
                "content_length": len(text_content),
                "status": "success"
            })
            
            logger.info(f"Document uploaded: {file.filename} - {len(chunks)} chunks, {len(text_content)} chars")
            
        except Exception as e:
            logger.error(f"Error processing file {file.filename}: {e}")
            errors.append({"filename": file.filename, "error": str(e)})
    
    return {
        "message": f"{len(results)} documento(s) agregado(s) a la base de conocimiento",
        "total_documents": len(results),
        "total_chunks": total_chunks,
        "documents": results,
        "errors": errors if errors else None
    }

@api_router.get("/documents")
async def list_documents():
    docs = await db.documents.find({}, {"_id": 0, "content": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc.get('created_at'), str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return docs


@api_router.get("/documents/status")
async def get_documents_status():
    """Get status of the knowledge base and documents"""
    docs_count = await db.documents.count_documents({})
    chunks_count = await db.chunks.count_documents({})
    chromadb_count = knowledge_collection.count()
    
    # Check if documents have corrupted content
    corrupted_docs = []
    docs = await db.documents.find({}, {"_id": 0, "id": 1, "name": 1, "content": 1}).to_list(100)
    for doc in docs:
        content = doc.get('content', '')
        if content.startswith('%PDF') or content.startswith('PK'):
            corrupted_docs.append(doc.get('name', 'unknown'))
    
    return {
        "total_documents": docs_count,
        "total_chunks_in_db": chunks_count,
        "total_chunks_in_memory": chromadb_count,
        "corrupted_documents": corrupted_docs,
        "needs_reupload": len(corrupted_docs) > 0 and chunks_count == 0,
        "status": "healthy" if chromadb_count > 0 else "needs_documents"
    }


@api_router.delete("/documents/clear-all")
async def clear_all_documents(current_admin: Dict = Depends(get_current_admin)):
    """Clear all documents and chunks to allow fresh upload"""
    global knowledge_collection
    
    # Clear MongoDB collections
    await db.documents.delete_many({})
    await db.chunks.delete_many({})
    
    # Clear ChromaDB
    try:
        chroma_client.delete_collection("knowledge_base")
    except:
        pass
    
    knowledge_collection = chroma_client.create_collection(
        name="knowledge_base",
        metadata={"description": "Base de conocimiento para SABIA"}
    )
    
    return {"message": "Todos los documentos y chunks han sido eliminados. Puede volver a subir los documentos."}


@api_router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    result = await db.documents.delete_one({"id": doc_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    
    # Remove chunks from MongoDB
    await db.chunks.delete_many({"doc_id": doc_id})
    
    # Remove from ChromaDB
    try:
        existing_ids = knowledge_collection.get(where={"doc_id": doc_id})
        if existing_ids and existing_ids['ids']:
            knowledge_collection.delete(ids=existing_ids['ids'])
    except:
        pass
    
    return {"message": "Documento eliminado"}

# --- Iterations ---
@api_router.get("/iterations")
async def list_iterations():
    iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", -1).to_list(100)
    for it in iterations:
        for field in ['started_at', 'completed_at', 'created_at']:
            if isinstance(it.get(field), str):
                it[field] = datetime.fromisoformat(it[field])
    return iterations

@api_router.post("/iterations/start")
async def start_iteration():
    state = await get_state()
    config = await get_config()
    
    if state.status not in ['ready', 'awaiting_feedback', 'idle']:
        if state.current_iteration >= config.max_iterations:
            raise HTTPException(status_code=400, detail="Máximo de iteraciones alcanzado")
    
    new_iteration_num = state.current_iteration + 1
    
    # Get unprocessed petitions for sampling
    unprocessed = await db.petitions.find(
        {"response": None},
        {"_id": 0}
    ).to_list(1000)
    
    if not unprocessed:
        raise HTTPException(status_code=400, detail="No hay peticiones pendientes de procesar")
    
    # INTELLIGENT SAMPLING using HDBSCAN clustering
    sample_size = min(config.sample_size_per_iteration, len(unprocessed))
    
    # Extract questions for clustering
    questions = [p['question'] for p in unprocessed]
    
    # Perform clustering (use lite mode if configured or too many questions)
    cluster_info = cluster_questions_hdbscan(questions, min_cluster_size=3, use_lite_mode=ML_LITE_MODE)
    
    # Select representative samples from each cluster
    sample_ids = select_representative_samples(unprocessed, cluster_info, sample_size)
    
    logger.info(f"Iteration {new_iteration_num}: Selected {len(sample_ids)} samples using {cluster_info['method']} clustering ({cluster_info['n_clusters']} clusters)")
    
    # Create iteration record
    iteration = IterationModel(
        iteration_number=new_iteration_num,
        status="in_progress",
        total_questions=len(sample_ids),
        started_at=datetime.now(timezone.utc)
    )
    
    it_dict = iteration.model_dump()
    for field in ['started_at', 'completed_at', 'created_at']:
        if it_dict.get(field):
            it_dict[field] = it_dict[field].isoformat()
    
    # Add clustering metadata
    it_dict['clustering_method'] = cluster_info['method']
    it_dict['n_clusters'] = cluster_info['n_clusters']
    
    await db.iterations.insert_one(it_dict)
    
    await update_state({
        "current_iteration": new_iteration_num,
        "status": "processing"
    })
    
    # Process samples
    approved_examples = await get_approved_examples()
    total_cost = 0.0
    total_tokens_in = 0
    total_tokens_out = 0
    
    for pet_id in sample_ids:
        petition = await db.petitions.find_one({"id": pet_id}, {"_id": 0})
        if not petition:
            continue
        
        # Check cache
        cached = await db.petitions.find_one(
            {"question_hash": petition['question_hash'], "response": {"$ne": None}, "id": {"$ne": pet_id}},
            {"_id": 0}
        )
        
        if cached:
            await db.petitions.update_one(
                {"id": pet_id},
                {"$set": {
                    "response": cached['response'],
                    "is_cached": True,
                    "iteration_generated": new_iteration_num
                }}
            )
            continue
        
        # Generate with AI
        context, has_relevant_data, relevance_score = get_relevant_context(petition['question'])
        result = await generate_response_with_gemini(
            petition['question'],
            context,
            approved_examples,
            has_relevant_data=has_relevant_data
        )
        
        # Calculate cost
        config = await get_config()
        cost = (result['tokens_input'] / 1_000_000) * config.cost_per_million_input
        cost += (result['tokens_output'] / 1_000_000) * config.cost_per_million_output
        
        total_cost += cost
        total_tokens_in += result['tokens_input']
        total_tokens_out += result['tokens_output']
        
        # Track if no training data
        no_data_flag = result.get('no_training_data', False)
        
        # Update petition
        await db.petitions.update_one(
            {"id": pet_id},
            {"$set": {
                "response": result['response'],
                "tokens_input": result['tokens_input'],
                "tokens_output": result['tokens_output'],
                "cost": round(cost, 6),
                "iteration_generated": new_iteration_num,
                "no_training_data": no_data_flag,
                "relevance_score": round(relevance_score, 3)
            }}
        )
    
    # Generate report of questions without training data
    no_data_report = await generate_no_data_report(new_iteration_num)
    
    # Update iteration with no-data report
    await db.iterations.update_one(
        {"id": iteration.id},
        {"$set": {
            "status": "awaiting_feedback",
            "processed_questions": sample_size,
            "total_cost": round(total_cost, 4),
            "total_tokens_input": total_tokens_in,
            "total_tokens_output": total_tokens_out,
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "questions_without_data": no_data_report.get('count', 0)
        }}
    )
    
    # Update global state
    current_state = await get_state()
    await update_state({
        "status": "awaiting_feedback",
        "total_cost_real": round(current_state.total_cost_real + total_cost, 4),
        "processed_petitions": current_state.processed_petitions + sample_size
    })
    
    return {
        "iteration_id": iteration.id,
        "iteration_number": new_iteration_num,
        "questions_processed": sample_size,
        "cost": round(total_cost, 4)
    }

@api_router.get("/iterations/{iteration_id}/petitions")
async def get_iteration_petitions(iteration_id: str):
    iteration = await db.iterations.find_one({"id": iteration_id}, {"_id": 0})
    if not iteration:
        raise HTTPException(status_code=404, detail="Iteración no encontrada")
    
    petitions = await db.petitions.find(
        {"iteration_generated": iteration['iteration_number']},
        {"_id": 0}
    ).to_list(1000)
    
    for p in petitions:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    
    return petitions

@api_router.post("/feedback")
async def submit_feedback(feedback: FeedbackBatch, current_user: Dict = Depends(get_current_user)):
    """Submit feedback for petitions (updates who validated each petition)"""
    iteration = await db.iterations.find_one({"id": feedback.iteration_id}, {"_id": 0})
    if not iteration:
        raise HTTPException(status_code=404, detail="Iteración no encontrada")
    
    scores = []
    config = await get_config()
    
    for fb in feedback.feedbacks:
        scores.append(fb.score)
        is_approved = fb.score >= config.quality_threshold
        
        await db.petitions.update_one(
            {"id": fb.petition_id},
            {"$set": {
                "human_score": fb.score,
                "is_approved": is_approved,
                "validated_by": current_user['id'],
                "validated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    
    avg_quality = sum(scores) / len(scores) if scores else 0
    
    # Update iteration
    await db.iterations.update_one(
        {"id": feedback.iteration_id},
        {"$set": {
            "status": "completed",
            "avg_quality": round(avg_quality, 2)
        }}
    )
    
    # Update state
    state = await get_state()
    if avg_quality >= config.quality_threshold and state.current_iteration >= 2:
        await update_state({"status": "ready_for_production"})
    else:
        await update_state({"status": "ready"})
    
    return {
        "message": "Feedback registrado",
        "avg_quality": round(avg_quality, 2),
        "approved_count": sum(1 for s in scores if s >= config.quality_threshold)
    }

@api_router.post("/process-all")
async def process_all_pending():
    """Process all remaining petitions (production mode)"""
    state = await get_state()
    config = await get_config()
    
    pending = await db.petitions.find(
        {"response": None},
        {"_id": 0}
    ).to_list(10000)
    
    if not pending:
        return {"message": "No hay peticiones pendientes"}
    
    approved_examples = await get_approved_examples()
    total_cost = 0.0
    processed = 0
    
    for petition in pending:
        # Check cache
        cached = await db.petitions.find_one(
            {"question_hash": petition['question_hash'], "response": {"$ne": None}, "id": {"$ne": petition['id']}},
            {"_id": 0}
        )
        
        if cached:
            await db.petitions.update_one(
                {"id": petition['id']},
                {"$set": {
                    "response": cached['response'],
                    "is_cached": True,
                    "iteration_generated": state.current_iteration
                }}
            )
            processed += 1
            continue
        
        # Generate with AI
        context = get_relevant_context(petition['question'])
        result = await generate_response_with_gemini(
            petition['question'],
            context,
            approved_examples
        )
        
        cost = (result['tokens_input'] / 1_000_000) * config.cost_per_million_input
        cost += (result['tokens_output'] / 1_000_000) * config.cost_per_million_output
        total_cost += cost
        
        await db.petitions.update_one(
            {"id": petition['id']},
            {"$set": {
                "response": result['response'],
                "tokens_input": result['tokens_input'],
                "tokens_output": result['tokens_output'],
                "cost": round(cost, 6),
                "iteration_generated": state.current_iteration
            }}
        )
        processed += 1
    
    await update_state({
        "status": "completed",
        "processed_petitions": state.processed_petitions + processed,
        "total_cost_real": round(state.total_cost_real + total_cost, 4)
    })
    
    return {
        "message": "Procesamiento completo",
        "processed": processed,
        "total_cost": round(total_cost, 4)
    }

@api_router.get("/export/{iteration_number}")
async def export_iteration(iteration_number: int):
    """Export iteration results to Excel"""
    petitions = await db.petitions.find(
        {"iteration_generated": iteration_number},
        {"_id": 0}
    ).to_list(10000)
    
    if not petitions:
        raise HTTPException(status_code=404, detail="No hay datos para exportar")
    
    df = pd.DataFrame(petitions)
    output_path = DATA_OUTPUT_DIR / f"salida_iteracion_{iteration_number}.xlsx"
    df.to_excel(output_path, index=False)
    
    return FileResponse(
        path=str(output_path),
        filename=f"salida_iteracion_{iteration_number}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@api_router.get("/export-all")
async def export_all():
    """Export all petitions to Excel"""
    petitions = await db.petitions.find({}, {"_id": 0}).to_list(100000)
    
    if not petitions:
        raise HTTPException(status_code=404, detail="No hay datos para exportar")
    
    df = pd.DataFrame(petitions)
    output_path = DATA_OUTPUT_DIR / "resultados_completos.xlsx"
    df.to_excel(output_path, index=False)
    
    return FileResponse(
        path=str(output_path),
        filename="resultados_completos.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@api_router.get("/export-final")
async def export_final_results():
    """
    Export final results matching original input format plus 3 additional columns:
    - respuesta: AI generated response
    - calificacion_ia: AI Judge score (0-5)
    - calificacion_humana: Human score (0-5, if available)
    """
    petitions = await db.petitions.find({}, {"_id": 0}).to_list(100000)
    
    if not petitions:
        raise HTTPException(status_code=404, detail="No hay datos para exportar")
    
    # Build export data with original columns + 3 new columns
    export_data = []
    for p in petitions:
        row = {
            "pregunta": p.get("question", ""),
            "respuesta": p.get("response", ""),
            "calificacion_ia": p.get("ai_score", None),
            "calificacion_humana": p.get("human_score", None),
        }
        
        # Add any original metadata columns if they exist
        for key in ["categoria", "tema", "subtema", "fecha_radicacion", "radicado"]:
            if key in p:
                row[key] = p[key]
        
        export_data.append(row)
    
    # Create DataFrame with specific column order
    df = pd.DataFrame(export_data)
    
    # Reorder columns: original columns first, then the 3 new ones
    original_cols = [c for c in df.columns if c not in ["respuesta", "calificacion_ia", "calificacion_humana"]]
    ordered_cols = original_cols + ["respuesta", "calificacion_ia", "calificacion_humana"]
    df = df[ordered_cols]
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = DATA_OUTPUT_DIR / f"resultados_finales_{timestamp}.xlsx"
    
    # Create Excel with formatting
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Resultados')
        
        # Auto-adjust column widths
        worksheet = writer.sheets['Resultados']
        for idx, col in enumerate(df.columns):
            try:
                col_data_max = df[col].astype(str).map(len).max() if len(df) > 0 else 0
                # Handle NaN/None
                if pd.isna(col_data_max):
                    col_data_max = 0
                max_length = max(int(col_data_max), len(str(col)))
            except:
                max_length = len(str(col))
            
            # Limit max width and get column letter
            adjusted_width = min(max_length + 2, 80)
            col_letter = chr(65 + idx) if idx < 26 else chr(65 + idx // 26 - 1) + chr(65 + idx % 26)
            worksheet.column_dimensions[col_letter].width = adjusted_width
    
    return FileResponse(
        path=str(output_path),
        filename=f"resultados_finales_{timestamp}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ============== NO TRAINING DATA REPORT ==============

async def generate_no_data_report(iteration_number: int) -> Dict:
    """
    Generate report of unique questions that couldn't be answered due to lack of training data.
    Called automatically at the end of each iteration.
    """
    # Find all questions without training data for this iteration
    no_data_petitions = await db.petitions.find(
        {
            "iteration_generated": iteration_number,
            "$or": [
                {"no_training_data": True},
                {"response": "Sin Datos de entrenamiento"}
            ]
        },
        {"_id": 0, "id": 1, "question": 1, "question_hash": 1}
    ).to_list(10000)
    
    # Get unique questions (by hash to avoid duplicates)
    unique_questions = {}
    for p in no_data_petitions:
        q_hash = p.get('question_hash', hashlib.md5(p['question'].encode()).hexdigest())
        if q_hash not in unique_questions:
            unique_questions[q_hash] = {
                "question": p['question'],
                "hash": q_hash,
                "count": 1
            }
        else:
            unique_questions[q_hash]['count'] += 1
    
    unique_list = list(unique_questions.values())
    
    # Save report to database
    report_doc = {
        "id": str(uuid.uuid4()),
        "iteration_number": iteration_number,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_without_data": len(no_data_petitions),
        "unique_questions_count": len(unique_list),
        "questions": unique_list
    }
    
    await db.no_data_reports.insert_one(report_doc)
    
    # Generate Excel file
    if unique_list:
        df = pd.DataFrame([{
            "pregunta": q['question'],
            "frecuencia": q['count']
        } for q in unique_list])
        
        output_path = DATA_OUTPUT_DIR / f"preguntas_sin_datos_iter_{iteration_number}.xlsx"
        df.to_excel(output_path, index=False)
        
        logger.info(f"Generated no-data report for iteration {iteration_number}: {len(unique_list)} unique questions")
    
    return {
        "count": len(unique_list),
        "total": len(no_data_petitions),
        "report_id": report_doc['id']
    }

@api_router.get("/reports/no-data/{iteration_number}")
async def get_no_data_report(iteration_number: int):
    """Get the report of questions without training data for a specific iteration"""
    report = await db.no_data_reports.find_one(
        {"iteration_number": iteration_number},
        {"_id": 0}
    )
    
    if not report:
        # Generate it if not exists
        report_result = await generate_no_data_report(iteration_number)
        report = await db.no_data_reports.find_one(
            {"iteration_number": iteration_number},
            {"_id": 0}
        )
    
    if not report:
        raise HTTPException(status_code=404, detail="No hay reporte disponible para esta iteración")
    
    return report

@api_router.get("/reports/no-data/{iteration_number}/download")
async def download_no_data_report(iteration_number: int):
    """Download Excel report of questions without training data"""
    # Check if file exists
    output_path = DATA_OUTPUT_DIR / f"preguntas_sin_datos_iter_{iteration_number}.xlsx"
    
    if not output_path.exists():
        # Generate report first
        await generate_no_data_report(iteration_number)
    
    if not output_path.exists():
        # Still doesn't exist - no questions without data
        raise HTTPException(status_code=404, detail="No hay preguntas sin datos de entrenamiento en esta iteración")
    
    return FileResponse(
        path=str(output_path),
        filename=f"preguntas_sin_datos_iteracion_{iteration_number}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@api_router.get("/reports/no-data-summary")
async def get_all_no_data_summary():
    """Get summary of all questions without training data across all iterations"""
    # Get all unique questions that have no training data
    no_data_petitions = await db.petitions.find(
        {
            "$or": [
                {"no_training_data": True},
                {"response": "Sin Datos de entrenamiento"}
            ]
        },
        {"_id": 0, "question": 1, "question_hash": 1, "iteration_generated": 1}
    ).to_list(100000)
    
    # Aggregate unique questions
    unique_questions = {}
    for p in no_data_petitions:
        q_hash = p.get('question_hash', hashlib.md5(p['question'].encode()).hexdigest())
        if q_hash not in unique_questions:
            unique_questions[q_hash] = {
                "question": p['question'],
                "count": 1,
                "iterations": [p.get('iteration_generated', 0)]
            }
        else:
            unique_questions[q_hash]['count'] += 1
            if p.get('iteration_generated') not in unique_questions[q_hash]['iterations']:
                unique_questions[q_hash]['iterations'].append(p.get('iteration_generated', 0))
    
    # Sort by frequency
    sorted_questions = sorted(unique_questions.values(), key=lambda x: x['count'], reverse=True)
    
    return {
        "total_without_data": len(no_data_petitions),
        "unique_questions_count": len(sorted_questions),
        "top_questions": sorted_questions[:50],  # Top 50 most frequent
        "questions": sorted_questions
    }

@api_router.get("/reports/no-data-summary/download")
async def download_all_no_data_report():
    """Download Excel report of ALL unique questions without training data"""
    summary = await get_all_no_data_summary()
    
    if not summary['questions']:
        raise HTTPException(status_code=404, detail="No hay preguntas sin datos de entrenamiento")
    
    df = pd.DataFrame([{
        "pregunta": q['question'],
        "frecuencia": q['count'],
        "iteraciones": ", ".join(map(str, q['iterations']))
    } for q in summary['questions']])
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = DATA_OUTPUT_DIR / f"todas_preguntas_sin_datos_{timestamp}.xlsx"
    df.to_excel(output_path, index=False)
    
    return FileResponse(
        path=str(output_path),
        filename=f"preguntas_sin_datos_todas_{timestamp}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# --- Statistics ---
@api_router.get("/stats", response_model=StatsResponse)
async def get_statistics():
    state = await get_state()
    iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", 1).to_list(100)
    
    # Prepare iteration data for charts
    quality_data = []
    cost_data = []
    
    for it in iterations:
        for field in ['started_at', 'completed_at', 'created_at']:
            if isinstance(it.get(field), str):
                it[field] = datetime.fromisoformat(it[field])
        
        quality_data.append({
            "iteration": it['iteration_number'],
            "quality": it.get('avg_quality', 0)
        })
        cost_data.append({
            "iteration": it['iteration_number'],
            "estimated": round(state.total_cost_estimated / max(state.current_iteration, 1), 4),
            "real": it.get('total_cost', 0)
        })
    
    # Get approved count
    approved = await db.petitions.count_documents({"is_approved": True})
    cached = await db.petitions.count_documents({"is_cached": True})
    
    return StatsResponse(
        total_petitions=state.total_petitions,
        unique_petitions=state.unique_petitions,
        processed_petitions=state.processed_petitions,
        cached_responses=cached,
        current_iteration=state.current_iteration,
        avg_quality=quality_data[-1]['quality'] if quality_data else 0,
        total_cost_estimated=state.total_cost_estimated,
        total_cost_real=state.total_cost_real,
        status=state.status,
        iterations=[dict(it) for it in iterations],
        quality_by_iteration=quality_data,
        cost_by_iteration=cost_data
    )

@api_router.get("/petitions")
async def list_petitions(skip: int = 0, limit: int = 50, has_response: Optional[bool] = None):
    query = {}
    if has_response is True:
        query["response"] = {"$ne": None}
    elif has_response is False:
        query["response"] = None
    
    petitions = await db.petitions.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    total = await db.petitions.count_documents(query)
    
    for p in petitions:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    
    return {"petitions": petitions, "total": total}

@api_router.get("/metrics/quality")
async def get_quality_metrics():
    """Get detailed quality metrics for analysis"""
    # Score distribution
    score_ranges = [
        {"range": "Excelente (4.5-5.0)", "min": 4.5, "max": 5.0},
        {"range": "Muy Bueno (4.0-4.4)", "min": 4.0, "max": 4.4},
        {"range": "Aceptable (3.0-3.9)", "min": 3.0, "max": 3.9},
        {"range": "Deficiente (2.0-2.9)", "min": 2.0, "max": 2.9},
        {"range": "Inaceptable (0-1.9)", "min": 0, "max": 1.9},
    ]
    
    distribution = []
    for sr in score_ranges:
        count = await db.petitions.count_documents({
            "human_score": {"$gte": sr["min"], "$lte": sr["max"]}
        })
        distribution.append({"range": sr["range"], "count": count})
    
    # Approval rate by iteration
    iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", 1).to_list(100)
    approval_rates = []
    
    for it in iterations:
        total_in_iter = await db.petitions.count_documents({"iteration_generated": it["iteration_number"]})
        approved_in_iter = await db.petitions.count_documents({
            "iteration_generated": it["iteration_number"],
            "is_approved": True
        })
        rate = (approved_in_iter / total_in_iter * 100) if total_in_iter > 0 else 0
        approval_rates.append({
            "iteration": it["iteration_number"],
            "total": total_in_iter,
            "approved": approved_in_iter,
            "rate": round(rate, 1)
        })
    
    # Cost efficiency
    total_cost = await db.petitions.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$cost"}}}
    ]).to_list(1)
    total_approved = await db.petitions.count_documents({"is_approved": True})
    cost_per_approved = (total_cost[0]["total"] / total_approved) if total_approved > 0 and total_cost else 0
    
    # Cache efficiency
    total_processed = await db.petitions.count_documents({"response": {"$ne": None}})
    cached_count = await db.petitions.count_documents({"is_cached": True})
    cache_rate = (cached_count / total_processed * 100) if total_processed > 0 else 0
    
    return {
        "score_distribution": distribution,
        "approval_rates_by_iteration": approval_rates,
        "cost_efficiency": {
            "total_cost": round(total_cost[0]["total"], 4) if total_cost else 0,
            "total_approved": total_approved,
            "cost_per_approved_response": round(cost_per_approved, 6)
        },
        "cache_efficiency": {
            "total_processed": total_processed,
            "cached_responses": cached_count,
            "cache_hit_rate": round(cache_rate, 1)
        }
    }

class TestRAGRequest(BaseModel):
    question: str

@api_router.post("/test-rag")
async def test_rag_query(request: TestRAGRequest):
    """
    Test endpoint to verify RAG retrieval and response generation.
    For debugging purposes - verifies that documents are being retrieved correctly.
    """
    question = request.question
    
    # Get context from ChromaDB
    context, has_relevant_data, relevance_score = get_relevant_context(question, n_results=5)
    
    # Get approved examples
    examples = await get_approved_examples()
    
    # Generate response
    result = await generate_response_with_gemini(
        question=question,
        context=context,
        examples=examples,
        has_relevant_data=has_relevant_data
    )
    
    return {
        "question": question,
        "has_relevant_data": has_relevant_data,
        "relevance_score": round(relevance_score, 3),
        "context_length": len(context),
        "context_preview": context[:1000] + "..." if len(context) > 1000 else context,
        "response": result.get("response"),
        "model_used": result.get("model_used"),
        "no_training_data": result.get("no_training_data", False),
        "knowledge_base_count": knowledge_collection.count()
    }

@api_router.post("/evaluate-response")
async def evaluate_response_with_ai(petition_id: str):
    """Evaluate a response using AI Judge model (ai_score)"""
    petition = await db.petitions.find_one({"id": petition_id}, {"_id": 0})
    if not petition:
        raise HTTPException(status_code=404, detail="Petición no encontrada")
    
    if not petition.get("response"):
        raise HTTPException(status_code=400, detail="La petición no tiene respuesta generada")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        judge_prompt = """Eres un evaluador experto de respuestas a peticiones ciudadanas sobre servicios de aseo.
Evalúa la siguiente respuesta según estos criterios:

1. PRECISIÓN (0-5): ¿La información es correcta y relevante?
2. COMPLETITUD (0-5): ¿Responde todos los aspectos de la pregunta?
3. CLARIDAD (0-5): ¿Es comprensible para un ciudadano promedio?
4. TONO JURÍDICO (0-5): ¿Cumple formalidad del derecho de petición?
5. CITACIÓN (0-5): ¿Referencia normas cuando corresponde?

Responde SOLO con un JSON en este formato exacto:
{"precision": X, "completitud": X, "claridad": X, "tono": X, "citacion": X, "score_final": X.X, "observaciones": "..."}
"""
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"judge-{uuid.uuid4()}",
            system_message=judge_prompt
        ).with_model("gemini", "gemini-2.5-flash")
        
        eval_request = f"""PREGUNTA DEL CIUDADANO:
{petition['question']}

RESPUESTA A EVALUAR:
{petition['response']}

Evalúa la respuesta:"""
        
        user_message = UserMessage(text=eval_request)
        response = await chat.send_message(user_message)
        
        # Parse JSON response
        import re
        json_match = re.search(r'\{[^}]+\}', response)
        if json_match:
            eval_result = json.loads(json_match.group())
            ai_score = eval_result.get("score_final", 3.0)
            
            # Update petition with ai_score
            await db.petitions.update_one(
                {"id": petition_id},
                {"$set": {"ai_score": ai_score, "ai_evaluation": eval_result}}
            )
            
            return {
                "petition_id": petition_id,
                "ai_score": ai_score,
                "evaluation": eval_result
            }
        else:
            return {"error": "No se pudo parsear la evaluación", "raw": response}
            
    except Exception as e:
        logger.error(f"Error evaluating response: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/evaluate-batch")
async def evaluate_batch_with_ai(iteration_id: str):
    """Evaluate all responses in an iteration using AI Judge"""
    iteration = await db.iterations.find_one({"id": iteration_id}, {"_id": 0})
    if not iteration:
        raise HTTPException(status_code=404, detail="Iteración no encontrada")
    
    petitions = await db.petitions.find(
        {"iteration_generated": iteration["iteration_number"], "response": {"$ne": None}},
        {"_id": 0}
    ).to_list(1000)
    
    evaluated = 0
    total_ai_score = 0
    
    for petition in petitions:
        try:
            result = await evaluate_response_with_ai(petition["id"])
            if "ai_score" in result:
                evaluated += 1
                total_ai_score += result["ai_score"]
        except:
            continue
    
    avg_ai_score = total_ai_score / evaluated if evaluated > 0 else 0
    
    return {
        "iteration_id": iteration_id,
        "evaluated_count": evaluated,
        "avg_ai_score": round(avg_ai_score, 2)
    }

@api_router.get("/generate-failure-report")
async def generate_failure_report():
    """Generate a failure report when training doesn't reach quality threshold"""
    state = await get_state()
    config = await get_config()
    iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", -1).to_list(10)
    
    # Analyze quality trends
    quality_scores = [it.get("avg_quality", 0) for it in iterations]
    avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
    
    # Get low-scoring petitions
    low_score_petitions = await db.petitions.find(
        {"human_score": {"$lt": 3}, "human_score": {"$ne": None}},
        {"_id": 0, "question": 1, "human_score": 1, "response": 1}
    ).limit(10).to_list(10)
    
    # Generate report content
    report_lines = [
        "=" * 60,
        "REPORTE DE ANÁLISIS DE FALLAS - SIRP-Aseo",
        "=" * 60,
        f"Fecha: {datetime.now(timezone.utc).isoformat()}",
        f"Iteraciones completadas: {state.current_iteration}",
        f"Calidad promedio alcanzada: {avg_quality:.2f}/5.0",
        f"Umbral requerido: {config.quality_threshold}/5.0",
        "",
        "-" * 60,
        "DIAGNÓSTICO:",
        "-" * 60,
    ]
    
    # Diagnose issues
    if avg_quality < 2.0:
        report_lines.append("⚠️ CRÍTICO: Calidad muy baja detectada")
        report_lines.append("   Causa probable: Base de conocimiento insuficiente o inadecuada")
        report_lines.append("   Recomendación: Revisar y ampliar documentos en la base de conocimiento")
    elif avg_quality < 3.0:
        report_lines.append("⚠️ ALERTA: Calidad por debajo del umbral aceptable")
        report_lines.append("   Causa probable: Preguntas fuera del alcance de la documentación")
        report_lines.append("   Recomendación: Identificar preguntas problemáticas y agregar documentación")
    elif avg_quality < config.quality_threshold:
        report_lines.append("ℹ️ INFO: Calidad cercana al umbral pero insuficiente")
        report_lines.append("   Causa probable: Necesita más iteraciones de afinamiento")
        report_lines.append("   Recomendación: Continuar con ciclos adicionales de validación")
    
    report_lines.extend([
        "",
        "-" * 60,
        "PREGUNTAS CON MENOR CALIFICACIÓN:",
        "-" * 60,
    ])
    
    for i, pet in enumerate(low_score_petitions, 1):
        report_lines.append(f"{i}. Score: {pet.get('human_score', 'N/A')}")
        report_lines.append(f"   Pregunta: {pet['question'][:100]}...")
        report_lines.append("")
    
    report_lines.extend([
        "-" * 60,
        "RECOMENDACIONES PARA NUEVO CICLO:",
        "-" * 60,
        "1. Revisar los documentos de la base de conocimiento",
        "2. Agregar documentación para preguntas no cubiertas",
        "3. Ajustar el umbral de similitud para caché",
        "4. Considerar aumentar el tamaño de muestra por iteración",
        "5. Revisar y corregir ejemplos de entrenamiento aprobados",
        "",
        "=" * 60,
        "FIN DEL REPORTE",
        "=" * 60,
    ])
    
    report_content = "\n".join(report_lines)
    
    # Save to file
    report_filename = f"reporte_fallas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    report_path = DATA_OUTPUT_DIR / report_filename
    
    async with aiofiles.open(report_path, 'w', encoding='utf-8') as f:
        await f.write(report_content)
    
    return {
        "message": "Reporte generado exitosamente",
        "filename": report_filename,
        "path": str(report_path),
        "summary": {
            "iterations_completed": state.current_iteration,
            "avg_quality": round(avg_quality, 2),
            "threshold": config.quality_threshold,
            "status": "below_threshold" if avg_quality < config.quality_threshold else "acceptable"
        }
    }

@api_router.get("/generate-technical-log")
async def generate_technical_log():
    """Generate a technical execution log file"""
    state = await get_state()
    config = await get_config()
    iterations = await db.iterations.find({}, {"_id": 0}).to_list(100)
    metrics = await get_quality_metrics()
    
    # Calculate totals
    total_tokens_in = sum(it.get("total_tokens_input", 0) for it in iterations)
    total_tokens_out = sum(it.get("total_tokens_output", 0) for it in iterations)
    total_cost = sum(it.get("total_cost", 0) for it in iterations)
    
    log_lines = [
        "=" * 70,
        "LOG TÉCNICO DE EJECUCIÓN - SIRP-Aseo",
        "=" * 70,
        f"Generado: {datetime.now(timezone.utc).isoformat()}",
        "",
        "-" * 70,
        "CONFIGURACIÓN DEL SISTEMA",
        "-" * 70,
        f"Modelo IA: Gemini 2.5 Flash",
        f"Costo por 1M tokens (input): ${config.cost_per_million_input}",
        f"Costo por 1M tokens (output): ${config.cost_per_million_output}",
        f"Umbral de similitud caché: {config.similarity_threshold}",
        f"Umbral de calidad: {config.quality_threshold}",
        f"Máximo iteraciones: {config.max_iterations}",
        f"Tamaño muestra por iteración: {config.sample_size_per_iteration}",
        "",
        "-" * 70,
        "ESTADO DEL PROCESO",
        "-" * 70,
        f"Estado actual: {state.status}",
        f"Iteración actual: {state.current_iteration}",
        f"Total peticiones cargadas: {state.total_petitions}",
        f"Peticiones únicas: {state.unique_petitions}",
        f"Peticiones procesadas: {state.processed_petitions}",
        f"Respuestas en caché: {state.cached_responses}",
        "",
        "-" * 70,
        "MÉTRICAS DE CONSUMO",
        "-" * 70,
        f"Costo estimado inicial: ${state.total_cost_estimated:.4f} USD",
        f"Costo real acumulado: ${state.total_cost_real:.4f} USD",
        f"Diferencia: ${(state.total_cost_estimated - state.total_cost_real):.4f} USD",
        f"Total tokens input: {total_tokens_in:,}",
        f"Total tokens output: {total_tokens_out:,}",
        f"Eficiencia caché: {metrics['cache_efficiency']['cache_hit_rate']}%",
        "",
        "-" * 70,
        "DETALLE POR ITERACIÓN",
        "-" * 70,
    ]
    
    for it in iterations:
        log_lines.extend([
            f"Iteración #{it['iteration_number']}:",
            f"  - Estado: {it['status']}",
            f"  - Preguntas procesadas: {it['processed_questions']}",
            f"  - Calidad promedio: {it['avg_quality']:.2f}",
            f"  - Costo: ${it['total_cost']:.4f}",
            f"  - Tokens in/out: {it['total_tokens_input']:,} / {it['total_tokens_output']:,}",
            ""
        ])
    
    log_lines.extend([
        "-" * 70,
        "DISTRIBUCIÓN DE CALIDAD",
        "-" * 70,
    ])
    
    for dist in metrics['score_distribution']:
        log_lines.append(f"  {dist['range']}: {dist['count']} respuestas")
    
    log_lines.extend([
        "",
        "=" * 70,
        "FIN DEL LOG TÉCNICO",
        "=" * 70,
    ])
    
    log_content = "\n".join(log_lines)
    
    # Save to file
    log_filename = f"log_tecnico_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_path = DATA_OUTPUT_DIR / log_filename
    
    async with aiofiles.open(log_path, 'w', encoding='utf-8') as f:
        await f.write(log_content)
    
    return FileResponse(
        path=str(log_path),
        filename=log_filename,
        media_type="text/plain"
    )

# ============== VALIDATOR METRICS ENDPOINTS ==============

class ValidatorMetricsResponse(BaseModel):
    validator_id: str
    validator_name: str
    total_validated: int
    validated_by_iteration: Dict[int, int]
    avg_score_given: float
    score_distribution: Dict[str, int]
    avg_validation_time_minutes: Optional[float]
    quality_trend: List[Dict[str, Any]]
    productivity_score: float

@api_router.get("/metrics/validators")
async def get_all_validators_metrics(current_admin: Dict = Depends(get_current_admin)):
    """Get performance metrics for all validators (admin only)"""
    validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0}).to_list(100)
    
    metrics = []
    for validator in validators:
        validator_metrics = await calculate_validator_metrics(validator['id'])
        validator_metrics['validator_name'] = validator['name']
        validator_metrics['validator_email'] = validator['email']
        validator_metrics['is_active'] = validator.get('is_active', True)
        metrics.append(validator_metrics)
    
    # Sort by productivity score
    metrics.sort(key=lambda x: x.get('productivity_score', 0), reverse=True)
    
    return {
        "validators": metrics,
        "total_validators": len(validators),
        "summary": {
            "total_validations": sum(m['total_validated'] for m in metrics),
            "avg_quality": round(sum(m['avg_score_given'] for m in metrics if m['total_validated'] > 0) / max(len([m for m in metrics if m['total_validated'] > 0]), 1), 2)
        }
    }

@api_router.get("/metrics/my-performance")
async def get_my_performance_metrics(current_user: Dict = Depends(get_current_user)):
    """Get performance metrics for the current validator"""
    metrics = await calculate_validator_metrics(current_user['id'])
    metrics['validator_name'] = current_user['name']
    
    # Get comparison with average (anonymized)
    all_validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0, "id": 1}).to_list(100)
    all_metrics = []
    for v in all_validators:
        vm = await calculate_validator_metrics(v['id'])
        if vm['total_validated'] > 0:
            all_metrics.append(vm)
    
    if all_metrics:
        avg_validated = sum(m['total_validated'] for m in all_metrics) / len(all_metrics)
        avg_score = sum(m['avg_score_given'] for m in all_metrics) / len(all_metrics)
        avg_productivity = sum(m['productivity_score'] for m in all_metrics) / len(all_metrics)
        
        metrics['comparison'] = {
            "your_validated": metrics['total_validated'],
            "avg_validated": round(avg_validated, 1),
            "your_avg_score": metrics['avg_score_given'],
            "team_avg_score": round(avg_score, 2),
            "your_productivity": metrics['productivity_score'],
            "team_avg_productivity": round(avg_productivity, 1),
            "percentile": calculate_percentile(metrics['productivity_score'], [m['productivity_score'] for m in all_metrics])
        }
    
    return metrics

async def calculate_validator_metrics(validator_id: str) -> Dict:
    """Calculate detailed metrics for a specific validator"""
    # Get all petitions validated by this user
    validated_petitions = await db.petitions.find(
        {"validated_by": validator_id, "human_score": {"$ne": None}},
        {"_id": 0}
    ).to_list(10000)
    
    total_validated = len(validated_petitions)
    
    if total_validated == 0:
        return {
            "validator_id": validator_id,
            "total_validated": 0,
            "validated_by_iteration": {},
            "avg_score_given": 0.0,
            "score_distribution": {"1-2": 0, "2-3": 0, "3-4": 0, "4-5": 0},
            "avg_validation_time_minutes": None,
            "quality_trend": [],
            "productivity_score": 0.0
        }
    
    # Count by iteration
    validated_by_iteration = {}
    for p in validated_petitions:
        iter_num = p.get('iteration_generated', 0)
        validated_by_iteration[iter_num] = validated_by_iteration.get(iter_num, 0) + 1
    
    # Calculate average score given
    scores = [p['human_score'] for p in validated_petitions if p.get('human_score') is not None]
    avg_score = sum(scores) / len(scores) if scores else 0.0
    
    # Score distribution
    score_dist = {"1-2": 0, "2-3": 0, "3-4": 0, "4-5": 0}
    for score in scores:
        if score < 2:
            score_dist["1-2"] += 1
        elif score < 3:
            score_dist["2-3"] += 1
        elif score < 4:
            score_dist["3-4"] += 1
        else:
            score_dist["4-5"] += 1
    
    # Quality trend (average score by iteration)
    quality_trend = []
    for iter_num in sorted(validated_by_iteration.keys()):
        iter_scores = [p['human_score'] for p in validated_petitions 
                       if p.get('iteration_generated') == iter_num and p.get('human_score') is not None]
        if iter_scores:
            quality_trend.append({
                "iteration": iter_num,
                "avg_score": round(sum(iter_scores) / len(iter_scores), 2),
                "count": len(iter_scores)
            })
    
    # Productivity score (normalized 0-100)
    # Based on: validations count, consistency (low variance in scores), approval rate
    approval_rate = sum(1 for s in scores if s >= 4) / len(scores) if scores else 0
    score_variance = np.var(scores) if len(scores) > 1 else 0
    consistency_factor = max(0, 1 - (score_variance / 5))  # Lower variance = higher consistency
    
    productivity_score = (
        min(total_validated / 50, 1) * 40 +  # Up to 40 points for volume (50 validations = max)
        approval_rate * 30 +  # Up to 30 points for approval rate
        consistency_factor * 30  # Up to 30 points for consistency
    )
    
    return {
        "validator_id": validator_id,
        "total_validated": total_validated,
        "validated_by_iteration": validated_by_iteration,
        "avg_score_given": round(avg_score, 2),
        "score_distribution": score_dist,
        "avg_validation_time_minutes": None,  # Would require timestamp tracking
        "quality_trend": quality_trend,
        "productivity_score": round(productivity_score, 1),
        "approval_rate": round(approval_rate * 100, 1)
    }

def calculate_percentile(value: float, all_values: List[float]) -> int:
    """Calculate percentile ranking"""
    if not all_values:
        return 50
    sorted_values = sorted(all_values)
    count_below = sum(1 for v in sorted_values if v < value)
    return int((count_below / len(sorted_values)) * 100)

# ============== HUMAN VS AI COMPARISON ==============

@api_router.get("/comparison/human-vs-ai")
async def get_human_vs_ai_comparison(current_user: Dict = Depends(get_current_user)):
    """Get comparison data between human and AI scores for scatter plot"""
    # Get petitions with both human and AI scores
    petitions = await db.petitions.find(
        {"human_score": {"$ne": None}, "ai_score": {"$ne": None}},
        {"_id": 0, "id": 1, "question": 1, "human_score": 1, "ai_score": 1, 
         "iteration_generated": 1, "ai_evaluation": 1}
    ).to_list(10000)
    
    if not petitions:
        return {
            "scatter_data": [],
            "statistics": {
                "total_compared": 0,
                "correlation": 0,
                "avg_discrepancy": 0,
                "agreement_rate": 0
            },
            "outliers": [],
            "by_iteration": []
        }
    
    # Prepare scatter data
    scatter_data = []
    discrepancies = []
    agreements = 0
    
    for p in petitions:
        human = p['human_score']
        ai = p['ai_score']
        discrepancy = abs(human - ai)
        discrepancies.append(discrepancy)
        
        # Agreement if within 1 point
        if discrepancy <= 1:
            agreements += 1
        
        scatter_data.append({
            "id": p['id'],
            "human_score": human,
            "ai_score": ai,
            "discrepancy": round(discrepancy, 2),
            "iteration": p.get('iteration_generated', 0),
            "question_preview": p['question'][:100] + "..." if len(p['question']) > 100 else p['question']
        })
    
    # Calculate correlation (Pearson)
    human_scores = [p['human_score'] for p in petitions]
    ai_scores = [p['ai_score'] for p in petitions]
    
    n = len(human_scores)
    if n > 1:
        mean_h = sum(human_scores) / n
        mean_a = sum(ai_scores) / n
        
        numerator = sum((h - mean_h) * (a - mean_a) for h, a in zip(human_scores, ai_scores))
        denom_h = sum((h - mean_h) ** 2 for h in human_scores) ** 0.5
        denom_a = sum((a - mean_a) ** 2 for a in ai_scores) ** 0.5
        
        correlation = numerator / (denom_h * denom_a) if denom_h * denom_a != 0 else 0
    else:
        correlation = 0
    
    # Get outliers (discrepancy > 2)
    outliers = sorted(
        [p for p in scatter_data if p['discrepancy'] > 2],
        key=lambda x: x['discrepancy'],
        reverse=True
    )[:10]
    
    # Stats by iteration
    iterations = {}
    for p in scatter_data:
        iter_num = p['iteration']
        if iter_num not in iterations:
            iterations[iter_num] = {'human': [], 'ai': [], 'discrepancies': []}
        iterations[iter_num]['human'].append(p['human_score'])
        iterations[iter_num]['ai'].append(p['ai_score'])
        iterations[iter_num]['discrepancies'].append(p['discrepancy'])
    
    by_iteration = []
    for iter_num, data in sorted(iterations.items()):
        by_iteration.append({
            "iteration": iter_num,
            "count": len(data['human']),
            "avg_human": round(sum(data['human']) / len(data['human']), 2),
            "avg_ai": round(sum(data['ai']) / len(data['ai']), 2),
            "avg_discrepancy": round(sum(data['discrepancies']) / len(data['discrepancies']), 2)
        })
    
    return {
        "scatter_data": scatter_data,
        "statistics": {
            "total_compared": len(petitions),
            "correlation": round(correlation, 3),
            "avg_discrepancy": round(sum(discrepancies) / len(discrepancies), 2),
            "agreement_rate": round((agreements / len(petitions)) * 100, 1),
            "avg_human_score": round(sum(human_scores) / n, 2),
            "avg_ai_score": round(sum(ai_scores) / n, 2)
        },
        "outliers": outliers,
        "by_iteration": by_iteration
    }

# ============== NOTIFICATIONS ==============

class NotificationModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str  # "assignment", "system", "feedback"
    title: str
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Optional[Dict] = None

@api_router.get("/notifications")
async def get_notifications(current_user: Dict = Depends(get_current_user)):
    """Get notifications for current user"""
    notifications = await db.notifications.find(
        {"user_id": current_user['id']},
        {"_id": 0}
    ).sort("created_at", -1).limit(50).to_list(50)
    
    unread_count = await db.notifications.count_documents(
        {"user_id": current_user['id'], "read": False}
    )
    
    return {
        "notifications": notifications,
        "unread_count": unread_count
    }

@api_router.put("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: Dict = Depends(get_current_user)):
    """Mark a notification as read"""
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": current_user['id']},
        {"$set": {"read": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    
    return {"message": "Notificación marcada como leída"}

@api_router.put("/notifications/read-all")
async def mark_all_notifications_read(current_user: Dict = Depends(get_current_user)):
    """Mark all notifications as read"""
    result = await db.notifications.update_many(
        {"user_id": current_user['id'], "read": False},
        {"$set": {"read": True}}
    )
    
    return {"message": f"{result.modified_count} notificaciones marcadas como leídas"}

async def create_notification(user_id: str, type: str, title: str, message: str, data: Dict = None):
    """Helper to create a notification"""
    notification = NotificationModel(
        user_id=user_id,
        type=type,
        title=title,
        message=message,
        data=data
    )
    
    notif_dict = notification.model_dump()
    notif_dict['created_at'] = notif_dict['created_at'].isoformat()
    await db.notifications.insert_one(notif_dict)
    
    return notification

async def send_email_notification(email: str, subject: str, body: str):
    """Send email notification (placeholder - integrate with email service)"""
    # TODO: Integrate with email service (SendGrid, etc.)
    logger.info(f"Email notification to {email}: {subject}")
    # For now, just log the email
    pass

# ============== EXPORT METRICS ==============

@api_router.get("/export/metrics/excel")
async def export_metrics_excel(current_user: Dict = Depends(get_current_admin)):
    """Export metrics data to Excel file"""
    import xlsxwriter
    from io import BytesIO
    
    # Get all data
    validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0}).to_list(100)
    iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", -1).to_list(100)
    
    # Create Excel file in memory
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    
    # Formats
    header_format = workbook.add_format({'bold': True, 'bg_color': '#4472C4', 'font_color': 'white'})
    number_format = workbook.add_format({'num_format': '0.00'})
    
    # Sheet 1: Validators Metrics
    ws_validators = workbook.add_worksheet('Validadores')
    headers = ['Nombre', 'Email', 'Validaciones', 'Calif. Promedio', 'Tasa Aprobación', 'Productividad']
    for col, header in enumerate(headers):
        ws_validators.write(0, col, header, header_format)
    
    row = 1
    for v in validators:
        metrics = await calculate_validator_metrics(v['id'])
        ws_validators.write(row, 0, v['name'])
        ws_validators.write(row, 1, v['email'])
        ws_validators.write(row, 2, metrics['total_validated'])
        ws_validators.write(row, 3, metrics['avg_score_given'], number_format)
        ws_validators.write(row, 4, metrics.get('approval_rate', 0), number_format)
        ws_validators.write(row, 5, metrics['productivity_score'], number_format)
        row += 1
    
    ws_validators.set_column('A:A', 25)
    ws_validators.set_column('B:B', 30)
    
    # Sheet 2: Iterations
    ws_iterations = workbook.add_worksheet('Iteraciones')
    headers = ['Iteración', 'Estado', 'Peticiones', 'Calidad Promedio', 'Costo Total']
    for col, header in enumerate(headers):
        ws_iterations.write(0, col, header, header_format)
    
    row = 1
    for it in iterations:
        ws_iterations.write(row, 0, it.get('iteration_number', 0))
        ws_iterations.write(row, 1, it.get('status', ''))
        ws_iterations.write(row, 2, it.get('total_petitions', 0))
        ws_iterations.write(row, 3, it.get('avg_quality', 0), number_format)
        ws_iterations.write(row, 4, it.get('total_cost', 0), number_format)
        row += 1
    
    # Sheet 3: Human vs AI Comparison
    ws_comparison = workbook.add_worksheet('Comparación H vs IA')
    
    petitions = await db.petitions.find(
        {"human_score": {"$ne": None}, "ai_score": {"$ne": None}},
        {"_id": 0, "id": 1, "question": 1, "human_score": 1, "ai_score": 1, "iteration_generated": 1}
    ).to_list(1000)
    
    headers = ['ID', 'Pregunta', 'Score Humano', 'Score IA', 'Discrepancia', 'Iteración']
    for col, header in enumerate(headers):
        ws_comparison.write(0, col, header, header_format)
    
    row = 1
    for p in petitions:
        discrepancy = abs(p['human_score'] - p['ai_score'])
        ws_comparison.write(row, 0, p['id'][:8])
        ws_comparison.write(row, 1, p['question'][:100])
        ws_comparison.write(row, 2, p['human_score'], number_format)
        ws_comparison.write(row, 3, p['ai_score'], number_format)
        ws_comparison.write(row, 4, discrepancy, number_format)
        ws_comparison.write(row, 5, p.get('iteration_generated', 0))
        row += 1
    
    ws_comparison.set_column('B:B', 50)
    
    workbook.close()
    output.seek(0)
    
    # Save to temp file and return
    filename = f"metricas_sabia_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = f"/tmp/{filename}"
    
    with open(filepath, 'wb') as f:
        f.write(output.getvalue())
    
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# Update auto-assign to send notifications
@api_router.post("/users/auto-assign-iteration/{iteration_number}")
async def auto_assign_iteration_petitions(
    iteration_number: int, 
    current_admin: Dict = Depends(get_current_admin)
):
    """Auto-assign petitions from an iteration to active validators with notifications"""
    # Get active validators
    validators = await db.users.find(
        {"role": UserRole.VALIDATOR, "is_active": True},
        {"_id": 0}
    ).to_list(100)
    
    if not validators:
        raise HTTPException(status_code=400, detail="No hay validadores activos")
    
    # Get unassigned petitions from iteration
    petitions = await db.petitions.find(
        {"iteration_generated": iteration_number, "assigned_to": None, "response": {"$ne": None}},
        {"_id": 0, "id": 1}
    ).to_list(10000)
    
    if not petitions:
        raise HTTPException(status_code=400, detail="No hay peticiones sin asignar en esta iteración")
    
    # Distribute petitions equitably
    assignments = {v['id']: [] for v in validators}
    validator_ids = list(assignments.keys())
    
    for i, petition in enumerate(petitions):
        validator_id = validator_ids[i % len(validator_ids)]
        assignments[validator_id].append(petition['id'])
    
    # Update petitions and send notifications
    total_assigned = 0
    for validator_id, petition_ids in assignments.items():
        if petition_ids:
            await db.petitions.update_many(
                {"id": {"$in": petition_ids}},
                {"$set": {"assigned_to": validator_id}}
            )
            total_assigned += len(petition_ids)
            
            # Get validator info for notification
            validator = next((v for v in validators if v['id'] == validator_id), None)
            if validator:
                # Create in-app notification
                await create_notification(
                    user_id=validator_id,
                    type="assignment",
                    title="Nuevas peticiones asignadas",
                    message=f"Se te han asignado {len(petition_ids)} peticiones de la iteración {iteration_number} para validar.",
                    data={"iteration": iteration_number, "count": len(petition_ids)}
                )
                
                # Send email notification
                await send_email_notification(
                    email=validator['email'],
                    subject=f"SABIA: {len(petition_ids)} nuevas peticiones asignadas",
                    body=f"""Hola {validator['name']},

Se te han asignado {len(petition_ids)} peticiones de la iteración {iteration_number} para validar.

Por favor ingresa al sistema para revisar y calificar las respuestas.

Saludos,
Sistema SABIA"""
                )
    
    return {
        "message": f"{total_assigned} peticiones asignadas a {len(validators)} validadores",
        "assignments": {v['name']: len(assignments[v['id']]) for v in validators}
    }


@api_router.post("/admin/reprocess-documents")
async def reprocess_documents_with_extraction(current_admin: Dict = Depends(get_current_admin)):
    """
    Re-process all documents in MongoDB to extract text from PDFs.
    This is necessary when documents were stored with raw binary content.
    """
    global knowledge_base_loaded
    
    try:
        documents = await db.documents.find({}, {"_id": 0}).to_list(1000)
        
        if not documents:
            return {"message": "No documents to reprocess", "processed": 0}
        
        # Clear ChromaDB collection
        try:
            chroma_client.delete_collection("knowledge_base")
        except:
            pass
        
        global knowledge_collection
        knowledge_collection = chroma_client.create_collection(
            name="knowledge_base",
            metadata={"description": "Base de conocimiento para SABIA"}
        )
        
        total_chunks_created = 0
        processed_docs = []
        errors = []
        
        for doc in documents:
            try:
                doc_id = doc.get('id', str(uuid.uuid4()))
                content = doc.get('content', '')
                filename = doc.get('name', 'unknown')
                doc_type = doc.get('doc_type', 'unknown')
                
                # Check if content is raw PDF
                if content.startswith('%PDF') or content.startswith('PK'):
                    # Try to extract text using PyMuPDF
                    try:
                        content_bytes = content.encode('latin-1', errors='ignore')
                        extracted_text = extract_text_from_pdf(content_bytes)
                        
                        if extracted_text and len(extracted_text.strip()) > 100:
                            content = extracted_text
                            logger.info(f"Extracted {len(content)} chars from PDF: {filename}")
                        else:
                            logger.warning(f"Failed to extract meaningful text from: {filename}")
                            errors.append({"filename": filename, "error": "No text extracted from PDF"})
                            continue
                    except Exception as extract_err:
                        logger.error(f"Error extracting text from {filename}: {extract_err}")
                        errors.append({"filename": filename, "error": str(extract_err)})
                        continue
                
                if not content or len(content.strip()) < 50:
                    errors.append({"filename": filename, "error": "No valid content"})
                    continue
                
                # Create chunks
                chunk_size = 1500
                overlap = 200
                paragraphs = content.split('\n\n')
                chunks = []
                current_chunk = ""
                
                for para in paragraphs:
                    if len(current_chunk) + len(para) < chunk_size:
                        current_chunk += para + "\n\n"
                    else:
                        if len(current_chunk.strip()) > 50:
                            chunks.append(current_chunk.strip())
                        current_chunk = para + "\n\n"
                
                if len(current_chunk.strip()) > 50:
                    chunks.append(current_chunk.strip())
                
                if not chunks:
                    for i in range(0, len(content), chunk_size - overlap):
                        chunk = content[i:i + chunk_size]
                        if len(chunk.strip()) > 50:
                            chunks.append(chunk)
                
                if chunks:
                    # Add to ChromaDB
                    ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
                    metadatas = [{"doc_id": doc_id, "doc_type": doc_type, "chunk_index": i, "filename": filename} for i in range(len(chunks))]
                    
                    batch_size = 500
                    for batch_start in range(0, len(chunks), batch_size):
                        batch_end = min(batch_start + batch_size, len(chunks))
                        knowledge_collection.add(
                            documents=chunks[batch_start:batch_end],
                            ids=ids[batch_start:batch_end],
                            metadatas=metadatas[batch_start:batch_end]
                        )
                    
                    total_chunks_created += len(chunks)
                    processed_docs.append({
                        "filename": filename,
                        "chunks_created": len(chunks),
                        "content_length": len(content)
                    })
                    
                    # Update MongoDB with extracted text
                    await db.documents.update_one(
                        {"id": doc_id},
                        {"$set": {"content": content[:10000], "chunks_count": len(chunks), "reprocessed": True}}
                    )
                    
            except Exception as doc_err:
                logger.error(f"Error processing {doc.get('name', 'unknown')}: {doc_err}")
                errors.append({"filename": doc.get('name', 'unknown'), "error": str(doc_err)})
        
        knowledge_base_loaded = True
        
        return {
            "message": f"Reprocessed {len(processed_docs)} documents, created {total_chunks_created} chunks",
            "processed_documents": processed_docs,
            "errors": errors,
            "total_chunks": knowledge_collection.count()
        }
        
    except Exception as e:
        logger.error(f"Error reprocessing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

async def reload_knowledge_base_from_mongodb():
    """
    Reload all document chunks from MongoDB into ChromaDB.
    This is necessary because ChromaDB runs in-memory and loses data on restart.
    Uses the 'chunks' collection for direct reload.
    """
    global knowledge_base_loaded
    
    try:
        # Check if collection already has data
        current_count = knowledge_collection.count()
        if current_count > 0:
            logger.info(f"Knowledge base already has {current_count} chunks, skipping reload")
            knowledge_base_loaded = True
            return current_count
        
        # First try to load from the chunks collection (new format)
        chunks_count = await db.chunks.count_documents({})
        
        if chunks_count > 0:
            # Load from chunks collection
            logger.info(f"Loading {chunks_count} chunks from MongoDB chunks collection...")
            
            batch_size = 500
            skip = 0
            total_loaded = 0
            
            while True:
                chunks = await db.chunks.find({}, {"_id": 0}).skip(skip).limit(batch_size).to_list(batch_size)
                
                if not chunks:
                    break
                
                ids = [c['id'] for c in chunks]
                documents = [c['content'] for c in chunks]
                metadatas = [{"doc_id": c['doc_id'], "doc_type": c.get('doc_type', 'unknown'), "chunk_index": c.get('chunk_index', 0), "filename": c.get('filename', 'unknown')} for c in chunks]
                
                knowledge_collection.add(
                    documents=documents,
                    ids=ids,
                    metadatas=metadatas
                )
                
                total_loaded += len(chunks)
                skip += batch_size
                logger.info(f"Loaded {total_loaded}/{chunks_count} chunks...")
            
            knowledge_base_loaded = True
            logger.info(f"Knowledge base reload complete: {total_loaded} chunks from chunks collection")
            return total_loaded
        
        # Fallback: try to load from documents collection (legacy format)
        documents = await db.documents.find({}, {"_id": 0}).to_list(1000)
        
        if not documents:
            logger.warning("No documents found in MongoDB to reload")
            knowledge_base_loaded = True
            return 0
        
        total_chunks_loaded = 0
        chunk_size = 1500
        overlap = 200
        overlap = 200
        
        for doc in documents:
            try:
                doc_id = doc.get('id', str(uuid.uuid4()))
                content = doc.get('content', '')
                doc_type = doc.get('doc_type', 'unknown')
                filename = doc.get('name', 'unknown')
                
                if not content or len(content.strip()) < 50:
                    continue
                
                # Check if content is raw PDF and extract text
                if content.startswith('%PDF') or content.startswith('PK'):
                    try:
                        content_bytes = content.encode('latin-1', errors='ignore')
                        extracted_text = extract_text_from_pdf(content_bytes)
                        
                        if extracted_text and len(extracted_text.strip()) > 100:
                            content = extracted_text
                            logger.info(f"Extracted text from PDF during reload: {filename} ({len(content)} chars)")
                        else:
                            logger.warning(f"Could not extract text from PDF: {filename}")
                            continue
                    except Exception as extract_err:
                        logger.error(f"Error extracting PDF text from {filename}: {extract_err}")
                        continue
                
                # Recreate chunks from content
                paragraphs = content.split('\n\n')
                chunks = []
                current_chunk = ""
                
                for para in paragraphs:
                    if len(current_chunk) + len(para) < chunk_size:
                        current_chunk += para + "\n\n"
                    else:
                        if len(current_chunk.strip()) > 50:
                            chunks.append(current_chunk.strip())
                        current_chunk = para + "\n\n"
                
                if len(current_chunk.strip()) > 50:
                    chunks.append(current_chunk.strip())
                
                # Fallback to character-based chunking
                if len(chunks) == 0:
                    for i in range(0, len(content), chunk_size - overlap):
                        chunk = content[i:i + chunk_size]
                        if len(chunk.strip()) > 50:
                            chunks.append(chunk)
                
                if chunks:
                    ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
                    metadatas = [{"doc_id": doc_id, "doc_type": doc_type, "chunk_index": i, "filename": filename} for i in range(len(chunks))]
                    
                    # Add in batches to avoid memory issues
                    batch_size = 500
                    for batch_start in range(0, len(chunks), batch_size):
                        batch_end = min(batch_start + batch_size, len(chunks))
                        knowledge_collection.add(
                            documents=chunks[batch_start:batch_end],
                            ids=ids[batch_start:batch_end],
                            metadatas=metadatas[batch_start:batch_end]
                        )
                    
                    total_chunks_loaded += len(chunks)
                    logger.info(f"Reloaded document '{filename}': {len(chunks)} chunks")
                    
            except Exception as doc_error:
                logger.error(f"Error reloading document {doc.get('name', 'unknown')}: {doc_error}")
                continue
        
        knowledge_base_loaded = True
        logger.info(f"Knowledge base reload complete: {total_chunks_loaded} chunks from {len(documents)} documents")
        return total_chunks_loaded
        
    except Exception as e:
        logger.error(f"Error reloading knowledge base: {e}")
        knowledge_base_loaded = True  # Mark as loaded to prevent blocking
        return 0


@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup"""
    logger.info("Starting SABIA API...")
    
    # Ensure default admin user exists
    await create_default_admin()
    
    # Reload knowledge base from MongoDB into ChromaDB
    chunks_loaded = await reload_knowledge_base_from_mongodb()
    logger.info(f"Startup complete. Knowledge base has {chunks_loaded} chunks.")


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
