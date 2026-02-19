# Documentación Técnica: CRA-Responde-Participa

## 1. Arquitectura del Sistema

El sistema **SIRP-Aseo (CRA-Responde-Participa)** es una plataforma de gobierno digital diseñada para automatizar y asistir la respuesta a peticiones ciudadanas sobre regulación de aseo. Utiliza una arquitectura de **microservicios contenerizados** con un enfoque en RAG (Retrieval-Augmented Generation) iterativo.

### 1.1 Componentes Principales
| Componente | Tecnología | Responsabilidad |
|:--- |:--- |:--- |
| **Backend API** | FastAPI (Python 3.10) | Orquestación, lógica de negocio, endpoints REST, gestión de usuarios. |
| **Frontend App** | React 18 + Vite | Interfaz de usuario para administradores y validadores. |
| **Base de Datos** | MongoDB 6.0 | Persistencia de datos no relacionales (Peticiones, Usuarios, Logs). |
| **Vector Engine** | ChromaDB | Almacenamiento y búsqueda semántica de vectores (Embeddings). |
| **LLM Provider** | Google Gemini 1.5/2.0 | Generación de texto y razonamiento complejo. |

---

## 2. Esquema de Base de Datos (MongoDB)

El sistema utiliza MongoDB con las siguientes colecciones principales. Los esquemas son validados mediante Pydantic en el backend.

### 2.1 Colección `users` (Usuarios)
Gestiona el acceso y roles del sistema.
- `id`: UUID (String)
- `email`: String (Indexado, Único)
- `hashed_password`: String (Argon2/Bcrypt)
- `role`: Enum ("admin", "validator")
- `is_active`: Boolean
- `assigned_petitions`: List[UUID] (IDs de peticiones asignadas para validación)

### 2.2 Colección `petitions` (Peticiones)
Almacena cada pregunta ciudadana y su ciclo de vida.
- `id`: UUID
- `question`: String (Texto de la petición)
- `question_hash`: String (MD5 para detección de duplicados)
- `response`: String (Respuesta generada por IA)
- `human_score`: Float (0.0 - 5.0, Calificación del validador)
- `ai_score`: Float (Evaluación automática experimental)
- `is_approved`: Boolean (Si `human_score` >= Umbral de Calidad)
- `iteration_generated`: Int (Número de iteración donde se procesó)
- `cluster_id`: Int (ID del grupo temático, si aplica)
- `embeddings`: List[Float] (Vector semántico de la pregunta)
- `cost`: Float (Costo estimado en USD)
- `metadata`: Object (Categoría, Fecha radicación, etc.)

### 2.3 Colección `documents` & `chunks` (Conocimiento)
Base de conocimiento regulatoria.
- **Documents**: Metadatos del archivo (Nombre, Tipo, Fecha carga).
- **Chunks**: Fragmentos de texto indexados.
    - `doc_id`: UUID (Ref a Document)
    - `content`: String (Texto del fragmento)
    - `vector_id`: String (Ref a ChromaDB)

### 2.4 Colección `iterations` (Control de Proceso)
Registro de cada ciclo de procesamiento por lotes.
- `iteration_number`: Int
- `status`: Enum ("in_progress", "awaiting_feedback", "completed")
- `clustering_method`: String ("hdbscan", "random", "lite")
- `samples_count`: Int
- `avg_quality`: Float

### 2.5 Colección `config` (Configuración Dinámica)
Configuración en caliente del sistema.
- `llm_model`: String (ej. "gemini-1.5-flash")
- `cost_input_1m`: Float
- `cost_output_1m`: Float
- `similarity_threshold`: Float (0.0 - 1.0)
- `quality_threshold`: Float (ej. 4.0)

---

## 3. API Reference (Endpoints Clave)

Todos los endpoints están prefijados con `/api`.

