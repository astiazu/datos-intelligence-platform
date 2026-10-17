# DATOS CONSULTORA — MASTER INDEX

> Índice maestro operativo de DATOS Intelligence Platform. Actualizar al cerrar cada paso importante.

## 1. Estado general

- Backend v1: **CERRADO / FROZEN** (salvo correcciones de bugs).
- Frontend v1: **EN DESARROLLO**.
- Módulo Escucha: **EN DESARROLLO**.
- Base de datos: PostgreSQL 16.
- Backend: FastAPI + Services + Repositories + SQLAlchemy + Alembic.
- Frontend: React + Vite + TypeScript.

## 2. Arquitectura base

```text
React
  ↓
FastAPI REST
  ↓
Services / reglas de negocio
  ↓
Repositories
  ↓
SQLAlchemy
  ↓
PostgreSQL
```

## 3. Núcleo conceptual DATOS

```text
ESCUCHAR → DETECTAR → INTERPRETAR → PREGUNTAR → MEDIR → ANTICIPAR
```

DATOS es una plataforma de inteligencia y escucha permanente. La encuesta es uno de sus instrumentos, no el producto completo.

## 4. Modelo funcional v1 existente

```text
Cliente
  └── Proyecto
       └── Investigación
            ├── Universo
            ├── Muestra
            ├── Encuesta
            │    ├── Secciones
            │    ├── Preguntas
            │    └── Opciones
            ├── Campaña
            ├── Participación
            ├── Respuesta
            └── Analytics / Resultados
```

Investigación continúa dependiendo de Proyecto. El nuevo módulo Escucha no modifica esa jerarquía.

## 5. Módulo Escucha — arquitectura aprobada

```text
Cliente
  └── Fuente
       ├── ActorFuente
       └── ContextoFuente
            ├── Ingesta
            │    └── Contenido
            └── InvestigaciónContexto
                 └── Investigación
```

Escucha pertenece al Cliente y puede existir sin una Investigación. Una Investigación puede posteriormente vincular uno o varios Contextos de escucha.

## 6. Conceptos aprobados

### Fuente
Origen estable de la escucha. Ejemplos: una página de Facebook, cuenta de Instagram, grupo autorizado de WhatsApp, canal de Telegram, Panel DATOS o fuente propia del cliente.

### ContextoFuente
Situación concreta en la que se produjo el contenido: publicación, hilo, conversación, post, consulta, etc. Conserva el contexto necesario para interpretar posteriormente los datos.

### Ingesta
Evento mediante el cual un Contexto entra en DATOS. Conserva método, fecha de captura, archivo/origen, parser, trazabilidad y estado de completitud.

### Contenido
Unidad atómica obtenida de una ingesta: comentario, respuesta, mensaje u otro evento normalizado. Conserva siempre el dato original.

### ActorFuente
Identidad observada dentro de una Fuente. Permite análisis longitudinal sin afirmar automáticamente identidad real.

### InvestigacionContexto
Relación N:M entre Investigación y ContextoFuente. Permite reutilizar evidencia sin duplicar contenidos.

## 7. Separaciones conceptuales obligatorias

- **Fuente ≠ Contexto.**
- **Canal ≠ Instrumento.**
- **Ingesta ≠ Fuente.**
- **Contenido original ≠ Análisis semántico.**
- **ActorFuente ≠ Contacto.**
- Un perfil/nombre visible no se vincula automáticamente con una persona de la base de contactos.
- Una Encuesta DATOS puede distribuirse por distintos canales manteniendo el mismo instrumento.
- Escucha espontánea y medición estructurada deben conservar su diferencia metodológica.
- Disponibilidad de datos no implica representatividad.

## 8. Modelo persistente mínimo aprobado para Escucha

### fuentes
- id UUID PK
- cliente_id UUID FK clientes.id
- nombre
- tipo
- canal
- descripcion NULL
- configuracion JSONB NULL
- activo
- creado_en
- actualizado_en

