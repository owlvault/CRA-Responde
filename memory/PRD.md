# SIRP-Aseo - Sistema Inteligente de Respuesta a Peticiones Ciudadanas

## Problema Original
Sistema para responder peticiones ciudadanas sobre servicios de aseo público utilizando RAG avanzado, con control de costos (FinOps), iteraciones de entrenamiento con human-in-the-loop, y dashboard de control.

## Arquitectura
- **Frontend**: React + Shadcn/UI + Recharts + Tailwind CSS
- **Backend**: FastAPI + Python
- **Base de Datos**: MongoDB (peticiones, configuración, iteraciones, usuarios)
- **Vector Store**: ChromaDB local (RAG)
- **LLM**: Gemini 2.5 Flash via Emergent LLM Key
- **PDF Processing**: PyMuPDF (fitz) para extracción de alta calidad
- **Autenticación**: JWT con bcrypt

## User Personas
1. **Administradores**: Acceso completo - configuran sistema, monitorean costos, gestionan usuarios
2. **Validadores**: Acceso limitado - validan respuestas de peticiones asignadas, ven sus métricas

## Core Requirements
- [x] Ingesta de archivos Excel con peticiones
- [x] Deduplicación semántica de preguntas
- [x] Sistema RAG con base de conocimiento restringida
- [x] Generación con Gemini usando few-shot learning
- [x] Flujo iterativo con calificación humana (0-5)
- [x] Dashboard con KPIs de progreso, calidad y costos
- [x] Caché de respuestas para optimización de costos
- [x] Exportación de resultados a Excel
- [x] Sistema multiusuario con roles (Admin/Validador)
- [x] **Auto-evaluación con modelo "Juez" (Gemini)**
- [x] **Soporte mejorado para PDFs con PyMuPDF**
- [x] **Panel de métricas para validadores**

## Implementado v3.1 (2026-02-07)

### Auto-evaluación con Modelo Juez
- **Endpoint** `POST /api/evaluate-response?petition_id=<id>`: Evalúa una respuesta usando IA
- **Endpoint** `POST /api/evaluate-batch?iteration_id=<id>`: Evalúa toda una iteración
- **Criterios de Evaluación**:
  - Precisión (0-5): ¿Información correcta y relevante?
  - Completitud (0-5): ¿Responde todos los aspectos?
  - Claridad (0-5): ¿Comprensible para ciudadano promedio?
  - Tono Jurídico (0-5): ¿Cumple formalidad legal?
  - Citación (0-5): ¿Referencia normas cuando corresponde?
- Genera `ai_score` que puede compararse con `human_score`

### Soporte Mejorado para PDFs
- **Librería**: PyMuPDF (fitz) v1.26.7
- **Características**:
  - Extracción de texto con preservación de estructura
  - Detección y extracción de tablas
  - Chunking semántico mejorado (1500 chars, 200 overlap)
  - Marcadores de página para referencia
- **Beneficios**: Mayor calidad en la base de conocimiento

### Panel de Métricas para Validadores
- **Ruta**: `/metricas`
- **Vista Admin**:
  - Tab "Vista General": KPIs globales, top validadores
  - Tab "Detalle por Validador": Tabla con métricas detalladas
  - Tab "Mis Estadísticas": Métricas personales del admin
- **Vista Validador**:
  - KPIs personales: Peticiones validadas, Calif. promedio, Tasa aprobación, Productividad
  - Comparación con equipo (percentil, promedios)
  - Gráficos: Distribución de calificaciones, Tendencia de calidad, Validaciones por iteración
- **Endpoints**:
  - `GET /api/metrics/validators`: Métricas de todos los validadores (admin only)
  - `GET /api/metrics/my-performance`: Métricas del usuario actual

## Implementado v3.0 (2026-02-07)

### Sistema Multiusuario
- Autenticación JWT con login seguro
- Roles: Admin (acceso completo), Validador (acceso limitado)
- Gestión de usuarios (crear, eliminar, activar/desactivar)
- Asignación automática equitativa de peticiones
- Usuario admin por defecto: admin@sirp-aseo.com / admin123

## Credenciales de Prueba
- **Admin**: admin@sirp-aseo.com / admin123
- **Validador**: validador@sirp-aseo.com / val123

## Endpoints Principales
```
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
GET /api/metrics/validators (admin)
GET /api/metrics/my-performance
GET /api/metrics/quality

# Evaluación IA
POST /api/evaluate-response?petition_id=<id>
POST /api/evaluate-batch?iteration_id=<id>

# Documentos
POST /api/documents/batch (multifile upload)
GET  /api/documents
DELETE /api/documents/{id}
```

## Backlog Priorizado

### P0 (Crítico) - COMPLETADO ✅
- [x] Sistema multiusuario con roles
- [x] Auto-evaluación con modelo Juez
- [x] Soporte mejorado para PDFs
- [x] Panel de métricas para validadores

### P1 (Alto)
- [ ] Dashboard de comparación humano vs IA
- [ ] Exportación de métricas a PDF/Excel

### P2 (Medio)
- [ ] Modo offline completo
- [ ] Histórico de versiones de respuestas
- [ ] Notificaciones cuando se asignan peticiones

### P3 (Bajo)
- [ ] Tema oscuro
- [ ] Integración con email para notificaciones

## Documentación
- Plan de implementación: /app/docs/PLAN_IMPLEMENTACION_V2.md
- Auditoría de requerimientos: /app/docs/AUDITORIA_REQUERIMIENTOS.md
- Flujo de trabajo: /app/docs/FLUJO_TRABAJO_COMPLETO.md

## Test Reports
- iteration_6.json: Sistema multiusuario (17/17 backend)
- iteration_7.json: Métricas + PDF + Evaluación IA (17/17 backend, 100% frontend)
