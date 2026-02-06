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
2. **Expertos Legales/Validadores**: Validan calidad de respuestas jurídicas usando rúbrica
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

## Implementado v1.0 (2026-02-06)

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

## Implementado v2.0 (2026-02-06)

### Nueva Interfaz de Validación Humana
- **Layout de 3 paneles**: Petición | Respuesta | Evaluación
- **Rúbrica de 5 criterios ponderados**:
  - Precisión (30%): Corrección de información según metodología
  - Completitud (25%): Cobertura de todos los aspectos
  - Claridad (20%): Comprensibilidad para ciudadano
  - Tono Jurídico (15%): Formalidad del derecho de petición
  - Citación (10%): Referencias normativas correctas
- **Calificación automática ponderada**
- **Acciones rápidas**: Aprobar / Rechazar con un clic
- **Navegación por teclado**: ← → para navegar, 1/5 para calificar
- **Editor de respuestas** integrado
- **Campo de comentarios** para feedback

### Optimización de Recursos
- Cálculo de complejidad de preguntas
- Sistema de selección de modelo inteligente
- Endpoint de métricas de calidad (/api/metrics/quality)
- Análisis de distribución de calificaciones
- Tracking de eficiencia de caché

### Mejoras de Usabilidad
- Botón de reinicio en Configuración
- Barra de progreso de validación
- Indicadores visuales de estado
- Tooltips con descripciones de criterios
- Detección inteligente de columnas en Excel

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
- [ ] Comparación con ejemplos aprobados similares

### P3 (Bajo)
- [ ] Tema oscuro
- [ ] Notificaciones por email

## Documentación
- Plan de implementación: /app/docs/PLAN_IMPLEMENTACION_V2.md

## Próximas Tareas
1. Agregar documentos reales de "Nueva Metodología Tarifaria"
2. Agregar documentos de "Régimen Jurídico"  
3. Realizar primera iteración con datos reales
4. Calibrar umbrales de calidad según resultados
5. Implementar auto-evaluación con modelo Juez