### contextos_fuente
- id UUID PK
- fuente_id UUID FK fuentes.id
- tipo
- titulo NULL
- descripcion NULL
- contenido_original NULL
- url_origen NULL
- id_externo NULL
- fecha_origen NULL
- metadata_original JSONB NULL
- activo
- creado_en
- actualizado_en

### actores_fuente
- id UUID PK
- fuente_id UUID FK fuentes.id
- id_externo NULL
- nombre_visible NULL
- clave_normalizada NULL
- metadata_original JSONB NULL
- primera_aparicion NULL
- ultima_aparicion NULL
- activo
- creado_en
- actualizado_en

### ingestas
- id UUID PK
- contexto_id UUID FK contextos_fuente.id
- metodo
- fecha_captura
- archivo_nombre NULL
- archivo_hash NULL
- archivo_referencia NULL
- parser NULL
- parser_version NULL
- estado
- extraccion_archivo
- completitud_fuente
- cantidad_registros
- metadata_ingesta JSONB NULL
- creado_en

### contenidos
- id UUID PK
- ingesta_id UUID FK ingestas.id
- contexto_id UUID FK contextos_fuente.id
- actor_fuente_id UUID FK actores_fuente.id NULL
- contenido_padre_id UUID FK contenidos.id NULL
- id_externo NULL
- tipo
- autor_visible_original NULL
- responde_a_visible NULL
- texto_original NULL
- fecha_origen NULL
- fecha_visible_original NULL
- interacciones JSONB NULL
- editado
- truncado
- confianza_extraccion
- metadata_original JSONB NULL
- creado_en

### investigacion_contextos
- investigacion_id UUID FK investigaciones.id
- contexto_id UUID FK contextos_fuente.id
- rol NULL
- notas NULL
- creado_en
- PK (investigacion_id, contexto_id)

## 9. Principios de trazabilidad

- Conservar el archivo/origen bruto cuando sea posible.
- El contenido original no debe ser sobrescrito por interpretaciones posteriores.
- El análisis semántico será una capa separada y versionable/recalculable.
- Conservar autor visible original aunque exista ActorFuente normalizado.
- Conservar timestamps/textos relativos originales; derivaciones posteriores deben indicar confianza.
- Conservar URL/origen, fecha de captura, hash del archivo y versión del parser.
- Procesar completamente un archivo no implica que la fuente original estuviera completa.

## 10. Privacidad e identidad

- Los autores de redes no se convierten automáticamente en Contactos DATOS.
- Los nombres visibles sirven como evidencia de fuente, no como identidad verificada.
- Futuras vinculaciones ActorFuente ↔ Contacto deberán ser explícitas y justificadas.
- Datos personales brutos deben quedar restringidos; analytics debe privilegiar agregación/pseudonimización.
- Grupos/chats sólo se incorporan con autorización/consentimiento legítimos y respetando las condiciones del canal.

## 11. Caso real de validación — Facebook PDF

Fuente observada: Facebook / Radio Argentina Mina Clavero 99.7 FM.

Método de captura: impresión manual a PDF de contenido visible.

Archivo de prueba: `pagunaPdf.pdf`.

Resultados de normalización actual:
- 27 páginas procesadas.
- 326 registros normalizados.
- 286 autores visibles distintos.
- 20 respuestas/hilos detectados.
- 13 contenidos marcados como truncados.

Estado metodológico:
- Extracción del archivo: COMPLETA.
- Completitud respecto de Facebook: DESCONOCIDA / NO VERIFICADA.
- La participación observada en redes es escucha espontánea/autoseleccionada y no se presume representativa de una población.

## 12. Decisiones de arquitectura

### D-001 — Escucha depende de Cliente, no de Investigación
**Estado:** CERRADA.

Motivo: la escucha puede existir antes de que se defina una investigación y puede originarla posteriormente.

