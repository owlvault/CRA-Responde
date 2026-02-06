# FLUJO DE TRABAJO COMPLETO - SIRP-Aseo

## Diagrama del Proceso

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        FLUJO DE UNA ITERACIÓN                           │
└─────────────────────────────────────────────────────────────────────────┘

    ┌──────────────┐
    │   INICIO     │
    └──────┬───────┘
           │
           ▼
┌─────────────────────┐     ┌─────────────────────────────────────────┐
│ 1. CARGAR DOCS      │     │ Ir a "Base de Conocimiento"             │
│    BASE CONOCIM.    │────▶│ • Arrastrar archivos (.txt, .pdf, .md)  │
│    (Una sola vez)   │     │ • Seleccionar tipo de documento         │
└─────────┬───────────┘     │ • Click "Cargar Documentos"             │
          │                 └─────────────────────────────────────────┘
          ▼
┌─────────────────────┐     ┌─────────────────────────────────────────┐
│ 2. CARGAR EXCEL     │     │ Ir a "Ingesta de Datos"                 │
│    CON PETICIONES   │────▶│ • Arrastrar archivo Excel               │
└─────────┬───────────┘     │ • Sistema detecta columna de preguntas  │
          │                 │ • Muestra: únicos, duplicados, costo    │
          ▼                 └─────────────────────────────────────────┘
┌─────────────────────┐     ┌─────────────────────────────────────────┐
│ 3. INICIAR          │     │ Ir a "Dashboard"                        │
│    ITERACIÓN        │────▶│ • Click "Nueva Iteración"               │
└─────────┬───────────┘     │ • Sistema usa HDBSCAN para muestreo     │
          │                 │ • Genera 15 respuestas con IA           │
          │                 │ • Muestra indicador de progreso         │
          ▼                 └─────────────────────────────────────────┘
┌─────────────────────┐     
│ 4. ESTADO:          │     
│    "ESPERANDO       │     
│    RETROALIMENT."   │     
└─────────┬───────────┘     
          │
          ▼
┌─────────────────────┐     ┌─────────────────────────────────────────┐
│ 5. VALIDAR          │     │ Ir a "Iteraciones" → Click en iteración │
│    RESPUESTAS       │────▶│                                         │
│    (RETROALIMENT.)  │     │ INTERFAZ DE 3 PANELES:                  │
└─────────┬───────────┘     │ ┌─────────┬─────────────┬──────────┐    │
          │                 │ │Petición │ Respuesta   │Evaluación│    │
          │                 │ │Ciudadana│ Generada IA │ Rúbrica  │    │
          │                 │ └─────────┴─────────────┴──────────┘    │
          │                 │                                         │
          │                 │ OPCIONES DE CALIFICACIÓN:               │
          │                 │ • [Aprobar] = Score 5.0 (automático)    │
          │                 │ • [Rechazar] = Score 1.0 (automático)   │
          │                 │ • Sliders individuales por criterio     │
          │                 │                                         │
          │                 │ RÚBRICA DE 5 CRITERIOS:                 │
          │                 │ • Precisión (30%)                       │
          │                 │ • Completitud (25%)                     │
          │                 │ • Claridad (20%)                        │
          │                 │ • Tono Jurídico (15%)                   │
          │                 │ • Citación (10%)                        │
          │                 │                                         │
          │                 │ NAVEGACIÓN:                             │
          │                 │ • ← → Anterior/Siguiente                │
          │                 │ • Tecla 5 = Aprobar rápido              │
          │                 │ • Tecla 1 = Rechazar rápido             │
          │                 └─────────────────────────────────────────┘
          │
          ▼
┌─────────────────────┐     ┌─────────────────────────────────────────┐
│ 6. ENVIAR           │     │ Click "Enviar Evaluación (15 respuestas)"│
│    EVALUACIÓN       │────▶│ • Sistema calcula calidad promedio      │
│                     │     │ • Respuestas ≥4.0 → aprobadas (few-shot)│
└─────────┬───────────┘     │ • Respuestas <4.0 → marcadas p/mejora   │
          │                 └─────────────────────────────────────────┘
          │
          ▼
    ┌─────────────┐
    │ ¿Calidad    │
    │ promedio    │
    │ ≥ 4.0?      │
    └──────┬──────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
   [SÍ]        [NO]
     │           │
     ▼           ▼
┌──────────┐ ┌──────────────┐
│ Estado:  │ │ ¿Iteración   │
│ "LISTO   │ │ < 5?         │
│ PARA     │ └───────┬──────┘
│ PRODUC." │         │
└────┬─────┘    ┌────┴────┐
     │          │         │
     ▼          ▼         ▼
┌──────────┐ [SÍ]      [NO]
│"Procesar │   │         │
│ Todo"    │   ▼         ▼
└────┬─────┘ Volver   ┌────────────┐
     │       a paso   │ Generar    │
     ▼       3        │ REPORTE DE │
┌──────────┐          │ FALLAS     │
│ PROCESA  │          └────────────┘
│ 100%     │
│ PREGUNTAS│
└────┬─────┘
     │
     ▼
