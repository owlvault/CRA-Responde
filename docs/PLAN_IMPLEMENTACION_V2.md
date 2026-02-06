# Plan de Implementación SIRP-Aseo v2.0
## Mejores Prácticas de Usabilidad, Optimización y Validación Humana

---

## 1. USABILIDAD - Mejoras de Experiencia de Usuario

### 1.1 Principios de Diseño
- **Progresión Clara**: Indicadores visuales del estado del proceso (wizard steps)
- **Feedback Inmediato**: Confirmaciones visuales de cada acción
- **Prevención de Errores**: Validaciones en tiempo real antes de enviar
- **Recuperación Fácil**: Guardado automático del progreso

### 1.2 Mejoras de Navegación
| Actual | Propuesto |
|--------|-----------|
| Menú lateral estático | Breadcrumbs + indicador de progreso |
| Sin guía de flujo | Wizard con pasos numerados |
| Páginas independientes | Flujo conectado con transiciones |

### 1.3 Flujo de Trabajo Optimizado
```
[1. Cargar Docs] → [2. Subir Excel] → [3. Revisar Muestra] → [4. Validar] → [5. Producción]
     ↓                    ↓                   ↓                   ↓              ↓
  Base RAG          Deduplicación      Generar IA          Calificar      Procesar Todo
```

### 1.4 Accesibilidad
- Contraste WCAG AA mínimo
- Navegación por teclado completa
- Etiquetas descriptivas en formularios
- Mensajes de error claros y accionables

---

## 2. OPTIMIZACIÓN DE RECURSOS vs CALIDAD

### 2.1 Estrategia de Modelos Escalonada
```
┌─────────────────────────────────────────────────────────────┐
│  NIVEL 1: Gemini Flash (Default)                            │
│  - Costo: $0.075/1M tokens input                            │
│  - Uso: 80% de peticiones (casos estándar)                  │
│  - Latencia: ~2-3 segundos                                  │
├─────────────────────────────────────────────────────────────┤
│  NIVEL 2: Gemini Pro (Escalamiento)                         │
│  - Costo: $1.25/1M tokens input                             │
│  - Uso: 15% de peticiones (casos complejos)                 │
│  - Trigger: Calificación < 3 en iteración anterior          │
├─────────────────────────────────────────────────────────────┤
│  NIVEL 3: Revisión Humana Directa                           │
│  - Costo: Tiempo de experto                                 │
│  - Uso: 5% de peticiones (casos excepcionales)              │
│  - Trigger: Calificación < 2 o fuera de contexto RAG        │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Optimización de Caché
| Técnica | Ahorro Estimado | Implementación |
|---------|-----------------|----------------|
| Caché por hash exacto | 20-30% | ✅ Implementado |
| Similitud semántica >0.95 | 15-25% adicional | 🔄 Propuesto |
| Plantillas de respuesta | 10-15% adicional | 🔄 Propuesto |

### 2.3 Métricas de Costo-Calidad
- **Costo por Respuesta Aprobada**: Target < $0.002
- **Tasa de Aprobación Primera Vez**: Target > 75%
- **Ratio Caché Hit**: Target > 40%

### 2.4 Algoritmo de Selección de Modelo
```python
def seleccionar_modelo(pregunta, historial):
    complejidad = calcular_complejidad(pregunta)
    calidad_previa = obtener_calidad_cluster(pregunta, historial)
    
    if complejidad < 0.3 and calidad_previa > 4.0:
        return "gemini-flash"  # Rápido y económico
    elif complejidad < 0.7 or calidad_previa > 3.0:
        return "gemini-flash"  # Default
    else:
        return "gemini-pro"    # Mayor capacidad