### D-002 — Fuente y Contexto son entidades distintas
**Estado:** CERRADA.

Motivo: una misma fuente genera múltiples publicaciones, conversaciones o situaciones a lo largo del tiempo.

### D-003 — ActorFuente separado de Contacto
**Estado:** CERRADA.

Motivo: una identidad observada en una red/canal no equivale a una identidad personal verificada dentro de la base DATOS.

### D-004 — Contenido original separado del análisis semántico
**Estado:** CERRADA.

Motivo: preservar evidencia, auditoría y capacidad de reprocesar con nuevos modelos/reglas.

### D-005 — Contexto e Investigación se relacionan N:M
**Estado:** CERRADA.

Motivo: una investigación puede usar varios contextos y un contexto puede reutilizarse sin duplicar sus contenidos.

### D-006 — Ingesta conserva trazabilidad independiente
**Estado:** CERRADA.

Motivo: el mismo contexto puede ser capturado más de una vez y mediante métodos diferentes (PDF, API, webhook, CSV, etc.).

### D-007 — Completitud de archivo y completitud de fuente son diferentes
**Estado:** CERRADA.

Motivo: procesar todas las páginas de un PDF no demuestra que la plataforma de origen hubiera mostrado todos sus contenidos.

### D-008 — Cada captura de un Contexto genera una nueva Ingesta
**Estado:** CERRADA.

Motivo: las ingestas son evidencia temporal e inmutable de una captura. Una captura posterior del mismo Contexto no sobrescribe la anterior; permitirá comparar snapshots sin sobrescribir historia.

### D-009 — El método de adquisición es intercambiable respecto del modelo normalizado
**Estado:** CERRADA.

Motivo: PDF, API, webhook, CSV/XLSX, carga manual u otras integraciones son mecanismos de Ingesta. Una vez normalizado el contenido, alimentan el mismo modelo de Escucha. El acceso por URL/API dependerá de permisos y accesibilidad legítima, sin mecanismos de bypass.

### D-010 — Igualdad visible no equivale a identidad de observación
**Estado:** CERRADA.

Motivo: autor + texto + fecha visible pueden coincidir en observaciones distintas. DATOS no las colapsa automáticamente. Si la fuente no aporta un `id_externo` verificable, la Ingesta conserva identidad técnica de captura; el importador actual usa `metadata_original.registro_importacion`. Los IDs externos sólo se almacenan cuando provienen realmente de la fuente.

### D-011 — Un único dashboard final por Cliente con procedencia metodológica explícita
**Estado:** CERRADA.

Motivo: DATOS debe presentar una visión integrada de inteligencia para cada Cliente aunque la evidencia provenga de encuestas DATOS, Facebook, Instagram, WhatsApp u otras fuentes. La integración visual no elimina las diferencias metodológicas: cada indicador o resultado debe conservar fuente, contexto, instrumento/método, período, volumen y condición de representatividad. Un comentario social no se transforma en encuestado ni en medición poblacional.

### D-012 — El nombre del archivo es informativo; la evidencia se identifica por Ingesta, Contexto y hash
**Estado:** CERRADA.

Motivo: cambiar el nombre de un archivo no crea evidencia nueva. El control de repetición usa `contexto_id + archivo_hash`. Una captura legítimamente nueva genera una nueva Ingesta y no sobrescribe evidencia histórica. El original se preserva en almacenamiento controlado asociado a Cliente → Contexto → Ingesta.

## 13. Progreso del módulo Escucha

- PASO 1 — Identificar campos recuperables: **CERRADO**.
- PASO 2 — Normalización sobre caso real: **CERRADO**.
- PASO 3 — Arquitectura conceptual: **CERRADO**.
- PASO 4 — Modelo persistente conceptual: **CERRADO**.
- PASO 5 — Implementación backend y persistencia: **CERRADO**.
- PASO 6 — Primera ingesta real: **CERRADO**.
- PASO 7 — API / exposición operativa de Escucha: **EN DESARROLLO — 7.1 a 7.6 CERRADOS / VALIDADOS**.

