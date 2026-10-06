# Crítica Arquitectónica: SemanticConsolidator para DATOS

Tu diseño tiene una base conceptual sólida, pero contiene algunas tensiones internas y omisiones críticas que, si no se resuelven, harán que el sistema falle silenciosamente en corpus reales. A continuación, la crítica y la propuesta.

## I. Premisas que cuestiono

### 1. Las 7 categorías no son universales
Decís "no asumas que son 7 bloques de interfaz", pero las mantenés como contrato interno. El problema es más profundo: "posturas_expresadas" no existe en reseñas de productos. "Intenciones_comunicativas" es irrelevante en transcripciones médicas. 

**Alternativa:** Tres categorías universales mínimas:
- **Conceptos** (de qué se habla)
- **Entidades** (de quién se habla)
- **Atributos** (qué se dice de ellos: posturas, tonos, intenciones, problemas)

### 2. El LLM como juez único de relaciones es frágil
Pedirle al LLM que compare N hallazgos por pares produce **inconsistencia transitiva** (A≡B, B≡C, pero A≠C). Además, los LLMs son inconsistentes en tareas de comparación a gran escala.

**Alternativa:** Usar embeddings como filtro determinista + LLM solo para casos borderline.

### 3. "Normalización determinista" está sin definir
La mencionás pero no la especificás. Es la etapa más crítica y la más omitida. Si no hay una normalización robusta, el LLM trabajará sobre ruido.

### 4. La complejidad O(N²) es un problema real no resuelto
Con 500 hallazgos parciales, tenés 124.750 comparaciones por pares. Con 2000 hallazgos, son ~2 millones. Ningún LLM resuelve eso en tiempo razonable ni con consistencia.

---

## II. Arquitectura propuesta: Pipeline de 6 etapas