```

---

## 3. INTERFAZ DE VALIDACIÓN HUMANA

### 3.1 Diseño de la Interfaz de Evaluación

#### Panel Principal (3 columnas)
```
┌──────────────────┬──────────────────────────┬──────────────────┐
│                  │                          │                  │
│  PETICIÓN        │  RESPUESTA GENERADA      │  EVALUACIÓN      │
│  CIUDADANA       │                          │                  │
│                  │                          │  [Rúbrica]       │
│  • Contexto      │  • Respuesta IA          │  • Precisión     │
│  • Pregunta      │  • Fuentes citadas       │  • Completitud   │
│  • Metadata      │  • Confianza IA          │  • Tono          │
│                  │                          │  • Legalidad     │
│                  │                          │                  │
│                  │                          │  [Calificación]  │
│                  │                          │  ⭐⭐⭐⭐⭐        │
│                  │                          │                  │
└──────────────────┴──────────────────────────┴──────────────────┘
```

#### Rúbrica de Evaluación (5 criterios)
| Criterio | Peso | Descripción |
|----------|------|-------------|
| **Precisión** | 30% | ¿La información es correcta según la metodología? |
| **Completitud** | 25% | ¿Responde todos los aspectos de la petición? |
| **Claridad** | 20% | ¿Es comprensible para el ciudadano? |
| **Tono Jurídico** | 15% | ¿Cumple formalidad del derecho de petición? |
| **Citación** | 10% | ¿Referencia correctamente las normas? |

#### Acciones Rápidas del Validador
- ✅ **Aprobar** (≥4.0): Agregar a ejemplos de few-shot
- ✏️ **Editar y Aprobar**: Corregir antes de aprobar
- ⚠️ **Rechazar con Feedback**: Indicar qué mejorar
- 🚫 **Marcar Fuera de Alcance**: No hay info en documentos

### 3.2 Flujo de Validación Optimizado
```
                    ┌─────────────┐
                    │   INICIO    │
                    └──────┬──────┘
                           ▼
              ┌────────────────────────┐
              │  Mostrar Petición #N   │
              │  con contexto RAG      │
              └───────────┬────────────┘
                          ▼
              ┌────────────────────────┐
              │  Validador Evalúa      │
              │  usando Rúbrica        │
              └───────────┬────────────┘
                          ▼
           ┌──────────────┴──────────────┐
           ▼                             ▼
    ┌─────────────┐              ┌─────────────┐
    │  Score ≥ 4  │              │  Score < 4  │
    └──────┬──────┘              └──────┬──────┘
           ▼                            ▼
    ┌─────────────┐              ┌─────────────┐
    │  Aprobar    │              │  Feedback   │
    │  Few-Shot+  │              │  Requerido  │
    └──────┬──────┘              └──────┬──────┘
           │                            │
           └──────────┬─────────────────┘
                      ▼
              ┌─────────────┐
              │  Siguiente  │
              │  Petición   │
              └─────────────┘
```

### 3.3 Ayudas al Validador
1. **Resaltado de Contexto**: Mostrar qué fragmentos del documento se usaron
2. **Comparación con Ejemplos**: Mostrar respuestas similares aprobadas
3. **Detector de Inconsistencias**: Alertas automáticas de posibles errores
4. **Sugerencias de Mejora**: Tips basados en rechazos anteriores

---

## 4. IMPLEMENTACIÓN POR FASES

### Fase 1: Interfaz de Validación (Semana 1)
- [ ] Nueva página de validación con vista lado a lado
- [ ] Rúbrica de evaluación con 5 criterios
- [ ] Editor de respuestas integrado
- [ ] Atajos de teclado para validación rápida

### Fase 2: Optimización de Modelos (Semana 2)
- [ ] Sistema de selección automática de modelo
- [ ] Caché por similitud semántica
- [ ] Dashboard de costos en tiempo real
- [ ] Alertas de presupuesto

### Fase 3: Mejoras de Usabilidad (Semana 3)
- [ ] Wizard de configuración inicial
- [ ] Guardado automático de progreso
- [ ] Exportación mejorada con formatos
- [ ] Historial de cambios

### Fase 4: Analytics y Mejora Continua (Semana 4)
- [ ] Dashboard de métricas de calidad
- [ ] Análisis de patrones de rechazo
- [ ] Recomendaciones automáticas
- [ ] A/B testing de prompts

---

## 5. MÉTRICAS DE ÉXITO

| KPI | Baseline | Target | Medición |
|-----|----------|--------|----------|
| Tiempo por validación | - | < 2 min | Timer en UI |
| Tasa de aprobación | - | > 75% | Automático |
| Costo por respuesta | - | < $0.002 | API tracking |
| Satisfacción validador | - | > 4.0/5 | Encuesta |
| Consistencia inter-validador | - | > 85% | Kappa score |

---

## 6. ARQUITECTURA TÉCNICA

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React)                         │
├─────────────────────────────────────────────────────────────────┤
│  Validación UI  │  Dashboard  │  Configuración  │  Resultados   │
└────────┬────────┴──────┬──────┴────────┬────────┴───────┬───────┘
         │               │               │                │
         └───────────────┴───────┬───────┴────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    FastAPI Backend      │
                    ├─────────────────────────┤
                    │  • RAG Pipeline         │
                    │  • Model Router         │
                    │  • Cache Manager        │
                    │  • Quality Analyzer     │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
    ┌────▼────┐            ┌─────▼─────┐          ┌─────▼─────┐
    │ MongoDB │            │ ChromaDB  │          │  Gemini   │
    │  State  │            │  Vectors  │          │   API     │
    └─────────┘            └───────────┘          └───────────┘
```

Este plan está listo para implementación. ¿Desea que proceda con la Fase 1 (Interfaz de Validación)?
