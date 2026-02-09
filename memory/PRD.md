# SABIA - Asistente IA de la CRA para Marcos Tarifarios

## Descripción
**SABIA** es el asistente de inteligencia artificial de la **CRA** (Comisión de Regulación de Agua Potable y Saneamiento Básico) para responder inquietudes ciudadanas sobre los nuevos marcos tarifarios.

## Arquitectura
- **Frontend**: React + Shadcn/UI + Recharts + Tailwind CSS
- **Backend**: FastAPI + Python (estructura modular completada)
- **Base de Datos**: MongoDB (peticiones, configuración, iteraciones, usuarios, notificaciones, chunks)
- **Vector Store**: ChromaDB local (RAG) - en memoria, recarga desde MongoDB
- **LLM**: Gemini 2.5 Flash via Emergent LLM Key
- **PDF Processing**: PyMuPDF (fitz) para extracción de alta calidad
- **Autenticación**: JWT con bcrypt

## Estructura Backend Modular ✅ (COMPLETADA)
```
backend/
├── server.py                   # Servidor principal (monolito funcional)
├── models/__init__.py          # Modelos Pydantic
├── services/
│   ├── rag_service.py          # RAG, Gemini, PDF extraction
│   └── clustering_service.py   # HDBSCAN sampling
├── utils/
│   ├── auth.py                 # JWT, passwords
│   └── database.py             # MongoDB, ChromaDB
└── routes/                     # 38 endpoints extraídos
    ├── auth.py                 # Login, registro (3)
    ├── users.py                # Gestión de usuarios (5)
    ├── validator.py            # Peticiones, feedback (2)
    ├── documents.py            # Documentos, base conocimiento (6)
    ├── notifications.py        # Notificaciones (3)
    ├── iterations.py           # Iteraciones, procesamiento (5)
    ├── exports.py              # Exportaciones, reportes (7)
    └── metrics.py              # Métricas, estadísticas (7)
```

## User Personas
1. **Administradores**: Acceso completo - configuran sistema, monitorean costos, gestionan usuarios
2. **Validadores**: Acceso limitado - validan respuestas de peticiones asignadas, ven sus métricas

## Funcionalidades Implementadas ✅
- [x] Ingesta de archivos Excel con peticiones
- [x] Deduplicación semántica de preguntas
- [x] Sistema RAG con base de conocimiento restringida
- [x] Generación con Gemini usando few-shot learning
- [x] Flujo iterativo con calificación humana (0-5)
- [x] Dashboard con KPIs de progreso, calidad y costos
- [x] Caché de respuestas para optimización de costos
- [x] Exportación de resultados a Excel
- [x] Sistema multiusuario con roles (Admin/Validador)
- [x] Auto-evaluación con modelo "Juez" (Gemini)
- [x] Soporte mejorado para PDFs con PyMuPDF
- [x] Panel de métricas para validadores
- [x] Dashboard de comparación Humano vs IA
- [x] Exportación de métricas a Excel
- [x] Notificaciones cuando se asignan peticiones (placeholder - email no integrado)
- [x] Modo offline completo (placeholder - service worker vacío)
- [x] Gráfico de dispersión human_score vs ai_score
- [x] Exportación final: archivo original + respuesta + calificación IA + calificación humana
- [x] Detección de documentos corruptos y alerta para re-carga
- [x] Persistencia de chunks en MongoDB para recarga

## Credenciales de Prueba
- **Admin**: admin@sabia.com / admin123
- **Validador**: validador@sirp-aseo.com / val123

## Formato de Exportación Final

El endpoint `GET /api/export-final` genera un archivo Excel con:
- **pregunta**: La pregunta original del ciudadano
- **respuesta**: La respuesta generada por IA
- **calificacion_ia**: Score del modelo juez (0-5)
- **calificacion_humana**: Score del validador humano (0-5)

## Endpoints Principales
```
# Exportación
GET /api/export/{iteration_number}
GET /api/export-all
GET /api/export-final
GET /api/export/metrics/excel

# Autenticación
POST /api/auth/login
POST /api/auth/register
GET  /api/auth/me

# Usuarios (admin)
GET  /api/users
PUT  /api/users/{id}/toggle-active
DELETE /api/users/{id}
POST /api/users/auto-assign-iteration/{num}

# Métricas
GET /api/metrics/validators
GET /api/metrics/my-performance
GET /api/metrics/quality

# Comparación Humano vs IA
GET /api/comparison/human-vs-ai

# Notificaciones
GET  /api/notifications
PUT  /api/notifications/{id}/read
PUT  /api/notifications/read-all

# Evaluación IA
POST /api/evaluate-response?petition_id=<id>
POST /api/evaluate-batch?iteration_id=<id>

# Documentos
POST /api/documents/batch
GET  /api/documents
DELETE /api/documents/{id}
```

## Notas Técnicas
- **Email Notifications**: Actualmente MOCKED - se loguean pero no se envían
- **Modo Offline**: Datos cacheados por 1 hora máximo
- **PDF Extraction**: Soporta texto estructurado y tablas con PyMuPDF
- **Version**: 3.2.0