### 3.1 Autenticación & Usuarios
- `POST /auth/login`: Obtiene token JWT.
- `POST /auth/register`: Crea nuevo usuario (Admin only).
- `GET /users`: Lista usuarios y métricas de desempeño.
- `POST /users/auto-assign-iteration/{id}`: Distribuye carga de validación equitativamente.

### 3.2 Gestión de Conocimiento (RAG)
- `POST /upload-excel`: Ingesta masiva de peticiones (detecta columnas auto.).
- `POST /documents`: Carga PDF/Word, extrae texto, chunking y vectorización.
- `DELETE /documents/clear-all`: Limpia base de conocimiento y vectores.

### 3.3 Procesamiento (Core)
- `POST /iterations/start`: Inicia un nuevo ciclo.
    1. Identifica peticiones pendientes.
    2. Ejecuta Clustering (HDBSCAN).
    3. Selecciona muestras representativas.
    4. Genera respuestas con Gemini.
- `POST /validator/submit-feedback`: Recibe calificaciones humanas.
    - Si la calidad es alta, la respuesta se promueve a "Few-Shot Example" para la siguiente iteración.

### 3.4 Reportes y Métricas
- `GET /stats`: Métricas globales (Costo, Avance, Calidad).
- `GET /export-final`: Descarga Excel con todas las peticiones, respuestas y calificaciones.
- `GET /reports/no-data-summary`: Análisis de preguntas sin cobertura en la base de conocimiento.

---

## 4. Algoritmos y Lógica de Negocio

### 4.1 Estrategia de Clustering (Sampling Inteligente)
Para optimizar costos y tiempos de validación, no se procesan todas las preguntas secuencialmente.
1. **Vectorización**: TF-IDF sobre el corpus de preguntas pendientes.
2. **HDBSCAN**: Algoritmo de densidad para encontrar grupos temáticos naturales sin definir K clusters a priori.
3. **Selección Estratégica**: Se extraen `N` muestras de cada cluster denso + `M` muestras de ruido (outliers) para asegurar cobertura total del espacio problemático.

### 4.2 RAG Avanzado (Retrieval-Augmented Generation)
El servicio `rag_service.py` implementa un pipeline sofisticado:
1. **Input**: Pregunta ciudadana.
2. **Query Expansion**: (Implícito en el modelo) Análisis semántico.
3. **Retrieval**: Búsqueda KNN en ChromaDB.
    - *Filtro de Ruido*: Descarta fragmentos con distancia > `threshold`.
4. **Few-Shot Selection**: Busca en MongoDB de 3 a 5 ejemplos de preguntas similares que ya fueron **aprobadas** por humanos en iteraciones previas.
5. **Generation**: Prompt Engineering con rol de experto legal CRA.

### 4.3 Cálculo de Complejidad
Heurística (`calculate_question_complexity`) para priorizar revisión humana:
- Detecta múltiples intenciones (preguntas compuestas).
- Analiza densidad de términos jurídicos ("resolución", "costo medio", "componente").
- Penaliza preguntas excesivamente largas o cortas/ambiguas.

---

## 5. Despliegue y Seguridad

### 5.1 Variables de Entorno (.env)
| Variable | Descripción |
|:--- |:--- |
| `MONGO_URL` | Connection string a MongoDB. |
| `GOOGLE_API_KEY` | Llave maestra de Gemini (puede ser sobrescrita en Config). |
| `JWT_SECRET` | Semilla para firma de tokens. |
| `ML_LITE_MODE` | "true"/"false". Si true, desactiva HDBSCAN pesado y usa muestreo aleatorio. |

### 5.2 Seguridad
- **RBAC (Role-Based Access Control)**: Middleware que restringe endpoints críticos solo a `admin`.
- **JWT Helper**: Tokens con expiración de 24h.
- **Passlib**: Hashing seguro de contraseñas con Argon2/Bcrypt.
- **Sanitización**: Validación estricta de Mime-Types en subida de archivos.