## 14. Paso actual

### PASO 5 — IMPLEMENTACIÓN BACKEND
**Estado: CERRADO**

Implementado:
- 5.1 `Fuente`: enums, modelo y relación `Cliente.fuentes ↔ Fuente.cliente`.
- 5.2 `ContextoFuente`: enum, modelo, relación con Fuente y `contenido_original` como evidencia.
- 5.3 `ActorFuente`: modelo y relación con Fuente; separado de Contacto.
- 5.4 `Ingesta`: enums, modelo, trazabilidad y `metadata_ingesta`.
- 5.5 `Contenido`: enums, modelo, relaciones con Ingesta/Contexto/Actor y jerarquía padre-respuestas.
- 5.6 `InvestigacionContexto`: enum, modelo N:M explícito y PK compuesta.

Validaciones:
- imports y columnas: OK
- `configure_mappers()`: OK
- 6 tablas registradas en `Base.metadata`: OK
- `app/models/__init__.py`: actualizado
- `alembic/env.py`: verificado con `target_metadata = Base.metadata`
- autogenerate: limpio, sin cambios inesperados del backend v1
- `alembic upgrade head`: OK
- tablas verificadas directamente en PostgreSQL: OK
- resultado general: **0 rojos**

Migración:
- revisión anterior: `6c99dc1cd26e`
- revisión Escucha: `cc1eb57eda27`
- mensaje: `add escucha source ingestion models`
- estado: `cc1eb57eda27 (head)`

Tablas creadas:
```text
fuentes
actores_fuente
contextos_fuente
ingestas
investigacion_contextos
contenidos
```

Incidencias resueltas:
- `metadata` es reservado en SQLAlchemy Declarative; se renombró a `metadata_ingesta`.
- `ingestas` pertenece a `ContextoFuente`, no a `Fuente`; quedó `ContextoFuente.ingestas ↔ Ingesta.contexto`.

### PASO 6 — PRIMERA INGESTA REAL
**Estado: CERRADO**

Caso validado:

```text
pagunaPdf.pdf
      ↓
Fuente / ContextoFuente / Ingesta PDF_MANUAL
      ↓
FuenteParser
      ↓
ImportadorFuenteService
      ↓
ActorFuente + Contenido
      ↓
PostgreSQL
```

Implementado y validado:
- 6.1 Fuente real persistida y recuperable.
- 6.2 ContextoFuente real persistido con trazabilidad de publicación.
- 6.3 Ingesta real persistida con captura, hash, parser, estados y completitud.
- 6.4 ActorFuente con normalización y reutilización por clave.
- 6.5 Contenido con lectura end-to-end Fuente → Contexto → Ingesta → Actor → Contenido.
- 6.6 FuenteParser genérico con primera implementación PDF_MANUAL / Facebook.
- 6.6C ImportadorFuenteService con validación, dry-run, transacción, rollback e idempotencia.

Resultado real final:
- 27 páginas procesadas.
- 326 registros normalizados.
- 286 actores visibles únicos.
- 326 contenidos persistidos.
- 20 respuestas detectadas.
- 13 contenidos truncados.
- 10 contenidos editados.
- 1 contenido sin texto observado, conservado con confianza BAJA.
- extracción del archivo: COMPLETA.
- completitud de la fuente: NO_VERIFICADA.
- segunda ejecución de la misma Ingesta: 0 creados, 326 omitidos, 326 finales.
- rollback controlado validado.
- código final: 0 rojos / 0 amarillos.

