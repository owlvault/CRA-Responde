# SABIA Backend - Arquitectura Modular

## Estructura de Directorios

```
backend/
├── server.py               # Servidor principal (monolito - migración gradual)
├── models/
│   └── __init__.py         # Modelos Pydantic extraídos
├── services/
│   ├── __init__.py
│   ├── rag_service.py      # Servicio RAG (Gemini, ChromaDB, PDF)
│   └── clustering_service.py # HDBSCAN sampling
├── utils/
│   ├── __init__.py
│   ├── auth.py             # Autenticación JWT
│   └── database.py         # Conexiones MongoDB y ChromaDB
├── routes/
│   ├── __init__.py
│   ├── auth.py             # Endpoints de autenticación
│   ├── users.py            # Gestión de usuarios
│   ├── validator.py        # Endpoints de validador
│   ├── documents.py        # Documentos y base de conocimiento
│   ├── notifications.py    # Notificaciones
│   ├── iterations.py       # Iteraciones y procesamiento
│   ├── exports.py          # Exportaciones y reportes
│   └── metrics.py          # Métricas y estadísticas
└── ARCHITECTURE.md         # Esta documentación
```

## Módulos Creados ✅

### models/__init__.py
Todos los modelos Pydantic:
- `UserRole`, `UserModel`, `UserCreate`, `UserLogin`, `UserResponse`, `TokenResponse`
- `ConfigModel`, `ConfigUpdate`
- `PetitionModel`, `IterationModel`, `DocumentModel`
- `ProcessStateModel`, `FeedbackItem`, `FeedbackBatch`
- `StatsResponse`, `TestRAGRequest`

### services/rag_service.py
- `generate_response_with_gemini()` - Genera respuestas con Gemini
- `get_relevant_context()` - Recupera contexto de ChromaDB
- `get_approved_examples()` - Obtiene ejemplos aprobados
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
- Directorios de datos

### routes/ (TODOS CREADOS ✅)
- `auth.py` - Login, registro, perfil (3 endpoints)
- `users.py` - CRUD usuarios, asignaciones (5 endpoints)
- `validator.py` - Peticiones asignadas, feedback (2 endpoints)
- `documents.py` - Upload, listado, status, clear (6 endpoints)
- `notifications.py` - Notificaciones de usuario (3 endpoints)
- `iterations.py` - Iniciar iteración, listar, peticiones (5 endpoints)
- `exports.py` - Exportar resultados, reportes no-data (7 endpoints)
- `metrics.py` - Stats, quality, validators, human-vs-ai (7 endpoints)

## Estado de Migración

| Componente | Estado | Endpoints |
|------------|--------|-----------|
| models/ | ✅ Creado | N/A |
| services/rag_service | ✅ Creado | N/A |
| services/clustering | ✅ Creado | N/A |
| utils/auth | ✅ Creado | N/A |
| utils/database | ✅ Creado | N/A |
| routes/auth | ✅ Creado | 3 |
| routes/users | ✅ Creado | 5 |
| routes/validator | ✅ Creado | 2 |
| routes/documents | ✅ Creado | 6 |
| routes/notifications | ✅ Creado | 3 |
| routes/iterations | ✅ Creado | 5 |
| routes/exports | ✅ Creado | 7 |
| routes/metrics | ✅ Creado | 7 |
| **server.py migración** | 🔄 **Pendiente** | Reemplazar con imports |

**Total: 38 endpoints extraídos en módulos**

## Uso de Módulos

Los módulos ya pueden importarse:

```python
from models import UserModel, PetitionModel, ConfigModel, StatsResponse
from services import generate_response_with_gemini, cluster_questions_hdbscan
from utils import verify_password, create_access_token
from routes import (
    setup_auth_routes, setup_user_routes, setup_validator_routes,
    setup_document_routes, setup_notification_routes, setup_iteration_routes,
    setup_export_routes, setup_metrics_routes
)
```

## Próximo Paso

Migrar `server.py` (3300+ líneas) para usar imports de los módulos creados, eliminando código duplicado y reemplazando con llamadas a las funciones de setup de cada router.
