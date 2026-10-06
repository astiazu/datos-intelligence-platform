Auditoría de Arquitectura: generar_presentacion() con Gemini
1. Causa inmediata del fallo
El error 503 UNAVAILABLE de Gemini es transitorio por saturación del proveedor, no un bug de tu código. El retry con backoff mitiga parcialmente, pero:
4 lotes de 25 = 100 evidencias procesadas correctamente → el trabajo es válido.
Lote 5 falla tras agotar reintentos → el request HTTP completo retorna 500.
Consecuencia: se pierden las 100 evidencias ya clasificadas y el usuario debe reenviar todo el request, volviendo a consumir cuota de Gemini sobre trabajo ya hecho.
El problema real no es el 503 (inevitable con proveedores externos), sino que el sistema no tolera la interrupción.
2. Defectos arquitectónicos descubiertos
#
Defecto
Impacto
2.1
Acoplamiento síncrono request ↔ procesamiento largo
Un request HTTP espera ~132/25 × (latencia Gemini + backoff). Cualquier timeout de proxy (Nginx, Cloudflare, Render) mata el job.
2.2
Falta de idempotencia por lote
No hay forma de saber "el lote N ya fue procesado". Reintentar recalcula todo.
2.3
Sin persistencia parcial del progreso
Las 100 evidencias clasificadas viven solo en memoria del proceso. Si el worker muere, se pierden.
2.4
Tamaño de lote rígido (25)
No se adapta a la cuota disponible del modelo ni al contexto window.
2.5
Sin fallback de proveedor
Si Gemini está caído, no hay plan B.
2.6
Retry sin jitter ni presupuesto de tiempo
Backoff puro puede hacer thundering herd; sin timeout global, un lote puede colgar indefinidamente.
2.7
Clave de clasificación dispersa
Depende de escucha_id + ingesta_id + Marco, pero no hay un identificador estable del "job de presentación" que permita reanudar.
3. Solución mínima (cambios de bajo riesgo, sin tabla nueva)
Objetivo: que el mismo endpoint HTTP actual sobreviva al 503 sin perder trabajo, en ≤ 1 día de trabajo.
3.1. Persistencia parcial en campo existente
Agregar un campo JSON presentacion_progreso en la tabla de ingesta (o escucha) ya existente:
json

{
  "marco_id": "...",
  "lotes_completados": [0, 1, 2, 3],
  "lotes_fallidos": [],
  "resultados_parciales": {
    "lote_0": [...],
    "lote_1": [...]
  },
  "started_at": "...",
  "last_retry_at": "..."
}

3.2. Idempotencia por lote
Antes de llamar a Gemini, calcular:

lote_key = hash(escucha_id + ingesta_id + marco_id + indice_lote + contenido_ids_ordenados)

Si lote_key ya está en resultados_parciales, saltar la llamada.
3.3. Reanudación automática
Al iniciar generar_presentacion(), leer presentacion_progreso. Si existe y tiene lotes completados, continuar desde el siguiente. Si el job tiene > 24h sin last_retry_at, invalidar y recomenzar.
3.4. Reducir lote a 15 y aumentar reintentos
Lote: 25 → 15 (reduce probabilidad de 503 y mejora calidad del prompt).
Reintentos: 3 → 8 con backoff exponencial + jitter (2^n + random(0, 1s)).
Timeout global por lote: 120s.
3.5. Fallback silencioso de modelo
Si Gemini falla tras 4 reintentos consecutivos, el 5to intento usa GroqProvider con el mismo prompt. La clasificación es equivalente (mismo schema de salida). Registrar en metadata qué modelo resolvió cada lote para trazabilidad.
4. Solución robusta a escala
Para cuando el volumen crezca (múltiples ingestas concurrentes, marcos complejos, SLA de presentación).
4.1. Desacoplar con jobs asíncronos
Reemplazar el endpoint síncrono por:

POST /presentaciones          → 202 Accepted + job_id
GET  /presentaciones/{id}     → estado + resultado parcial
WS   /presentaciones/{id}/ws → streaming de avance (opcional)