Hallazgos:
- `flush()` permite obtener UUIDs dentro de una transacción sin commits parciales.
- La importación confirma una sola transacción; ante error corresponde rollback.
- El PDF no aporta ID verificable de Facebook por comentario; no se fabrica `id_externo`.
- `responde_a_visible` conserva evidencia, pero no se crea `contenido_padre_id` sólo por nombre.
- Las interacciones visibles se preservan como dato crudo sin semántica inferida.
- Dos observaciones distintas pueden compartir autor, texto y fecha visible; no deben colapsarse.
- `metadata_original.registro_importacion` identifica la posición técnica dentro de esta Ingesta y permite reprocesamiento idempotente.
- El caso real confirmó dos observaciones consecutivas distintas (250 y 251) con valores visibles idénticos; ambas se preservan.

### PASO 7 — API / EXPOSICIÓN OPERATIVA DE ESCUCHA
**Estado: EN DESARROLLO — 7.1 a 7.6 CERRADOS / VALIDADOS**

Objetivo:
- exponer Escucha mediante la arquitectura REST existente;
- mantener API → Service → Repository → SQLAlchemy → PostgreSQL;
- consultar Fuente, Contexto, Ingesta, Contenido y ActorFuente con aislamiento por Cliente;
- cargar archivos mediante API y ejecutar automáticamente parser + importador;
- no incorporar todavía análisis semántico.

Implementado y validado:
- 7.1 API Fuente: CRUD operativo controlado por tenant; lectura real validada.
- 7.2 API ContextoFuente: endpoints por Fuente y por ID; escritura restringida y acceso derivado desde la Fuente real.
- 7.3 API Ingesta: consulta, creación y actualización con trazabilidad y control de duplicado por `contexto_id + archivo_hash`.
- 7.4 API Contenido: lectura por Ingesta y por ID; deliberadamente sin edición manual de evidencia.
- 7.5 API ActorFuente: lectura por Fuente y por ID; creación/reutilización bajo control del importador.
- 7.6 Upload/orquestación de archivo PDF: **CERRADO / VALIDADO**.

Flujo 7.6 validado:

```text
Upload PDF
   ↓
SHA-256
   ↓
Contexto → Fuente → Cliente
   ↓
Ingesta PENDIENTE
   ↓
preservación del original
   ↓
PROCESANDO
   ↓
FuenteParser
   ↓
ImportadorFuenteService
   ↓
ActorFuente + Contenido
   ↓
COMPLETADA / COMPLETADA_CON_ADVERTENCIAS / FALLIDA
```

Resultado real del endpoint de upload:
- HTTP 200.
- nueva Ingesta: `83704136-d4bb-45b7-96cd-6fe7626329eb`.
- 27 páginas procesadas.
- 326 registros recibidos.
- 286 actores reutilizados.
- 0 actores creados.
- 326 contenidos creados.
- 0 contenidos omitidos.
- 0 advertencias.
- 0 errores.
- transacción confirmada.
- 326 contenidos finales en la nueva Ingesta.
- repetición del mismo archivo dentro del mismo Contexto: HTTP 409, sin crear una Ingesta duplicada.

Blindajes validados:
- el nombre del archivo no define identidad;
- el SHA-256 detecta repetición del mismo archivo dentro del mismo Contexto;
- el archivo original se preserva bajo almacenamiento controlado por Cliente → Contexto → Ingesta;
- una Ingesta se persiste antes del procesamiento pesado y puede conservar estado FALLIDA ante errores posteriores;
- el dry-run y la importación real usan `metadata_original.registro_importacion` como identidad técnica de captura cuando no existe ID externo verificable;
- no se colapsan observaciones distintas sólo por compartir autor + texto + fecha visible.

## 15. Regla de implementación

```text
UN MODELO POR VEZ
      ↓
Código
      ↓
Importación
      ↓
python -c
      ↓
SQLAlchemy / mappers
      ↓
0 errores
      ↓
Siguiente modelo
```

El bloque persistente mínimo de Escucha ya fue implementado modelo por modelo. Mantener la misma regla incremental para servicios, repositorios, schemas, endpoints, importadores y futuras capas semánticas.

