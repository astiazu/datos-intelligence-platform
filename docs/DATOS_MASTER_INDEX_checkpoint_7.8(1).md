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
- PASO 7 — API / exposición operativa de Escucha: **CERRADO / VALIDADO — 7.1 a 7.7 COMPLETOS**.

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
**Estado: CERRADO / VALIDADO — 7.1 a 7.7 COMPLETOS**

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
- 7.7 API Investigación ↔ Contexto: **CERRADO / VALIDADO**.
  - Repository `InvestigacionContextoRepository`.
  - Schemas `Create`, `Update` y `Read`; la identidad compuesta no se modifica mediante `Update`.
  - Service con validación de existencia, aislamiento por Cliente y protección contra vínculos duplicados.
  - Router REST registrado en FastAPI; aplicación validada con 27 rutas cargadas.
  - Vínculo válido persistido en PostgreSQL: OK.
  - Vínculo duplicado: HTTP 409 / `El contexto ya está vinculado a esta investigación`.
  - Cruce Investigación/Contexto de clientes diferentes: HTTP 409 / bloqueado.
  - Actualización de `rol` y `notas`: OK; prueba con `rol = EVIDENCIA`.
  - `investigacion_id` y `contexto_id` permanecen inmutables durante la actualización.
  - Desvinculación: OK; elimina sólo la relación N:M y preserva Investigación y ContextoFuente.
  - Estado final de prueba: 0 vínculos residuales.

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

**Última actualización:** 19/09/2026 — Paso 7.1 a 7.7 cerrados y validados / API Escucha operativa / upload PDF end-to-end con preservación, SHA-256, parser, importador e idempotencia HTTP 409 / puente Investigación ↔ Contexto validado con aislamiento multicliente, duplicados 409, actualización y desvinculación segura.

**Siguiente frente sugerido:** retomar **Frontend v1**, manteniendo el backend v1 congelado salvo correcciones de bugs y consumiendo la API de Escucha ya validada.

## 17. CHECKPOINT 7.8 — ESCUCHA EXPLORATORIA, EVIDENCIA NUEVA Y COMPARACIÓN TEMPORAL
**Estado: EN DESARROLLO — checkpoint 23/09/2026**

### Arquitectura vigente de Escucha
- `Escucha` pertenece establemente a `Cliente` mediante `cliente_id NOT NULL`.
- `proyecto_id` es opcional: una Escucha puede nacer como exploratoria y asociarse posteriormente a un Proyecto sin duplicar la Escucha ni su evidencia.
- `Fuente` y `ContextoFuente` continúan siendo infraestructura de evidencia reutilizable perteneciente al Cliente.
- `EscuchaContexto` mantiene la relación N:M entre Escucha y ContextoFuente.
- Una Escucha creada dentro de un Proyecto nace asociada; una Escucha global puede permanecer sin Proyecto.

### Flujo principal corregido
```text
Escucha
   ↓
Analizar nueva evidencia
   ↓
seleccionar / crear ContextoFuente
   ↓
nueva Captura / Ingesta
   ↓
parser + normalización
   ↓
resultado técnico de la Ingesta
   ↓
resultado de la Escucha
   ↓
comparación temporal cuando existan capturas reales distintas
   ↓
asociación opcional de la Escucha a Proyecto
```

`Usar evidencia existente` se conserva como flujo secundario de reutilización. No debe reemplazar el flujo principal de una Escucha nueva.

### Frontend PDF existente — reutilizable
- `ContextoDetallePage.tsx` ya permite seleccionar PDF y fecha/hora de captura, ejecutar el procesamiento y recargar las Ingestas del Contexto.
- `frontend/src/api/ingestas.ts` ya expone `importarPdfEnContexto(contextoId, archivo, fechaCaptura, token)`.
- El endpoint utilizado es `POST /ingestas/contexto/{contexto_id}/importar-pdf` mediante `FormData`.
- La función devuelve la `Ingesta` recién creada, por lo que el nuevo flujo de Escucha puede abrir directamente sus resultados sin buscar la última Ingesta por fecha.
- El cliente conserva el `detail` devuelto por backend ante errores, incluido el control de PDF duplicado.
- No se requiere modificar `ingestas.ts` para implementar el nuevo flujo.

