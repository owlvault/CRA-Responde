# SIRP-Aseo - Sistema Inteligente de Respuesta a Peticiones Ciudadanas

## Problema Original
Sistema para responder peticiones ciudadanas sobre servicios de aseo público utilizando RAG avanzado, con control de costos (FinOps), iteraciones de entrenamiento con human-in-the-loop, y dashboard de control.

## Arquitectura
- **Frontend**: React + Shadcn/UI + Recharts + Tailwind CSS
- **Backend**: FastAPI + Python
- **Base de Datos**: MongoDB (peticiones, configuración, iteraciones, usuarios, notificaciones)
- **Vector Store**: ChromaDB local (RAG)
- **LLM**: Gemini 2.5 Flash via Emergent LLM Key
- **PDF Processing**: PyMuPDF (fitz) para extracción de alta calidad
- **Autenticación**: JWT con bcrypt
- **Offline**: Service Worker + IndexedDB

## User Personas
1. **Administradores**: Acceso completo - configuran sistema, monitorean costos, gestionan usuarios
2. **Validadores**: Acceso limitado - validan respuestas de peticiones asignadas, ven sus métricas

## Core Requirements - COMPLETADOS ✅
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
- [x] Notificaciones cuando se asignan peticiones
- [x] Modo offline completo
- [x] Gráfico de dispersión human_score vs ai_score
- [x] **Exportación final: archivo original + respuesta + calificación IA + calificación humana**

## Formato de Exportación Final

El endpoint `GET /api/export-final` genera un archivo Excel con:
- **pregunta**: La pregunta original del ciudadano
- **respuesta**: La respuesta generada por IA
- **calificacion_ia**: Score del modelo juez (0-5, NaN si no evaluada)
- **calificacion_humana**: Score del validador humano (0-5, NaN si no evaluada)

Acceso desde UI: Página "Resultados" → Botón "Descargar Resultados Finales"

## Credenciales de Prueba
- **Admin**: admin@sirp-aseo.com / admin123
- **Validador**: validador@sirp-aseo.com / val123

## Endpoints Principales
```
# Exportación
GET /api/export/{iteration_number}   # Exportar iteración específica
GET /api/export-all                  # Exportar todo (formato interno)
GET /api/export-final                # ⭐ NUEVO: Archivo final con 4 columnas
GET /api/export/metrics/excel        # Métricas en Excel (admin)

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
POST /api/documents/batch (multifile upload con soporte PDF mejorado)
GET  /api/documents
DELETE /api/documents/{id}
```

## Backlog - TODO COMPLETADO ✅

Todas las funcionalidades solicitadas han sido implementadas.

### Pendiente para futuro
- [ ] Integración real con servicio de email (SendGrid/Resend)
- [ ] Tema oscuro
- [ ] Histórico de versiones de respuestas

## Documentación
- Plan de implementación: /app/docs/PLAN_IMPLEMENTACION_V2.md
- Auditoría de requerimientos: /app/docs/AUDITORIA_REQUERIMIENTOS.md
- Flujo de trabajo: /app/docs/FLUJO_TRABAJO_COMPLETO.md

## Test Reports
- iteration_6.json: Sistema multiusuario (17/17 backend)
- iteration_7.json: Métricas + PDF + Evaluación IA (17/17 backend)
- iteration_8.json: Comparación H vs IA + Notificaciones + Offline (16/16 backend)

## Notas Técnicas
- **Email Notifications**: Actualmente MOCKED - se loguean pero no se envían
- **Modo Offline**: Datos cacheados por 1 hora máximo
- **PDF Extraction**: Soporta texto estructurado y tablas con PyMuPDF
