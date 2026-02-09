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
│   └── notifications.py    # Notificaciones
└── ARCHITECTURE.md         # Esta documentación
```

## Módulos Creados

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

### routes/
Endpoints separados por dominio:
- `auth.py` - Login, registro, perfil
- `users.py` - CRUD de usuarios, asignación de peticiones
- `validator.py` - Peticiones asignadas, feedback
- `documents.py` - Upload, listado, eliminación de documentos
- `notifications.py` - Notificaciones de usuario

## Estado de Migración

| Componente | Estado | Notas |
|------------|--------|-------|
| models/ | ✅ Creado | Modelos extraídos |
| services/rag_service | ✅ Creado | Lógica RAG extraída |
| services/clustering | ✅ Creado | HDBSCAN extraído |
| utils/auth | ✅ Creado | Auth extraído |
| utils/database | ✅ Creado | Conexiones extraídas |
| routes/auth | ✅ Creado | Endpoints de auth |
| routes/users | ✅ Creado | Endpoints de usuarios |
| routes/validator | ✅ Creado | Endpoints de validador |
| routes/documents | ✅ Creado | Endpoints de documentos |
| routes/notifications | ✅ Creado | Endpoints de notificaciones |
| server.py migración | 🔄 Pendiente | Reemplazar con imports |

## Uso de Módulos

Los módulos ya pueden importarse:

```python
from models import UserModel, PetitionModel, ConfigModel
from services import generate_response_with_gemini, cluster_questions_hdbscan
from utils import verify_password, create_access_token
from routes import auth_router, users_router
```

## Próximos Pasos

1. Migrar `server.py` para usar imports de módulos
2. Crear routes adicionales (iterations, exports, reports, metrics)
3. Eliminar código duplicado del server.py
4. Tests unitarios para cada módulo