### Hallazgo de auditoría — dos Ingestas registradas, una sola evidencia física
Consulta directa a PostgreSQL realizada el 23/09/2026:

**Ingesta A**
- ID: `c9db1c31-45fa-4901-873e-c5c3a6da24b4`
- Contexto: `Publicación Facebook - candidatura a intendente`
- Contexto ID: `eb2f5a33-f8b8-48c5-91b8-97e66d2e37ed`
- Archivo: `pagunaPdf(1).pdf`
- SHA-256: `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
- Fecha de captura: `2026-09-17 15:21:00-03:00`
- Registros declarados: 326
- Contenidos persistidos: 326
- Estado: COMPLETADA

**Ingesta B**
- ID: `83704136-d4bb-45b7-96cd-6fe7626329eb`
- Contexto: `Prueba importación automática PDF`
- Contexto ID: `a44d9960-a7bd-4585-9bbd-ae45259b0def`
- Archivo: `pagunaPdf.pdf`
- SHA-256: `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
- Fecha de captura: `2026-09-17 15:21:00-03:00`
- Registros declarados: 326
- Contenidos persistidos: 326
- Estado: COMPLETADA

**Conclusión metodológica/técnica:** ambas filas son Ingestas distintas porque pertenecen a Contextos diferentes, pero representan el mismo archivo físico: SHA-256 idéntico, misma fecha y misma cantidad de contenidos. No constituyen dos observaciones temporales y **NO deben utilizarse como t1/t2 ni como evidencia de evolución**.

El control de duplicados vigente opera por `contexto_id + archivo_hash`. Por ello, repetir el mismo archivo dentro del mismo Contexto devuelve HTTP 409, mientras que el mismo archivo puede existir en Contextos diferentes. No ampliar todavía esta restricción a nivel Cliente: primero debe definirse la semántica/UX de reutilización de evidencia entre Contextos.

### Regla para la primera comparación temporal válida
La próxima prueba debe utilizar:
```text
mismo ContextoFuente
+ nueva fecha de captura
+ PDF realmente diferente
+ SHA-256 diferente
→ nueva Ingesta
```
Sólo después de contar con esas dos observaciones reales corresponde implementar/probar comparación temporal entre capturas.

### Estado del frontend global de Escucha
- UI global de Escuchas implementada con filtros `Todas / Exploratorias / Vinculadas`.
- Escuchas vinculadas: identificación visual verde.
- Escuchas exploratorias sin Proyecto: identificación visual ámbar.
- Creación desde UI de `Escucha Exploratoria UI`: validada, sin Proyecto y sin evidencias inicialmente.
- Acción de asociación posterior a Proyecto disponible sin duplicar la Escucha.
- `Usar evidencia existente` permanece disponible como camino secundario.
- Pendiente: incorporar `Analizar nueva evidencia` como acción principal dentro de `EscuchaDetallePage`.

### Próximo paso de implementación
Implementar en `EscuchaDetallePage.tsx` el flujo `Analizar nueva evidencia`, reutilizando el uploader/contrato ya existente. El flujo debe permitir elegir o crear el Contexto correspondiente, importar un PDF nuevo, vincular automáticamente el Contexto a la Escucha cuando corresponda y abrir la Ingesta devuelta. No crear otro uploader/backend paralelo.

### Pendiente de UX/navegación
Separar posteriormente el origen de navegación (`global` vs `proyecto`) del estado real de asociación de la Escucha. Una Escucha vinculada abierta desde la lista global no debe mostrarse como exploratoria sólo porque se llegó desde navegación global.


---

**Última actualización:** 23/09/2026 — checkpoint 7.8 / Escucha exploratoria, auditoría de Ingestas y próximo flujo de evidencia nueva.
