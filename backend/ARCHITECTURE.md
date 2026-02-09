# SABIA Backend - Arquitectura Modular

## Estructura de Directorios

```
backend/
├── server.py           # Servidor principal (monolito actual)
├── models/
│   └── __init__.py     # Modelos Pydantic (UserModel, PetitionModel, etc.)
├── services/
│   ├── __init__.py
│   ├── rag_service.py      # Servicio RAG (Gemini, ChromaDB)
│   └── clustering_service.py # HDBSCAN clustering
├── utils/
│   ├── __init__.py
│   ├── database.py     # Conexiones MongoDB y ChromaDB
│   └── auth.py         # Autenticación JWT
└── routes/             # (Pendiente) Endpoints separados por dominio
```

## Módulos Disponibles

### models/
Contiene todos los modelos Pydantic:
- `UserRole`, `UserModel`, `UserCreate`, `UserLogin`, `UserResponse`, `TokenResponse`
- `ConfigModel`, `ConfigUpdate`
- `PetitionModel`, `IterationModel`, `DocumentModel`
- `ProcessStateModel`, `FeedbackItem`, `FeedbackBatch`
- `StatsResponse`, `TestRAGRequest`

### services/rag_service.py
- `generate_response_with_gemini()` - Genera respuestas con Gemini
- `get_relevant_context()` - Recupera contexto de ChromaDB
- `get_approved_examples()` - Obtiene ejemplos aprobados para few-shot
- `extract_text_from_pdf()` - Extrae texto de PDFs con PyMuPDF
- `calculate_question_complexity()` - Calcula complejidad de preguntas

### services/clustering_service.py
- `cluster_questions_hdbscan()` - Clustering HDBSCAN para muestreo inteligente
- `select_representative_samples()` - Selección de muestras representativas

### utils/auth.py
- `verify_password()`, `get_password_hash()` - Hashing bcrypt
- `create_access_token()` - Generación de tokens JWT
- `get_user_by_email()`, `get_user_by_id()` - Búsqueda de usuarios
- `create_default_admin()` - Creación de admin por defecto

### utils/database.py
- `db` - Conexión MongoDB
- `knowledge_collection` - Colección ChromaDB
- `DATA_INPUT_DIR`, `DATA_OUTPUT_DIR`, `KNOWLEDGE_DIR` - Directorios

## Migración Pendiente

El archivo `server.py` actual (3300+ líneas) aún contiene toda la lógica. 
La migración a imports modulares debe hacerse incrementalmente:

1. ✅ Crear estructura de módulos
2. ✅ Extraer modelos a `models/__init__.py`
3. ✅ Extraer servicios RAG y clustering
4. ✅ Extraer utilidades de auth y database
5. ⬜ Migrar `server.py` para usar imports de módulos
6. ⬜ Separar endpoints en `routes/` por dominio:
   - `routes/auth.py` - Autenticación
   - `routes/users.py` - Gestión de usuarios
   - `routes/documents.py` - Documentos y base de conocimiento
   - `routes/iterations.py` - Iteraciones y procesamiento
   - `routes/validator.py` - Endpoints de validador
   - `routes/metrics.py` - Métricas y reportes
   - `routes/exports.py` - Exportaciones

## Uso

Los módulos ya pueden ser importados en nuevos archivos:

```python
from models import UserModel, PetitionModel, ConfigModel
from services import generate_response_with_gemini, cluster_questions_hdbscan
from utils import db, knowledge_collection, verify_password
```