┌──────────────┐
│   EXPORTAR   │
│   RESULTADOS │
│   (Excel)    │
└──────────────┘
```

---

## DETALLE DE CADA PASO

### PASO 1: Cargar Base de Conocimiento
**Ubicación:** Menú lateral → "Base de Conocimiento"

**Acción:**
1. Seleccionar tipo de documento (Metodología, Legal, Entrenamiento)
2. Arrastrar uno o múltiples archivos al área de carga
3. Click "Cargar Documentos"

**Resultado:** Documentos fragmentados e indexados en ChromaDB

---

### PASO 2: Cargar Excel con Peticiones
**Ubicación:** Menú lateral → "Ingesta de Datos"

**Acción:**
1. Arrastrar archivo Excel (.xlsx, .xls)
2. Sistema detecta automáticamente la columna de preguntas
3. Click "Procesar Archivo"

**Resultado:** 
- Total de registros cargados
- Preguntas únicas identificadas
- Duplicados eliminados
- Costo estimado calculado

---

### PASO 3: Iniciar Iteración
**Ubicación:** Menú lateral → "Dashboard"

**Acción:**
1. Click botón "Nueva Iteración"
2. Observar indicador de progreso animado
3. Esperar a que complete

**Proceso interno:**
- HDBSCAN agrupa preguntas por tema
- Selecciona muestra representativa (15 preguntas)
- Genera respuestas con Gemini + RAG
- Usa ejemplos aprobados anteriores (few-shot)

**Resultado:** Estado cambia a "Esperando Retroalimentación"

---

### PASO 4: Validar Respuestas (RETROALIMENTACIÓN)
**Ubicación:** Menú lateral → "Iteraciones" → Click en iteración

**Interfaz de 3 paneles:**

| Panel Izquierdo | Panel Central | Panel Derecho |
|-----------------|---------------|---------------|
| Petición original | Respuesta IA | Rúbrica evaluación |
| Contexto | Botón "Editar" | Sliders 0-5 |
| Metadata | | Calificación final |

**Opciones de calificación:**

| Acción | Resultado | Atajo |
|--------|-----------|-------|
| Click "Aprobar" | Score = 5.0, avanza a siguiente | Tecla `5` |
| Click "Rechazar" | Score = 1.0, permanece | Tecla `1` |
| Mover sliders | Score ponderado calculado | - |
| Click "Editar" | Permite modificar respuesta | - |

**Criterios de la rúbrica:**

| Criterio | Peso | Pregunta guía |
|----------|------|---------------|
| Precisión | 30% | ¿Información correcta según metodología? |
| Completitud | 25% | ¿Responde todos los aspectos? |
| Claridad | 20% | ¿Comprensible para ciudadano? |
| Tono Jurídico | 15% | ¿Cumple formalidad legal? |
| Citación | 10% | ¿Referencia normas correctamente? |

---

### PASO 5: Enviar Evaluación
**Acción:** Click "Enviar Evaluación (N respuestas)"

**Proceso:**
- Calcula promedio ponderado de todas las calificaciones
- Respuestas con score ≥ 4.0 → marcadas como "aprobadas"
- Respuestas aprobadas se usan como ejemplos en próximas iteraciones

**Resultado según calidad promedio:**

| Calidad | Siguiente estado | Acción disponible |
|---------|------------------|-------------------|
| ≥ 4.0 | "Listo para Producción" | Botón "Procesar Todo" |
| < 4.0 (iter < 5) | "Listo" | Botón "Nueva Iteración" |
| < 4.0 (iter = 5) | "Requiere revisión" | Generar reporte de fallas |

---

### PASO 6: Procesar Todo (Producción)
**Ubicación:** Dashboard → Botón "Procesar Todo"

**Proceso:**
- Procesa 100% de preguntas pendientes
- Usa ejemplos aprobados para mejor calidad
- Aplica caché para preguntas similares
- Genera score automático (ai_score)

**Resultado:** Ir a "Resultados" → "Exportar Todo a Excel"

---

## ATAJOS DE TECLADO

| Tecla | Acción |
|-------|--------|
| `←` | Pregunta anterior |
| `→` | Pregunta siguiente |
| `5` | Aprobar rápido (score 5.0) |
| `1` | Rechazar rápido (score 1.0) |

---

## MÉTRICAS VISIBLES EN DASHBOARD

| Métrica | Descripción |
|---------|-------------|
| Progreso Total | % de preguntas procesadas |
| Iteración Actual | Número de iteración (máx 5) |
| Calidad Promedio | Promedio de calificaciones humanas |
| Costo Acumulado | USD real consumido |
| Costo Estimado | USD proyectado inicial |
| En Caché | Respuestas reutilizadas ($0 adicional) |

---

## ARCHIVOS DE SALIDA

| Archivo | Ubicación | Contenido |
|---------|-----------|-----------|
| `salida_iteracion_X.xlsx` | dataoutput/ | Respuestas de iteración X |
| `resultados_completos.xlsx` | dataoutput/ | Todas las respuestas |
| `reporte_fallas_*.txt` | dataoutput/ | Diagnóstico de problemas |
| `log_tecnico_*.txt` | dataoutput/ | Métricas de ejecución |