```text
EVIDENCIA ORIGINAL (inmutable, solo lectura)
         │
         ▼
┌────────────────────────────────────────────┐
│ ETAPA 1: NORMALIZACIÓN DETERMINISTA        │
│ - Unicode NFC, lowercase, puntuación       │
│ - Lematización (opcional, configurable)    │
│ - Hash de contenido para deduplicación     │
└────────────────────────────────────────────
         │
         ▼
┌────────────────────────────────────────────┐
│ ETAPA 2: EMBEDDING + CLUSTERING SEMÁNTICO  │
│ - Vectorizar cada hallazgo                 │
│ - Clustering (HDBSCAN o similar)           │
│ - Reduce O(N²) a O(N·k) comparaciones      │
└────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────┐
│ ETAPA 3: DETECCIÓN DE CANDIDATOS           │
│ - Dentro de cada cluster, pares candidatos │
│ - Score de similitud por embedding          │
│ - Umbrales: alto/medio/bajo                │
────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────┐
│ ETAPA 4: RESOLUCIÓN SEMÁNTICA (LLM)        │
│ - Alto score (>0.85): resolver directo     │
│ - Medio (0.6-0.85): consultar evidencia    │
│ - Bajo (<0.6): INCIERTO, no fusionar       │
│ - Salida: grafo de relaciones tipadas      │
└────────────────────────────────────────────┘
         │
         ▼
────────────────────────────────────────────┐
│ ETAPA 5: CONSOLIDACIÓN DETERMINISTA        │
│ - Fusión solo de EQUIVALENTES              │
│ - Unión de evidence_ids (deduplicando)     │
│ - Recálculo de frecuencias y proporciones  │
│ - Asignación a familias conceptuales       │
────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────┐
│ ETAPA 6: SERIALIZACIÓN + TRAZABILIDAD      │
│ - JSON con grafo completo                  │
│ - Cada nodo con evidence_ids[]             │
│ - Hash de integridad                       │
└────────────────────────────────────────────┘

III. Respuestas a los 20 puntos
1. Arquitectura general
Grafo dirigido etiquetado con tres tipos de nodos:
Hallazgos consolidados (conceptos, entidades, atributos)
Familias conceptuales (agrupaciones jerárquicas)
Evidencias (referencias, no copias)
Edges tipadas: EQUIVALENTE_A, ES_SUBCONCEPTO_DE, RELACIONADO_CON, PERTENECE_A_FAMILIA, SE_MENCIONA_EN.
2. Etapas exactas del pipeline
Las 6 etapas de arriba. Cada etapa tiene entrada/salida bien definida y es reemplazable independientemente.
3. Decisiones deterministas
Normalización de texto.
Deduplicación por contenido_id.
Cálculo de frecuencias, porcentajes, proporciones.
Asignación de IDs únicos (UUID v4).
Ordenamiento (por frecuencia descendente, luego alfabético).
Umbrales de similitud (configurables, no hardcodeados).
Clustering (algoritmo determinista con seed fija).
4. Decisiones que requieren razonamiento semántico
Clasificación de relación entre candidatos (EQUIVALENTE/SUBCONCEPTO/RELACIONADO/INCIERTO).
Generación de etiqueta consolidada (cuando se fusionan equivalentes).
Detección de identidad de entidades (cuando hay ambigüedad).
Asignación a familias conceptuales (cuando no es trivial).
5. Cuándo consultar evidencia original
Regla: Solo cuando el score de similitud está en zona gris (0.6-0.85) Y la decisión afecta una fusión (EQUIVALENTE).
Cómo: No recuperar todo el corpus. Recuperar solo los contenido_id asociados a los dos hallazgos en disputa, más 2-3 hallazgos vecinos del cluster para contexto.
6. Cómo detectar ambigüedad
Tres señales combinadas:
Score de similitud de embeddings en zona gris.
Discrepancia entre etiqueta y descripción del hallazgo.
Entidades co-ocurrentes diferentes en las evidencias asociadas.
Si 2 de 3 señales están presentes → ambigüedad → consultar evidencia.
7. Cómo resolver equivalencias sin aliases
No generar aliases. En su lugar:
Cada hallazgo consolidado tiene una etiqueta canónica (generada por LLM a partir de las etiquetas fusionadas).
Las etiquetas originales se conservan como variantes[] con trazabilidad.
La equivalencia se establece por decisión del LLM + validación por embedding, no por matching de strings.
8. Representación de relaciones
{
  "id": "concepto_abc123",
  "label": "problemas de atención al cliente",
  "category": "atributo.problema",
  "relation_type": "EQUIVALENTE",
  "related_to": ["concepto_def456"],
  "evidence_ids": ["ev_1", "ev_2", "ev_3"],
  "frequency": 47,
  "proportion": 0.23,
  "confidence": 0.92,
  "variants": ["mala atención", "demoras en atención"],
  "family_id": "familia_xyz"
}

9. Familias conceptuales sin destruir conceptos
Las familias son nodos hiperedge en el grafo, no contenedores. Un concepto puede pertenecer a múltiples familias. Los conceptos originales se conservan íntegros. La familia es una capa de organización adicional.
10. Tratamiento de entidades
Módulo separado (EntityResolver) porque las entidades tienen lógica distinta:
Son identificadores rígidos (Kripke).
Usar: similitud de embeddings + reglas heurísticas + LLM como juez.
Regla crítica: Si dos entidades aparecen juntas en una misma evidencia ("Juan y María"), NUNCA fusionar, aunque sean similares.
11. Cómo evitar fusiones incorrectas
Umbral conservador: Solo fusionar si score > 0.85 Y LLM confirma EQUIVALENTE.
Validación cruzada: Si A≡B y B≡C, verificar A≡C explícitamente.
Evidencia contradictoria: Si una evidencia menciona A y B como distintos, no fusionar.
Principio: Ante duda, no fusionar.
12. Recálculo matemático
def recalcular(hallazgos_fusionados):
    evidence_ids = set()
    for h in hallazgos_fusionados:
        evidence_ids.update(h.evidence_ids)
    
    frecuencia = len(evidence_ids)  # No suma, une
    proporcion = frecuencia / total_evidencias_del_corpus
    return frecuencia, proporcion

Nunca sumar frecuencias de hallazgos fusionados (contarías evidencias duplicadas dos veces).
13. Trazabilidad
Cada nodo consolidado tiene evidence_ids[] completo. Cada edge tiene decision_log con: Score de similitud, Decisión del LLM, Evidencia consultada, Timestamp y versión del modelo.
14. Independencia del proveedor LLM
Patrón Strategy:
class LLMProvider(ABC): ...
class GeminiProvider(LLMProvider): ...
class GroqProvider(LLMProvider): ...
class LocalProvider(LLMProvider): ...

El consolidator solo conoce la interfaz. El provider se inyecta por configuración.
15. Estructura JSON interna
{
  "version": "1.0",
  "corpus_hash": "sha256:...",
  "generated_at": "2026-08-03T...",
  "provider": "gemini-1.5-pro",
  "total_evidence": 1247,
  "concepts": [...],
  "entities": [...],
  "attributes": [...],
  "families": [...],
  "relations": [{"from": "c1", "to": "c2", "type": "EQUIVALENTE", "confidence": 0.92}],
  "decision_log": [...]
}
16. Funcionamiento con corpus distintos sin tocar código
Categorías dinámicas: El LLM asigna categorías, no están hardcodeadas.
Prompts genéricos: No mencionan dominios específicos.
Umbrales configurables: Por archivo de config, no en código.
Providers intercambiables: Por inyección de dependencia.
17. Principales modos de fallo
Inconsistencia transitiva del LLM.
Sesgo de orden: El LLM decide distinto según el orden de los inputs.
Alucinación de relaciones: Inventa SUBCONCEPTO donde no hay.
Fragmentación excesiva: No fusiona equivalentes obvios.
Pérdida de matices: Fusiona lo que no debe.
Escalabilidad: O(N²) en corpus grandes.
18. Pruebas automáticas y corpus de control
Corpus de control (5 dominios): Política, Reseñas de productos, Salud, Educación, Reclamos municipales.
Métricas: Pureza de clusters, Cobertura, Consistencia de recálculo, Test de universalidad (dominio #6 no visto).
19. Simplificaciones que propongo
Reducir 7 categorías a 3 (Conceptos, Entidades, Atributos).
Familias conceptuales implícitas: Inferidas del grafo, no declaradas explícitamente.
Consulta de evidencia lazy: Solo cuando el usuario profundiza, no durante consolidación.
20. Premisa incorrecta que identifico
Tu premisa: "El LLM puede decidir relaciones semánticas de forma confiable."
Mi crítica: Los LLMs son inconsistentes en tareas de comparación por pares a gran escala. La varianza intra-modelo es del 10-15%.
Alternativa: Embeddings como filtro primario (determinista) + LLM solo como juez de desempate en zona gris + Self-consistency (3 intentos). Si no converge → INCIERTO.
IV. Condición de éxito revisada
Tu condición: "Dado un corpus nuevo, DATOS puede producir una estructura semántica coherente sin agregar aliases, nombres, palabras clave ni reglas específicas."
La comparto, pero agregaría: "...y el resultado debe ser reproducible (mismo corpus → mismo grafo, salvo variación mínima del LLM) y auditable (cada decisión trazable a evidencia y prompt)."
La reproducibilidad es lo que diferencia un sistema de análisis de un generador de texto bonito.