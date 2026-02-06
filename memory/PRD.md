# SIRP-Aseo - Sistema Inteligente de Respuesta a Peticiones Ciudadanas

## Problema Original
Sistema para responder peticiones ciudadanas sobre servicios de aseo público utilizando RAG avanzado, con control de costos (FinOps), iteraciones de entrenamiento con human-in-the-loop, y dashboard de control.

## Arquitectura
- **Frontend**: React + Shadcn/UI + Recharts + Tailwind CSS
- **Backend**: FastAPI + Python
- **Base de Datos**: MongoDB (peticiones, configuración, iteraciones)
- **Vector Store**: ChromaDB local (RAG)
- **LLM**: Gemini 2.5 Flash via Emergent LLM Key

## User Personas
1. **Funcionarios Públicos**: Responsables de responder peticiones ciudadanas
2. **Expertos Legales**: Validan calidad de respuestas jurídicas
3. **Administradores**: Configuran sistema y monitorean costos

## Core Requirements
- [x] Ingesta de archivos Excel con peticiones
- [x] Deduplicación semántica de preguntas
- [x] Sistema RAG con base de conocimiento restringida
- [x] Generación con Gemini usando few-shot learning
- [x] Flujo iterativo con calificación humana (0-5)
- [x] Dashboard con KPIs de progreso, calidad y costos
- [x] Caché de respuestas para optimización de costos
- [x] Exportación de resultados a Excel

## Implementado (2026-02-06)

### Backend
- API REST completa con FastAPI
- Gestión de configuración de costos
- Upload y procesamiento de Excel
- Sistema RAG con ChromaDB
- Iteraciones con muestreo inteligente
- Feedback humano y few-shot learning
- Exportación a Excel
- Estadísticas y métricas

### Frontend
- Dashboard con 4 KPI cards (Progreso, Iteración, Costo, Datos)
- Gráficos de calidad por iteración (Line Chart)
- Gráficos de costos estimado vs real (Bar Chart)
- Página de Ingesta con drag & drop
- Gestión de Base de Conocimiento
- Revisión de iteraciones con sliders de calificación
- Configuración de parámetros
- Tabla de resultados con paginación

## Backlog Priorizado

### P0 (Crítico)
- ✅ Todas las funcionalidades core implementadas

### P1 (Alto)
- [ ] Clustering HDBSCAN para muestreo más inteligente
- [ ] Auto-evaluación con modelo "Juez"
- [ ] Soporte para PDFs en base de conocimiento

### P2 (Medio)
- [ ] Modo offline completo
- [ ] Exportación con formato personalizado
- [ ] Histórico de versiones de respuestas

### P3 (Bajo)
- [ ] Tema oscuro
- [ ] Notificaciones por email

## Próximas Tareas
1. Agregar documentos reales de "Nueva Metodología Tarifaria"
2. Agregar documentos de "Régimen Jurídico"
3. Realizar primera iteración con datos reales
4. Calibrar umbrales de calidad según resultados
