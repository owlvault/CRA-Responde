# SIRP-Aseo - Sistema Inteligente de Respuesta a Peticiones Ciudadanas

## Problema Original
Sistema para responder peticiones ciudadanas sobre servicios de aseo público utilizando RAG avanzado, con control de costos (FinOps), iteraciones de entrenamiento con human-in-the-loop, y dashboard de control.

## Arquitectura
- **Frontend**: React + Shadcn/UI + Recharts + Tailwind CSS
- **Backend**: FastAPI + Python
- **Base de Datos**: MongoDB (peticiones, configuración, iteraciones, usuarios)
- **Vector Store**: ChromaDB local (RAG)
- **LLM**: Gemini 2.5 Flash via Emergent LLM Key
- **Autenticación**: JWT con bcrypt

## User Personas
1. **Administradores**: Acceso completo - configuran sistema, monitorean costos, gestionan usuarios
2. **Validadores**: Acceso limitado - solo pueden validar respuestas de peticiones asignadas

## Core Requirements
- [x] Ingesta de archivos Excel con peticiones
- [x] Deduplicación semántica de preguntas
- [x] Sistema RAG con base de conocimiento restringida
- [x] Generación con Gemini usando few-shot learning
- [x] Flujo iterativo con calificación humana (0-5)
- [x] Dashboard con KPIs de progreso, calidad y costos
- [x] Caché de respuestas para optimización de costos
- [x] Exportación de resultados a Excel
- [x] **Sistema multiusuario con roles (Admin/Validador)**

## Implementado v3.0 (2026-02-07)

### Sistema Multiusuario
- **Autenticación JWT**: Login seguro con tokens de acceso
- **Roles de Usuario**:
  - **Admin**: Acceso completo a todos los módulos
  - **Validador**: Acceso solo a Dashboard e Iteraciones
- **Gestión de Usuarios** (Admin):
  - Crear/eliminar usuarios
  - Activar/desactivar usuarios
  - Asignación automática equitativa de peticiones a validadores
- **Usuario Admin por Defecto**: admin@sirp-aseo.com / admin123

### Endpoints de Autenticación
- `POST /api/auth/login`: Iniciar sesión
- `POST /api/auth/register`: Registrar usuario (admin only)
- `GET /api/auth/me`: Obtener usuario actual
- `GET /api/users`: Listar usuarios (admin only)
- `PUT /api/users/{id}/toggle-active`: Activar/desactivar usuario
- `DELETE /api/users/{id}`: Eliminar usuario
- `POST /api/users/auto-assign-iteration/{num}`: Asignar peticiones automáticamente

### Frontend
- Página de Login con manejo de errores
- Navegación condicional por rol
- Página de Gestión de Usuarios (admin)
- Context API para manejo de autenticación
- Rutas protegidas

## Implementado v2.0 (Sesión anterior)

### Nueva Interfaz de Validación Humana
- **Layout de 3 paneles**: Petición | Respuesta | Evaluación
- **Rúbrica de 5 criterios ponderados**
- **Calificación automática ponderada**
- **Acciones rápidas**: Aprobar / Rechazar con un clic
- **Navegación por teclado**

### Optimización de Recursos
- Cálculo de complejidad de preguntas
- Clustering HDBSCAN para muestreo inteligente
- Endpoint de métricas de calidad
- Tracking de eficiencia de caché

## Credenciales de Prueba
- **Admin**: admin@sirp-aseo.com / admin123
- **Validador**: validador@sirp-aseo.com / val123

## Backlog Priorizado

### P0 (Crítico)
- [x] Sistema multiusuario con roles ✅

### P1 (Alto)
- [ ] Auto-evaluación con modelo "Juez"
- [ ] Soporte para PDFs en base de conocimiento

### P2 (Medio)
- [ ] Modo offline completo
- [ ] Exportación con formato personalizado
- [ ] Histórico de versiones de respuestas

### P3 (Bajo)
- [ ] Tema oscuro
- [ ] Notificaciones por email

## Documentación
- Plan de implementación: /app/docs/PLAN_IMPLEMENTACION_V2.md
- Auditoría de requerimientos: /app/docs/AUDITORIA_REQUERIMIENTOS.md
- Flujo de trabajo: /app/docs/FLUJO_TRABAJO_COMPLETO.md

## Próximas Tareas
1. Implementar auto-evaluación con modelo Juez
2. Mejorar soporte para PDFs en base de conocimiento
3. Calibrar umbrales de calidad según resultados