Stack recomendado (orden de preferencia):
ARQ (Redis + asyncio, nativo FastAPI, liviano)
Celery (si ya tenés Redis/RabbitMQ)
PostgreSQL LISTEN/NOTIFY + worker propio (si no querés Redis)
4.2. Tabla de jobs (nueva, pero mínima)
sql

CREATE TABLE presentacion_jobs (
    id UUID PRIMARY KEY,
    escucha_id UUID NOT NULL,
    ingesta_id UUID NOT NULL,
    marco_id UUID NOT NULL,
    estado TEXT NOT NULL,           -- pending|running|completed|failed|cancelled
    total_lotes INT,
    lotes_completados INT DEFAULT 0,
    resultados JSONB,               -- {lote_idx: [...]}
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    error_log JSONB
);

Esta tabla no reemplaza nada existente; es un índice de progreso. Los resultados finales siguen yéndose a donde iban antes.
4.3. Idempotencia fuerte
job_id se deriva de hash(escucha_id + ingesta_id + marco_id + version_marco). Reenviar el mismo request reutiliza el job existente en lugar de duplicar trabajo.
4.4. Rate limiting adaptativo
Mantener un contador de 429/503 por proveedor en los últimos 5 minutos. Si supera umbral (ej. 3), pausar nuevos lotes de ese proveedor por N minutos y enrutar a fallback.
4.5. Multi-proveedor con consenso
Para lotes críticos (ej. evidencia con alta ambigüedad), clasificar con 2 proveedores y usar consenso. Para el resto, uno solo con fallback.
4.6. Observabilidad
Métricas: lotes_por_minuto, tasa_503_por_proveedor, tiempo_medio_lote, retries_por_job.
Alertas: si un job está running > 2x el tiempo esperado, notificar.
5. Cambios concretos propuestos (orden de ejecución)
Fase 1 — Estabilización (1-2 días, sin cambiar V4)
GeminiRelationProvider.clasificar_evidencias_contextuales()
Agregar jitter al backoff.
Agregar timeout por request (60s).
Capturar 503 y 429 explícitamente; otros errores no reintentar.
analisis_semantico_service.generar_presentacion()
Cambiar tamaño de lote: 25 → 15.
Antes de procesar cada lote, calcular lote_key y consultar presentacion_progreso. Si existe, saltar.
Después de cada lote exitoso, persistir en presentacion_progreso (campo JSON en tabla existente).
Al iniciar, leer progreso y continuar desde donde quedó.
Agregar timeout_global por job (ej. 30 min). Si se excede, devolver resultado parcial marcado como incompleto.
Fallback de proveedor
Si Gemini falla tras 4 reintentos, intentar con GroqRelationProvider (mismo schema de salida).
Registrar en cada resultado: {"modelo": "gemini-1.5-pro", "reintentos": 2}.
Endpoint
Si el job supera cierto tiempo, devolver 202 Accepted + job_id + endpoint de polling, en lugar de esperar.
Fase 2 — Robustez (1 semana)
Tabla presentacion_jobs con estado explícito.
Worker asíncrono (ARQ o Celery) que consume jobs y actualiza estado.
Endpoint GET /presentaciones/{id} con estado, progreso y resultado parcial.
Idempotencia por job_id derivado del hash de la clave de clasificación.
Rate limiter adaptativo por proveedor.
Métricas y alertas en el dashboard de operaciones.
Fase 3 — Escala (opcional, según demanda)
Consenso multi-proveedor para lotes de alta ambigüedad.
Cache de clasificaciones por hash(contenido + marco) para reutilizar entre ingestas similares.
Streaming SSE del avance para UX en tiempo real.
Principio rector
El trabajo válido nunca se descarta. Cada lote completado es un activo persistente. El sistema debe poder morir en cualquier punto y reanudar sin pérdida, sin recálculo y sin intervención manual.
Esto preserva la trazabilidad por contenido_id (cada resultado parcial mantiene sus IDs), respeta la dependencia escucha_id + ingesta_id + Marco (es la clave de idempotencia), y no toca el análisis semántico V4 existente — solo envuelve su invocación con tolerancia a fallos.