## 16. Próximas capas — NO IMPLEMENTAR AÚN

Reservadas para etapas posteriores:
- análisis semántico
- temas/subtemas
- entidades
- intención
- reclamos/sugerencias/necesidades
- posición
- urgencia/severidad
- señales
- tendencias
- recurrencia
- prioridad
- embeddings/memoria histórica
- alertas
- DATOS Copilot

---

**Última actualización:** 19/09/2026 — Paso 7.1 a 7.6 cerrados y validados / API Escucha operativa / upload PDF end-to-end con preservación, SHA-256, parser, importador e idempotencia HTTP 409.


---

> **Actualización documental 2026-10-12:** base recuperada de backup del 10/10/2026; se incorpora la adenda validada del 11/10 y el avance informado en la conversación del 12/10. No es una lectura del árbol local actual de VSCode. Reconciliar contra cambios locales posteriores antes de reemplazar archivos.

## ADENDA OPERATIVA — 12/10/2026 — P4.8.9, adquisición Instagram y contrato semántico

**P4.8.9 ABIERTO.** Conservar el checkpoint del 11/10/2026 adjunto y sus métricas históricas, sin sustituirlo. Esta adenda distingue pruebas confirmadas de código editado sin ejecución confirmada.

### Evidencia y adquisición
- Instagram MHTML `Instagram(1).mhtml`, publicación `https://www.instagram.com/p/DFJkmsvPNdy/`, 22/01/2025, cuenta `martinmiguelporretti`: **10 comentarios reales extraídos**, cobertura `PARCIAL_NO_VERIFICADA`. Referencia a **69 comentarios de Facebook** encontrada en captura Instagram fue aislada como referencia externa NO VERIFICADA; no contarlos como comentarios de Instagram. Prueba confirmada: `INSTAGRAM: 10 EVIDENCIAS CONSERVADAS`, `REFERENCIA EXTERNA FACEBOOK: SEPARADA`, `MÉTRICAS SIN MEZCLAR: OK`.
- `app/adquisicion_social/adaptador_primer_corte.py`: `preparar_corte_multifuente(ResultadoAdquisicion, ejecucion_id, observacion_id, identidad, marco_congelado, fecha_captura)` genera `EntradaSemantica` y metadata con UUID5 diferenciados por plataforma, conserva `fecha_hora_original` cuando existe; el antiguo `preparar_primer_corte()` de Facebook se conserva. Prueba confirmada: 10 comentarios preparados, IDs únicos, fechas conservadas, marco e identidad incorporados.
- `ejecutar_primer_analisis.py`: opción `--plataforma {FACEBOOK,INSTAGRAM}` (por defecto FACEBOOK) y `--permitir-historico`; confirmado **solamente** `--help`, NO ejecución semántica Instagram end-to-end.
- API `app/api/routes/capturas_sociales_observacion.py` aún rechaza `plataforma != FACEBOOK`; `app/services/capturas_sociales_service.py` aún presupone Facebook para validación, enriquecimiento y procesamiento. React envía `plataforma=FACEBOOK`. No anunciar Instagram integrado en UI/API.
- `cerrar_primer_informe.py` sigue específico de Facebook y realiza **segunda llamada Gemini** para clasificación; objetivo es eliminar la duplicación de inferencia sin romper informes previos. No ejecutar Gemini hasta cerrar flujo y validaciones.

### Contrato individual Observatorio: VALIDADO por usuario
- Nuevo `app/schemas/clasificacion_observatorio.py` (código compartido y prueba de PowerShell confirmada): `ClasificacionEvidenciaObservatorio` con `contenido_id`, `valoracion_dirigida`, `destinatario`, `fundamento_valoracion`, `tono_general`, `fundamento_tono`, `recursos_expresivos`, `posturas_comunicativas`, `fundamento_interpretativo`; `ClasificacionObservatorio` y `validar_cobertura_clasificacion`.
- Valoraciones y tonos: POSITIVO/NEGATIVO/NEUTRO/MIXTO/INDETERMINABLE; recursos: IRONIA/SARCASMO/HUMOR/BURLA/CINISMO/NINGUNO_IDENTIFICABLE; posturas: CRITICA/ELOGIO/RECLAMO/APOYO_EXPLICITO/RECHAZO_EXPLICITO/PREGUNTA/DESCRIPCION/OTRA.
- Prueba del usuario: `COBERTURA COMPLETA: OK`, `RECURSOS DUPLICADOS: OK`, `RECURSOS CONTRADICTORIOS: OK`, `IRONIA SIN FUNDAMENTO: OK`, `POSTURAS DUPLICADAS: OK`, `IDENTIFICADORES DUPLICADOS: OK`, `COBERTURA INCOMPLETA: OK`, `CONTRATO DE CLASIFICACION: OK`. Prueba estructural, **no** precisión semántica de Gemini.
- Reglas: recursos y posturas sin duplicados; NINGUNO_IDENTIFICABLE incompatible con otro recurso; recurso expresivo detectado exige fundamento; IDs únicos y cobertura exhaustiva. `INDETERMINABLE != NEUTRO`. Crítica es postura, no sarcasmo. No inferir apoyo por reacciones/emoji.

### `gemini_backend.py`: PARCHE EN CURSO, NO VALIDADO EN TERMINAL
- Archivo íntegro compartido por usuario en `Markdown pegado(20261012-181954).md`; la versión editada incorpora imports del contrato Observatorio, `InterpretacionObservatorioLLM(InterpretacionLLM)` con `clasificaciones` obligatorias, `analizar_observatorio()` y `analizar()` como fachada compatible, `_analizar_interno(entrada, clasificar_individual)` y una única llamada `generate_content` con `response_schema` condicional, validación de cobertura, instrucciones expresivas y fechas de evidencias.
- **ERROR DETECTADO:** `_analizar_interno()` declara devolver `tuple[ResultadoSemanticoV1, ClasificacionObservatorio | None]`, pero en el archivo compartido termina con `return ResultadoSemanticoV1(...)` y no devuelve la tupla. Último parche INDICADO, pero **usuario no confirmó aplicarlo ni probarlo**: reemplazar `return ResultadoSemanticoV1(` por `resultado_semantico = ResultadoSemanticoV1(`, y antes de `def _convertir_hallazgos` agregar `return resultado_semantico, clasificacion` con indentación de método.
- **No mezclar diseños:** NO añadir `clasificaciones_individuales` a `InterpretacionLLM`; la versión vigente de trabajo usa subclase `InterpretacionObservatorioLLM` y atributo `clasificaciones`. `ResultadoSemanticoV1` debe seguir intacto.
- Próxima prueba: `python -m py_compile app/services/semantic/gemini_backend.py` tras confirmar parche; luego prueba simulada de ambos métodos sin Gemini, verificar modo Observatorio, salida de tupla y cobertura, antes de consumo API real.
- **Observación para revisión posterior:** `_convertir_hallazgos()` descarta silenciosamente referencias a IDs inexistentes; considerar registro/auditoría, sin mezclar con parche mínimo.

### Límites y continuidad
- O1 septiembre–octubre 2026: publicaciones Facebook 2023 e Instagram 2025 son HISTÓRICAS y NO deben incorporarse como puntos de O1. Curva de posicionamiento necesita observaciones fechadas válidas y cobertura comprobable, no sólo métricas de interacción.
- Mantener separación entre fecha de publicación, fecha de captura y fecha de ingreso DATOS, snapshots/reingestas sin doble conteo, procedencia, cobertura y Marco congelado.
- P4.8.6.4 revalidación temporal auditable de O4 permanece pospuesta a pedido del usuario.
- No reconstruir archivos desde una respuesta borrada ni repetir pruebas superadas. Trabajo incremental VSCode: parche exacto, prueba mínima y siguiente paso; no `npm run build` por cada cambio.


---

## ADENDA 9.8 — 14/10/2026 — Continuidad P4.8.9

**Estado: P4.8.9 ABIERTO.** Fuente detallada: `docs/STATE.md` y `docs/CHECKPOINTS.md` del checkpoint 9.8.

- Informe React Mina Clavero: V2 vinculada y visible en PDF `frontend(5).pdf` (5 páginas). Publicación: 149 reacciones, 337 comentarios Facebook, 29 compartidos. Intervenciones: 163 comentarios/157 respuestas, 503/107 reacciones, 610 total; 136 con contador y 184 sin contador. Histórico `metricas_interaccion.json` conservado; `metricas_interaccion_v2.json` nuevo.
- Corpus piloto: 320 recuperadas, 303 analizables, 17 sin texto; destinatario exacto «Mina Clavero» n=19 (14 negativos, 2 mixtos, 2 positivos, 1 indeterminable); tono general NO equivalente a valoración del destino.
- Piloto NO persistido; corte O1 no declarado ejecutado. Sin fecha de captura mostrada, sin curva temporal validada.
- **Pendiente inmediato:** páginas 4-5 del PDF casi vacías, verificar impresión/exportación y explorador/botones de evidencias en React. Luego avanzar en persistencia auditable sin fechas inventadas. No repetir extracción, Gemini ni reingesta.
- P4.8.6.4 POSTERGADO. Reglas EMM/APB, compatibilidad e históricos intactos.


## ADENDA 9.9 — 16/10/2026 — Informe adaptable conforme al Marco
**P4.8.9 ABIERTO.** Paso 1 validado: 3 capturas, 2 publicaciones, 1 análisis semántico (372 clasificaciones) del reel, segunda publicación aún sin clasificación propia. O1 PENDIENTE.
**Decisión:** ratificar D-024 y D-052: no hardcodear taxonomías de turismo en React. Reutilizar `PlanInformeContextual` y contratos semánticos; el Marco congelado y evidencia disponible gobiernan qué indicadores y categorías mostrar.
**Paso 2:** integración conservadora preparada; elimina reglas regex turísticas del frontend, mantiene etiquetas textuales originales con normalización superficial y reutiliza el planificador existente con alcance exploratorio provisional. **No está completada la agrupación semántica contextual:** requiere contrato estructurado y evidencias trazables; no inferir categorías por mera presencia de palabras. Validación funcional pendiente.
**Pasos 3 y 4:** filtros sobre evidencias trazables; análisis integral de ambas publicaciones, completando semántica de Traslasierra Noticias mediante motor existente. Sin nuevas capturas hasta terminar. Ver `docs/STATE.md`, `docs/DECISIONS.md` D-056, `docs/INVARIANTS.md` INV-20 y `docs/CHECKPOINTS.md`.


## Estado vigente — checkpoint 2026-10-17 / P4.8.9

El registro operativo actualizado está en `docs/STATE.md`; decisiones en `docs/DECISIONS.md`; principios en `docs/INVARIANTS.md`; histórico de checkpoints en `docs/CHECKPOINTS.md`. Este checkpoint reemplaza únicamente indicaciones antiguas de «próximo paso» y no reabre fases cerradas.

**Situación:** Observatorio Digital Mina Clavero O1 PARCIAL; 2 análisis incorporados, 675 intervenciones clasificadas, 3 capturas. Vista técnica, vista cliente e inspección de evidencias separadas y funcionales. P4.8.9 sigue ABIERTO. Próximo trabajo: pertinencia al Marco, valoraciones de identidad, equivalencias semánticas y jerarquía visual del informe cliente. El parche de torta/destinatario propuesto aún no tiene validación de instalación.
