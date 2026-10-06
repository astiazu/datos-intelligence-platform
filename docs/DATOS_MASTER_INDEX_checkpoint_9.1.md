# DATOS CONSULTORA — MASTER INDEX

> Índice maestro operativo de DATOS Intelligence Platform. Actualizar al
> cerrar cada paso importante.

## 1. Estado general

- Backend v1: **CERRADO / FROZEN** (salvo correcciones de bugs).
- Frontend v1: **EN DESARROLLO**.
- Módulo Escucha: **EN DESARROLLO**.
- Base de datos: PostgreSQL 16.
- Backend: FastAPI + Services + Repositories + SQLAlchemy + Alembic.
- Frontend: React + Vite + TypeScript.

## 2. Arquitectura base

``` text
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

``` text
ESCUCHAR → DETECTAR → INTERPRETAR → PREGUNTAR → MEDIR → ANTICIPAR
```

DATOS es una plataforma de inteligencia y escucha permanente. La
encuesta es uno de sus instrumentos, no el producto completo.

## 4. Modelo funcional v1 existente

``` text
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

Investigación continúa dependiendo de Proyecto. El nuevo módulo Escucha
no modifica esa jerarquía.

## 5. Módulo Escucha — arquitectura aprobada

``` text
Cliente
  └── Fuente
       ├── ActorFuente
       └── ContextoFuente
            ├── Ingesta
            │    └── Contenido
            └── InvestigaciónContexto
                 └── Investigación
```

Escucha pertenece al Cliente y puede existir sin una Investigación. Una
Investigación puede posteriormente vincular uno o varios Contextos de
escucha.

## 6. Conceptos aprobados

### Fuente

Origen estable de la escucha. Ejemplos: una página de Facebook, cuenta
de Instagram, grupo autorizado de WhatsApp, canal de Telegram, Panel
DATOS o fuente propia del cliente.

### ContextoFuente

Situación concreta en la que se produjo el contenido: publicación, hilo,
conversación, post, consulta, etc. Conserva el contexto necesario para
interpretar posteriormente los datos.

### Ingesta

Evento mediante el cual un Contexto entra en DATOS. Conserva método,
fecha de captura, archivo/origen, parser, trazabilidad y estado de
completitud.

### Contenido

Unidad atómica obtenida de una ingesta: comentario, respuesta, mensaje u
otro evento normalizado. Conserva siempre el dato original.

### ActorFuente

Identidad observada dentro de una Fuente. Permite análisis longitudinal
sin afirmar automáticamente identidad real.

### InvestigacionContexto

Relación N:M entre Investigación y ContextoFuente. Permite reutilizar
evidencia sin duplicar contenidos.

## 7. Separaciones conceptuales obligatorias

- **Fuente ≠ Contexto.**
- **Canal ≠ Instrumento.**
- **Ingesta ≠ Fuente.**
- **Contenido original ≠ Análisis semántico.**
- **ActorFuente ≠ Contacto.**
- Un perfil/nombre visible no se vincula automáticamente con una persona
  de la base de contactos.
- Una Encuesta DATOS puede distribuirse por distintos canales
  manteniendo el mismo instrumento.
- Escucha espontánea y medición estructurada deben conservar su
  diferencia metodológica.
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
- El contenido original no debe ser sobrescrito por interpretaciones
  posteriores.
- El análisis semántico será una capa separada y
  versionable/recalculable.
- Conservar autor visible original aunque exista ActorFuente
  normalizado.
- Conservar timestamps/textos relativos originales; derivaciones
  posteriores deben indicar confianza.
- Conservar URL/origen, fecha de captura, hash del archivo y versión del
  parser.
- Procesar completamente un archivo no implica que la fuente original
  estuviera completa.

## 10. Privacidad e identidad

- Los autores de redes no se convierten automáticamente en Contactos
  DATOS.
- Los nombres visibles sirven como evidencia de fuente, no como
  identidad verificada.
- Futuras vinculaciones ActorFuente ↔ Contacto deberán ser explícitas y
  justificadas.
- Datos personales brutos deben quedar restringidos; analytics debe
  privilegiar agregación/pseudonimización.
- Grupos/chats sólo se incorporan con autorización/consentimiento
  legítimos y respetando las condiciones del canal.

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
- La participación observada en redes es escucha
  espontánea/autoseleccionada y no se presume representativa de una
  población.

## 12. Decisiones de arquitectura

### D-001 — Escucha depende de Cliente, no de Investigación

**Estado:** CERRADA.

Motivo: la escucha puede existir antes de que se defina una
investigación y puede originarla posteriormente.

### D-002 — Fuente y Contexto son entidades distintas

**Estado:** CERRADA.

Motivo: una misma fuente genera múltiples publicaciones, conversaciones
o situaciones a lo largo del tiempo.

### D-003 — ActorFuente separado de Contacto

**Estado:** CERRADA.

Motivo: una identidad observada en una red/canal no equivale a una
identidad personal verificada dentro de la base DATOS.

### D-004 — Contenido original separado del análisis semántico

**Estado:** CERRADA.

Motivo: preservar evidencia, auditoría y capacidad de reprocesar con
nuevos modelos/reglas.

### D-005 — Contexto e Investigación se relacionan N:M

**Estado:** CERRADA.

Motivo: una investigación puede usar varios contextos y un contexto
puede reutilizarse sin duplicar sus contenidos.

### D-006 — Ingesta conserva trazabilidad independiente

**Estado:** CERRADA.

Motivo: el mismo contexto puede ser capturado más de una vez y mediante
métodos diferentes (PDF, API, webhook, CSV, etc.).

### D-007 — Completitud de archivo y completitud de fuente son diferentes

**Estado:** CERRADA.

Motivo: procesar todas las páginas de un PDF no demuestra que la
plataforma de origen hubiera mostrado todos sus contenidos.

### D-008 — Cada captura de un Contexto genera una nueva Ingesta

**Estado:** CERRADA.

Motivo: las ingestas son evidencia temporal e inmutable de una captura.
Una captura posterior del mismo Contexto no sobrescribe la anterior;
permitirá comparar snapshots sin sobrescribir historia.

### D-009 — El método de adquisición es intercambiable respecto del modelo normalizado

**Estado:** CERRADA.

Motivo: PDF, API, webhook, CSV/XLSX, carga manual u otras integraciones
son mecanismos de Ingesta. Una vez normalizado el contenido, alimentan
el mismo modelo de Escucha. El acceso por URL/API dependerá de permisos
y accesibilidad legítima, sin mecanismos de bypass.

### D-010 — Igualdad visible no equivale a identidad de observación

**Estado:** CERRADA.

Motivo: autor + texto + fecha visible pueden coincidir en observaciones
distintas. DATOS no las colapsa automáticamente. Si la fuente no aporta
un `id_externo` verificable, la Ingesta conserva identidad técnica de
captura; el importador actual usa
`metadata_original.registro_importacion`. Los IDs externos sólo se
almacenan cuando provienen realmente de la fuente.

### D-011 — Un único dashboard final por Cliente con procedencia metodológica explícita

**Estado:** CERRADA.

Motivo: DATOS debe presentar una visión integrada de inteligencia para
cada Cliente aunque la evidencia provenga de encuestas DATOS, Facebook,
Instagram, WhatsApp u otras fuentes. La integración visual no elimina
las diferencias metodológicas: cada indicador o resultado debe conservar
fuente, contexto, instrumento/método, período, volumen y condición de
representatividad. Un comentario social no se transforma en encuestado
ni en medición poblacional.

### D-012 — El nombre del archivo es informativo; la evidencia se identifica por Ingesta, Contexto y hash

**Estado:** CERRADA.

Motivo: cambiar el nombre de un archivo no crea evidencia nueva. El
control de repetición usa `contexto_id + archivo_hash`. Una captura
legítimamente nueva genera una nueva Ingesta y no sobrescribe evidencia
histórica. El original se preserva en almacenamiento controlado asociado
a Cliente → Contexto → Ingesta.

## 13. Progreso del módulo Escucha

- PASO 1 — Identificar campos recuperables: **CERRADO**.
- PASO 2 — Normalización sobre caso real: **CERRADO**.
- PASO 3 — Arquitectura conceptual: **CERRADO**.
- PASO 4 — Modelo persistente conceptual: **CERRADO**.
- PASO 5 — Implementación backend y persistencia: **CERRADO**.
- PASO 6 — Primera ingesta real: **CERRADO**.
- PASO 7 — API / exposición operativa de Escucha: **CERRADO / VALIDADO —
  7.1 a 7.7 COMPLETOS**.

## 14. Paso actual

### PASO 5 — IMPLEMENTACIÓN BACKEND

**Estado: CERRADO**

Implementado:

- 5.1 `Fuente`: enums, modelo y relación
  `Cliente.fuentes ↔ Fuente.cliente`.
- 5.2 `ContextoFuente`: enum, modelo, relación con Fuente y
  `contenido_original` como evidencia.
- 5.3 `ActorFuente`: modelo y relación con Fuente; separado de Contacto.
- 5.4 `Ingesta`: enums, modelo, trazabilidad y `metadata_ingesta`.
- 5.5 `Contenido`: enums, modelo, relaciones con Ingesta/Contexto/Actor
  y jerarquía padre-respuestas.
- 5.6 `InvestigacionContexto`: enum, modelo N:M explícito y PK
  compuesta.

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

``` text
fuentes
actores_fuente
contextos_fuente
ingestas
investigacion_contextos
contenidos
```

Incidencias resueltas:

- `metadata` es reservado en SQLAlchemy Declarative; se renombró a
  `metadata_ingesta`.
- `ingestas` pertenece a `ContextoFuente`, no a `Fuente`; quedó
  `ContextoFuente.ingestas ↔ Ingesta.contexto`.

### PASO 6 — PRIMERA INGESTA REAL

**Estado: CERRADO**

Caso validado:

``` text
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
- 6.3 Ingesta real persistida con captura, hash, parser, estados y
  completitud.
- 6.4 ActorFuente con normalización y reutilización por clave.
- 6.5 Contenido con lectura end-to-end Fuente → Contexto → Ingesta →
  Actor → Contenido.
- 6.6 FuenteParser genérico con primera implementación PDF_MANUAL /
  Facebook.
- 6.6C ImportadorFuenteService con validación, dry-run, transacción,
  rollback e idempotencia.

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
- segunda ejecución de la misma Ingesta: 0 creados, 326 omitidos, 326
  finales.
- rollback controlado validado.
- código final: 0 rojos / 0 amarillos.

Hallazgos:

- `flush()` permite obtener UUIDs dentro de una transacción sin commits
  parciales.
- La importación confirma una sola transacción; ante error corresponde
  rollback.
- El PDF no aporta ID verificable de Facebook por comentario; no se
  fabrica `id_externo`.
- `responde_a_visible` conserva evidencia, pero no se crea
  `contenido_padre_id` sólo por nombre.
- Las interacciones visibles se preservan como dato crudo sin semántica
  inferida.
- Dos observaciones distintas pueden compartir autor, texto y fecha
  visible; no deben colapsarse.
- `metadata_original.registro_importacion` identifica la posición
  técnica dentro de esta Ingesta y permite reprocesamiento idempotente.
- El caso real confirmó dos observaciones consecutivas distintas (250
  y 251) con valores visibles idénticos; ambas se preservan.

### PASO 7 — API / EXPOSICIÓN OPERATIVA DE ESCUCHA

**Estado: CERRADO / VALIDADO — 7.1 a 7.7 COMPLETOS**

Objetivo:

- exponer Escucha mediante la arquitectura REST existente;
- mantener API → Service → Repository → SQLAlchemy → PostgreSQL;
- consultar Fuente, Contexto, Ingesta, Contenido y ActorFuente con
  aislamiento por Cliente;
- cargar archivos mediante API y ejecutar automáticamente parser +
  importador;
- no incorporar todavía análisis semántico.

Implementado y validado:

- 7.1 API Fuente: CRUD operativo controlado por tenant; lectura real
  validada.
- 7.2 API ContextoFuente: endpoints por Fuente y por ID; escritura
  restringida y acceso derivado desde la Fuente real.
- 7.3 API Ingesta: consulta, creación y actualización con trazabilidad y
  control de duplicado por `contexto_id + archivo_hash`.
- 7.4 API Contenido: lectura por Ingesta y por ID; deliberadamente sin
  edición manual de evidencia.
- 7.5 API ActorFuente: lectura por Fuente y por ID;
  creación/reutilización bajo control del importador.
- 7.6 Upload/orquestación de archivo PDF: **CERRADO / VALIDADO**.
- 7.7 API Investigación ↔ Contexto: **CERRADO / VALIDADO**.
  - Repository `InvestigacionContextoRepository`.
  - Schemas `Create`, `Update` y `Read`; la identidad compuesta no se
    modifica mediante `Update`.
  - Service con validación de existencia, aislamiento por Cliente y
    protección contra vínculos duplicados.
  - Router REST registrado en FastAPI; aplicación validada con 27 rutas
    cargadas.
  - Vínculo válido persistido en PostgreSQL: OK.
  - Vínculo duplicado: HTTP 409 /
    `El contexto ya está vinculado a esta investigación`.
  - Cruce Investigación/Contexto de clientes diferentes: HTTP 409 /
    bloqueado.
  - Actualización de `rol` y `notas`: OK; prueba con `rol = EVIDENCIA`.
  - `investigacion_id` y `contexto_id` permanecen inmutables durante la
    actualización.
  - Desvinculación: OK; elimina sólo la relación N:M y preserva
    Investigación y ContextoFuente.
  - Estado final de prueba: 0 vínculos residuales.

Flujo 7.6 validado:

``` text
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
- repetición del mismo archivo dentro del mismo Contexto: HTTP 409, sin
  crear una Ingesta duplicada.

Blindajes validados:

- el nombre del archivo no define identidad;
- el SHA-256 detecta repetición del mismo archivo dentro del mismo
  Contexto;
- el archivo original se preserva bajo almacenamiento controlado por
  Cliente → Contexto → Ingesta;
- una Ingesta se persiste antes del procesamiento pesado y puede
  conservar estado FALLIDA ante errores posteriores;
- el dry-run y la importación real usan
  `metadata_original.registro_importacion` como identidad técnica de
  captura cuando no existe ID externo verificable;
- no se colapsan observaciones distintas sólo por compartir autor +
  texto + fecha visible.

## 15. Regla de implementación

``` text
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

El bloque persistente mínimo de Escucha ya fue implementado modelo por
modelo. Mantener la misma regla incremental para servicios,
repositorios, schemas, endpoints, importadores y futuras capas
semánticas.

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

------------------------------------------------------------------------

**Última actualización:** 19/09/2026 — Paso 7.1 a 7.7 cerrados y
validados / API Escucha operativa / upload PDF end-to-end con
preservación, SHA-256, parser, importador e idempotencia HTTP 409 /
puente Investigación ↔ Contexto validado con aislamiento multicliente,
duplicados 409, actualización y desvinculación segura.

**Siguiente frente sugerido:** retomar **Frontend v1**, manteniendo el
backend v1 congelado salvo correcciones de bugs y consumiendo la API de
Escucha ya validada.

## 17. CHECKPOINT 7.8 — ESCUCHA EXPLORATORIA, EVIDENCIA NUEVA Y COMPARACIÓN TEMPORAL

**Estado: EN DESARROLLO — checkpoint 23/09/2026**

### Arquitectura vigente de Escucha

- `Escucha` pertenece establemente a `Cliente` mediante
  `cliente_id NOT NULL`.
- `proyecto_id` es opcional: una Escucha puede nacer como exploratoria y
  asociarse posteriormente a un Proyecto sin duplicar la Escucha ni su
  evidencia.
- `Fuente` y `ContextoFuente` continúan siendo infraestructura de
  evidencia reutilizable perteneciente al Cliente.
- `EscuchaContexto` mantiene la relación N:M entre Escucha y
  ContextoFuente.
- Una Escucha creada dentro de un Proyecto nace asociada; una Escucha
  global puede permanecer sin Proyecto.

### Flujo principal corregido

``` text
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

`Usar evidencia existente` se conserva como flujo secundario de
reutilización. No debe reemplazar el flujo principal de una Escucha
nueva.

### Frontend PDF existente — reutilizable

- `ContextoDetallePage.tsx` ya permite seleccionar PDF y fecha/hora de
  captura, ejecutar el procesamiento y recargar las Ingestas del
  Contexto.
- `frontend/src/api/ingestas.ts` ya expone
  `importarPdfEnContexto(contextoId, archivo, fechaCaptura, token)`.
- El endpoint utilizado es
  `POST /ingestas/contexto/{contexto_id}/importar-pdf` mediante
  `FormData`.
- El endpoint de importación NO devuelve una entidad `Ingesta`: devuelve
  un resultado técnico con `ingesta_id`, conteos de importación,
  advertencias, errores y metadata.
- `frontend/src/api/ingestas.ts` fue corregido para tipar ese contrato
  como `ResultadoImportacionPdf`.
- `EscuchaDetallePage.tsx` toma `resultadoImportacion.ingesta_id`,
  obtiene luego la `Ingesta` canónica mediante `obtenerIngesta()` y
  recién entonces navega a Resultados.
- Esta corrección elimina el bug post-upload que producía
  `GET /resultados-ingesta/undefined` y HTTP 422.
- El cliente conserva el `detail` devuelto por backend ante errores,
  incluido el control de PDF duplicado.

### Hallazgo de auditoría — dos Ingestas registradas, una sola evidencia física

Consulta directa a PostgreSQL realizada el 23/09/2026:

**Ingesta A**

- ID: `c9db1c31-45fa-4901-873e-c5c3a6da24b4`
- Contexto: `Publicación Facebook - candidatura a intendente`
- Contexto ID: `eb2f5a33-f8b8-48c5-91b8-97e66d2e37ed`
- Archivo: `pagunaPdf(1).pdf`
- SHA-256:
  `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
- Fecha de captura: `2026-09-17 15:21:00-03:00`
- Registros declarados: 326
- Contenidos persistidos: 326
- Estado: COMPLETADA

**Ingesta B**

- ID: `83704136-d4bb-45b7-96cd-6fe7626329eb`
- Contexto: `Prueba importación automática PDF`
- Contexto ID: `a44d9960-a7bd-4585-9bbd-ae45259b0def`
- Archivo: `pagunaPdf.pdf`
- SHA-256:
  `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
- Fecha de captura: `2026-09-17 15:21:00-03:00`
- Registros declarados: 326
- Contenidos persistidos: 326
- Estado: COMPLETADA

**Conclusión metodológica/técnica:** ambas filas son Ingestas distintas
porque pertenecen a Contextos diferentes, pero representan el mismo
archivo físico: SHA-256 idéntico, misma fecha y misma cantidad de
contenidos. No constituyen dos observaciones temporales y **NO deben
utilizarse como t1/t2 ni como evidencia de evolución**.

El control de duplicados vigente opera por `contexto_id + archivo_hash`.
Por ello, repetir el mismo archivo dentro del mismo Contexto devuelve
HTTP 409, mientras que el mismo archivo puede existir en Contextos
diferentes. No ampliar todavía esta restricción a nivel Cliente: primero
debe definirse la semántica/UX de reutilización de evidencia entre
Contextos.

### Regla para la primera comparación temporal válida

La próxima prueba debe utilizar:

``` text
mismo ContextoFuente
+ nueva fecha de captura
+ PDF realmente diferente
+ SHA-256 diferente
→ nueva Ingesta
```

Sólo después de contar con esas dos observaciones reales corresponde
implementar/probar comparación temporal entre capturas.

### Estado del frontend global de Escucha

- UI global de Escuchas implementada con filtros
  `Todas / Exploratorias / Vinculadas`.
- Escuchas vinculadas: identificación visual verde.
- Escuchas exploratorias sin Proyecto: identificación visual ámbar.
- Creación desde UI de `Escucha Exploratoria UI`: validada, sin Proyecto
  y sin evidencias inicialmente.
- Acción de asociación posterior a Proyecto disponible sin duplicar la
  Escucha.
- `Usar evidencia existente` permanece disponible como camino
  secundario.
- Pendiente: incorporar `Analizar nueva evidencia` como acción principal
  dentro de `EscuchaDetallePage`.

### Próximo paso de implementación

Implementar en `EscuchaDetallePage.tsx` el flujo
`Analizar nueva evidencia`, reutilizando el uploader/contrato ya
existente. El flujo debe permitir elegir o crear el Contexto
correspondiente, importar un PDF nuevo, vincular automáticamente el
Contexto a la Escucha cuando corresponda y abrir la Ingesta devuelta. No
crear otro uploader/backend paralelo.

### Pendiente de UX/navegación

Separar posteriormente el origen de navegación (`global` vs `proyecto`)
del estado real de asociación de la Escucha. Una Escucha vinculada
abierta desde la lista global no debe mostrarse como exploratoria sólo
porque se llegó desde navegación global.

------------------------------------------------------------------------

**Última actualización:** 23/09/2026 — checkpoint 7.8 / Escucha
exploratoria, auditoría de Ingestas y próximo flujo de evidencia nueva.

## 18. CHECKPOINT 7.9 — RESULTADOS POR CAPTURA Y MOTOR SEMÁNTICO TRANSVERSAL

**Estado: DISEÑO ARQUITECTÓNICO CERRADO — 23/09/2026**

### Caso temporal validado

Para el mismo `ContextoFuente` **Publicación Facebook - candidatura a
intendente** existen ahora dos capturas físicas distintas y válidas:

- **t1 — 17/09/2026:** Ingesta `c9db1c31-45fa-4901-873e-c5c3a6da24b4`,
  hash SHA-256
  `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`,
  326 contenidos normalizados, estado `COMPLETADA`.
- **t2 — 23/09/2026:** Ingesta `f4323742-2f56-43e4-ab62-7ed821de1523`,
  archivo `EncuestaFacebook(1).pdf`, hash SHA-256
  `ce98b4d9d08a326bd6d73727b8038ac3c7befd418fd1329bf87ccdae4b9a8844`,
  349 contenidos normalizados, estado `COMPLETADA`.

Los 23 registros de diferencia NO deben interpretarse automáticamente
como 23 comentarios nuevos: la comparación deberá distinguir tipos de
contenido y evidencia efectivamente nueva, persistente o ausente.

El resultado de t2 y su explorador de contenidos fueron verificados
posteriormente mediante UUID real: `/resultados-ingesta/{id}` y
`/contenidos/ingesta/{id}` respondieron HTTP 200. El fallo inicial era
exclusivamente de navegación frontend post-upload por confundir el
resultado de importación con una entidad `Ingesta`. `npx tsc --noEmit`
quedó limpio después de la corrección.

### Resultado esperado de una Escucha con múltiples capturas

DATOS debe conservar y mostrar resultados independientes antes de
construir una comparación:

``` text
CAPTURA t1
├── resultado observable propio del contexto, cuando exista
└── análisis semántico de sus contenidos

CAPTURA t2
├── resultado observable propio del contexto, cuando exista
└── análisis semántico de sus contenidos

COMPARATIVA t1 ↔ t2
├── cambios en resultados observables
├── evidencia nueva / persistente / ausente
├── evolución de temas
├── evolución de entidades mencionadas
├── evolución de posturas expresadas
└── cambios semánticos relevantes
```

Una comparación temporal NO reemplaza los resultados individuales de
cada Ingesta y NO debe obtenerse únicamente mediante una resta de
cantidades globales.

### Decisión arquitectónica — motor semántico transversal

El motor semántico de DATOS no se diseña como analizador de Facebook,
encuestas o una vertical particular. Debe poder interpretar evidencia
normalizada proveniente de cualquier `ContextoFuente`: publicaciones y
comentarios, respuestas abiertas, actos o reuniones, negocios, empresas,
profesionales, documentos, transcripciones, audio/video normalizado y
futuras fuentes.

La adquisición y el parser pertenecen a capas anteriores. El motor
recibe principalmente:

``` text
EVIDENCIA NORMALIZADA
  contenido + actor + fecha + relaciones + interacciones + procedencia

              +

CONTEXTO DE ANÁLISIS
  ContextoFuente
  descripción / consigna observada, si existe
  marco_analisis del Proyecto, si existe
  entidades conocidas, si existen

              ↓

MOTOR SEMÁNTICO DATOS
```

### Contrato conceptual universal del análisis semántico v1

El núcleo debe admitir dimensiones generales sin obligar a que todas
estén presentes en todos los contextos:

- temas y subtemas;
- entidades mencionadas (persona, organización, lugar, producto/servicio
  u otras);
- posturas expresadas respecto de una entidad o tema;
- sentimiento / tono cuando sea metodológicamente aplicable;
- intención comunicativa (opinión, pregunta, reclamo, propuesta,
  experiencia, etc.);
- problemas, necesidades o demandas;
- patrones emergentes;
- evidencia trazable mediante los `contenido_id` que sustentan cada
  hallazgo.

**Regla estructural:** ninguna interpretación semántica debe quedar
desacoplada de la evidencia que la origina. DATOS debe permitir volver
desde un hallazgo a los contenidos normalizados que lo sustentan.

### Sistema híbrido: universal + contextual

No se implementará una taxonomía gigante y rígida para todos los
dominios. El diseño será híbrido:

1.  **Capa universal estable:** temas, entidades, posturas expresadas,
    tono, intención, problemas/necesidades, relaciones y trazabilidad.
2.  **Capa contextual dinámica:** interpreta y prioriza dimensiones
    según el objeto observado y el contexto.
3.  **Descubrimiento emergente:** el motor debe poder detectar temas o
    patrones relevantes no previstos en el `marco_analisis`.

`Proyecto.marco_analisis` funcionará como orientación contextual cuando
exista, no como una lista cerrada de categorías ni como sustituto del
descubrimiento emergente. Una Escucha exploratoria sin Proyecto también
debe poder ser analizada.

### Capas funcionales aprobadas

``` text
CAPA 1 — ADQUISICIÓN
PDF / API / audio / CSV / URL / webhook / etc.

CAPA 2 — NORMALIZACIÓN
ContextoFuente → Ingesta → Contenido

CAPA 3 — ANÁLISIS OBSERVABLE
volúmenes, actores, fechas, interacciones, estructura, cobertura y calidad

CAPA 4 — ANÁLISIS SEMÁNTICO
temas, entidades, posturas expresadas, tono, intención, necesidades y patrones

CAPA 5 — INTERPRETACIÓN CONTEXTUAL
significado de los hallazgos dentro del contexto analizado

CAPA 6 — COMPARACIÓN TEMPORAL
t1 ↔ t2 ↔ t3... utilizando resultados individuales persistidos

CAPA 7 — PRESENTACIÓN
resultado individual + evolución + evidencia trazable
```

### Reglas metodológicas

- Un contenido, comentario o intervención no equivale automáticamente a
  una persona única.
- Una mención no equivale automáticamente a apoyo, preferencia,
  satisfacción, intención de compra o intención de voto.
- Un aumento de menciones no implica por sí solo una mejora o deterioro
  de posición.
- Los resultados observables y los resultados semánticos deben conservar
  su procedencia y metodología.
- La comparación temporal debe comparar capturas reales distintas del
  mismo Contexto y nunca tratar archivos byte-a-byte idénticos como
  t1/t2.
- El motor debe ser agnóstico respecto del canal de adquisición; la
  fuente puede cambiar sin cambiar el núcleo analítico.

### Próximo frente aprobado

Antes de crear nuevas tablas o implementar un motor amplio, definir el
**contrato de salida técnico del Motor Semántico v1**: estructura de
datos, granularidad por contenido, agregaciones, trazabilidad,
versionado del analizador y relación entre resultado de Ingesta,
resultado contextual y comparación temporal.

Este contrato debe permitir sustituir o combinar modelos de IA,
clasificadores determinísticos, embeddings u otros motores futuros sin
romper las capas superiores de DATOS.

## 19. CHECKPOINT 8.0 — CONTRATO DE SALIDA DEL MOTOR SEMÁNTICO v1

**Estado: DISEÑO FUNCIONAL APROBADO — 23/09/2026**

El Motor Semántico v1 se define como una capa transversal que recibe
evidencia normalizada y contexto de análisis. Su contrato de salida debe
ser independiente del canal de adquisición y del dominio observado. No
presupone Facebook, encuesta, política, empresa, profesional ni otra
vertical específica.

El contrato se divide en cuatro bloques obligatorios a nivel
estructural. Un bloque puede contener colecciones vacías cuando una
dimensión no sea aplicable o no exista evidencia suficiente.

### BLOQUE A — Identidad y trazabilidad del análisis

Objetivo: responder inequívocamente **qué se analizó, bajo qué contexto,
cuándo, con qué motor y con qué configuración**.

Campos conceptuales mínimos:

``` text
identidad_analisis
├── analisis_id
├── tipo_analisis
├── ingesta_id
├── contexto_id
├── escucha_id                  nullable
├── proyecto_id                 nullable
├── marco_analisis_aplicado     nullable
├── fecha_ejecucion
├── motor
├── version_motor
├── version_contrato
├── configuracion
├── cantidad_contenidos_entrada
├── cantidad_contenidos_analizados
├── cantidad_contenidos_omitidos
├── idioma_detectado            opcional / múltiple
├── estado
├── advertencias
└── metricas_calidad
```

Reglas:

- El análisis semántico de una captura pertenece primariamente a una
  `Ingesta`.
- Debe conservar `contexto_id` para interpretación y comparación
  posterior.
- `escucha_id` y `proyecto_id` aportan contexto de uso, pero no cambian
  la identidad de la evidencia original.
- Debe persistirse la versión del motor y del contrato para permitir
  reproducibilidad y futuras re-ejecuciones.
- Una re-ejecución con otro motor o versión NO debe sobrescribir
  silenciosamente el análisis anterior.

### BLOQUE B — Hallazgos semánticos universales

Objetivo: producir dimensiones reutilizables entre dominios sin imponer
que todas sean aplicables a toda evidencia.

Colecciones conceptuales:

``` text
hallazgos_universales
├── temas[]
│   ├── hallazgo_id
│   ├── nombre
│   ├── subtemas[]
│   ├── descripcion
│   ├── frecuencia_observada
│   ├── proporcion_observada
│   └── confianza
│
├── entidades[]
│   ├── hallazgo_id
│   ├── nombre_normalizado
│   ├── menciones_originales[]
│   ├── tipo
│   ├── frecuencia_observada
│   └── confianza
│
├── posturas_expresadas[]
│   ├── hallazgo_id
│   ├── objeto
│   ├── categoria
│   ├── frecuencia_observada
│   └── confianza
│
├── tonos_sentimientos[]
│   ├── hallazgo_id
│   ├── categoria
│   ├── frecuencia_observada
│   └── confianza
│
├── intenciones_comunicativas[]
│   ├── hallazgo_id
│   ├── categoria
│   ├── frecuencia_observada
│   └── confianza
│
├── problemas_necesidades_demandas[]
│   ├── hallazgo_id
│   ├── categoria
│   ├── descripcion
│   ├── frecuencia_observada
│   └── confianza
│
└── patrones_emergentes[]
    ├── hallazgo_id
    ├── tipo
    ├── descripcion
    ├── frecuencia_observada
    └── confianza
```

Reglas:

- `frecuencia_observada` describe ocurrencias en el corpus analizado; no
  equivale automáticamente a cantidad de personas únicas.
- `proporcion_observada` debe declarar su denominador.
- Una mención no se transforma automáticamente en apoyo, rechazo,
  satisfacción, intención de compra, intención de voto ni otra
  inferencia contextual.
- `posturas_expresadas` requieren un objeto explícito: postura respecto
  de qué tema, entidad, producto, servicio, propuesta, etc.
- Sentimiento/tono sólo se informa cuando sea metodológicamente
  aplicable y con evidencia suficiente.
- Las categorías pueden ser producidas por componentes determinísticos,
  modelos de IA o una combinación, pero el origen debe quedar
  registrado.

### BLOQUE C — Hallazgos contextuales y dinámicos

Objetivo: interpretar la evidencia según el objeto observado sin
convertir el contrato universal en una taxonomía rígida.

``` text
hallazgos_contextuales
├── contexto_interpretado
│   ├── tipo_contexto_inferido
│   ├── consigna_o_pregunta_observada   nullable
│   ├── opciones_observadas[]           nullable
│   └── dimensiones_activadas[]
│
├── dimensiones_contextuales[]
│   ├── hallazgo_id
│   ├── clave
│   ├── etiqueta
│   ├── descripcion
│   ├── valor_o_categoria
│   ├── frecuencia_observada            nullable
│   ├── confianza
│   └── origen
│
└── hallazgos_emergentes[]
    ├── hallazgo_id
    ├── titulo
    ├── descripcion
    ├── relevancia_observada
    ├── confianza
    └── origen
```

`origen` debe distinguir al menos:

``` text
MARCO_ANALISIS
CONTEXTO_OBSERVADO
DETECCION_EMERGENTE
REGLA_DETERMINISTICA
MODELO_SEMANTICO
```

Ejemplos de activación contextual, sin fijarlos como taxonomía global:

- publicación con pregunta: consigna, opciones observadas,
  respuestas/menciones relacionadas y argumentos presentes;
- negocio/empresa: atención, precio, calidad, demora, producto/servicio,
  reclamos, experiencias u otras dimensiones emergentes;
- profesional: trato, comunicación, puntualidad, calidad percibida,
  experiencia u otras dimensiones emergentes;
- reunión/acto/transcripción: temas tratados, preguntas, reclamos,
  propuestas, entidades y preocupaciones expresadas.

Reglas:

- El `marco_analisis` orienta pero no limita el descubrimiento.
- Una Escucha sin Proyecto y sin `marco_analisis` debe poder producir
  análisis contextual a partir del propio `ContextoFuente` y de la
  evidencia.
- El motor puede proponer dimensiones no previstas cuando emergen del
  corpus.
- Una categoría contextual debe conservar la distinción entre dato
  observado e interpretación.

### BLOQUE D — Evidencias que respaldan cada hallazgo

Objetivo: garantizar trazabilidad desde cualquier hallazgo agregado
hasta los contenidos normalizados que lo sustentan.

``` text
evidencias_hallazgos[]
├── evidencia_hallazgo_id
├── hallazgo_id
├── contenido_id
├── fragmento_relevante          opcional
├── tipo_vinculo
├── peso_o_confianza             opcional
├── metodo_asignacion
└── metadata
```

`tipo_vinculo` podrá expresar, entre otros:

``` text
SUSTENTA
MENCIONA
EJEMPLIFICA
CONTRADICE
RELACIONA
```

Reglas:

- Todo hallazgo interpretativo debe poder navegar hasta uno o más
  `contenido_id`.
- El fragmento relevante es auxiliar; la fuente de verdad continúa
  siendo `Contenido.texto_original` y su trazabilidad de Ingesta.
- No duplicar el contenido original dentro del resultado semántico como
  nueva fuente de verdad.
- Los agregados deben poder reconstruirse o auditarse desde estas
  relaciones.
- La UI futura debe permitir pasar de un tema, entidad, postura o
  hallazgo contextual a las evidencias que lo sustentan.

### Forma lógica del contrato v1

``` text
ResultadoSemanticoV1
├── identidad_analisis
├── hallazgos_universales
├── hallazgos_contextuales
└── evidencias_hallazgos
```

### Granularidad y agregación

El contrato diferencia dos niveles:

1.  **Nivel contenido:** asignaciones semánticas vinculadas a cada
    `contenido_id`.
2.  **Nivel Ingesta:** agregación de esas asignaciones para producir el
    resultado semántico de una captura.

La comparación temporal no forma parte del análisis individual. Consume
resultados semánticos ya persistidos:

``` text
ResultadoSemantico(t1) ─┐
                        ├─→ ComparadorTemporal → ResultadoComparativo
ResultadoSemantico(t2) ─┘
```

Esto permite mostrar siempre:

- resultado independiente de t1;
- resultado independiente de t2;
- comparación t1 ↔ t2;
- futuras series t1 ↔ t2 ↔ t3... sin perder la historia individual.

### Criterio de implementación

No crear todavía una tabla por cada dimensión semántica ni una taxonomía
universal cerrada. El siguiente paso técnico será convertir este
contrato conceptual en schemas/modelos de dominio mínimos y decidir qué
parte requiere persistencia relacional estable y qué parte puede
conservarse inicialmente como estructura versionada, manteniendo
trazabilidad por `contenido_id`.

------------------------------------------------------------------------

**Última actualización:** 23/09/2026 — checkpoint 8.0 / contrato
funcional del Motor Semántico v1 aprobado en cuatro bloques: identidad y
trazabilidad, hallazgos universales, hallazgos contextuales/dinámicos y
evidencia respaldatoria. \n\n## 20. CHECKPOINT 8.1 — MOTOR SEMÁNTICO
EJECUTABLE, SERIE TEMPORAL Y DEGRADACIÓN ELEGANTE\n**Estado:
IMPLEMENTACIÓN EXPERIMENTAL EN CURSO — 24/09/2026**\n\n### Decisiones de
persistencia y temporalidad\n- Semantic Engine v1 **no agrega nuevas
tablas**. Opera sobre la evidencia persistente existente y devuelve un
contrato estructurado versionado.\n- La persistencia específica de
resultados semánticos se posterga hasta que exista una necesidad
concreta: caché/costo de re-ejecución, auditoría/versionado, revisión
humana o consultas analíticas masivas.\n- Un `ContextoFuente` puede
contener `t1, t2, t3 ... tn`. Estas etiquetas son posiciones calculadas
ordenando las Ingestas por `fecha_captura`; no son identidad persistente
ni columnas de base de datos.\n- Cada Ingesta se analiza
independientemente. La evolución consume la serie ordenada de resultados
y deberá admitir comparación adyacente, acumulada y trayectoria
completa, usando medidas relativas/normalizadas cuando los corpus
difieran en tamaño.\n\n### Serie temporal real verificada\nEl runner
`probar_serie_semantica.py` reconstruyó correctamente la serie real del
Contexto `eb2f5a33-f8b8-48c5-91b8-97e66d2e37ed`:\n- t1
`c9db1c31-45fa-4901-873e-c5c3a6da24b4` — 17/09/2026 — 326 contenidos,
325 con texto, 13 truncados — COMPLETADA.\n- t2
`f4323742-2f56-43e4-ab62-7ed821de1523` — 23/09/2026 — 349 contenidos,
344 con texto, 4 truncados — COMPLETADA.\n- Orden reconstruido:
`t1 -> t2`.\n\n`InterpretacionContextualService.preparar_serie_temporal()`
reutiliza los repositories existentes, ordena cronológicamente y asigna
etiquetas temporales sólo en la respuesta. Queda pendiente definir
explícitamente el tratamiento de Ingestas no COMPLETADAS antes de
habilitar evolución productiva.\n\n### Contratos técnicos
implementados\n- `app/schemas/resultado_semantico.py`:
`ResultadoSemanticoV1`, identidad, hallazgos universales, hallazgos
contextuales y evidencia trazable por `contenido_id`.\n-
`app/schemas/entrada_semantica.py`: DTO de entrada desacoplado de
persistencia/canal; incorpora `fecha_captura`.\n-
`InterpretacionContextualService.analizar_ingesta()`: prepara un
resultado real en estado `PREPARADO`, sin fingir inferencia
semántica.\n-
`InterpretacionContextualService.preparar_entrada_semantica()`:
convierte la evidencia persistente a DTO semántico. En t1 preparó 325
contenidos: 305 COMENTARIO, 20 RESPUESTA y 13 truncados.\n- Deuda
detectada: los 20 registros `RESPUESTA` no tienen `contenido_padre_id`;
pueden analizarse como texto, pero la reconstrucción conversacional
queda pendiente del parser/normalización.\n-
`app/services/semantic/base.py`: interfaz `SemanticBackend`, sin
dependencia de SQLAlchemy/PostgreSQL ni del canal de origen.\n\n###
Primer backend remoto — Gemini\nSe instaló `google-genai 2.25.0` en
`.venv` y se configuró `GEMINI_API_KEY` por sesión de PowerShell.\n\nSe
creó `app/services/semantic/gemini_backend.py` y
`probar_gemini_semantico.py`. El backend:\n- consume
`EntradaSemantica`;\n- solicita salida JSON estructurada;\n- valida que
los `contenido_id` citados por el modelo pertenezcan realmente al lote
enviado;\n- descarta hallazgos sin evidencia válida;\n- construye la
identidad técnica DATOS independientemente del proveedor;\n- mantiene
reglas explícitas contra extrapolación, rankings, predicciones y
confusión entre mención y postura/preferencia.\n\nIncidencias
encontradas y diagnóstico:\n1. El schema abierto `metadata: dict[...]`
produjo `additionalProperties` no admitido por Gemini Developer API. Se
eliminó `metadata` del DTO de respuesta del LLM y DATOS conserva
`metadata=None` en su propio contrato.\n2. La primera credencial cargada
era un placeholder; se corrigió con una API key real.\n3.
`gemini-2.5-flash` fue rechazado por el proveedor como no disponible
para nuevos usuarios; se cambió el backend experimental al modelo
indicado por el propio servicio.\n4. La llamada posterior alcanzó
correctamente el modelo pero recibió `503 UNAVAILABLE` por alta demanda.
Esto se clasifica como indisponibilidad temporal del proveedor, no como
fallo de Ingesta ni pérdida de evidencia.\n\n### Decisión UX —
degradación elegante del análisis semántico\nUn error del proveedor
semántico **no debe romper la experiencia del usuario ni confundirse con
un fallo de Ingesta**. La evidencia ya cargada y normalizada permanece
preservada. DATOS debe traducir errores técnicos a estados comprensibles
y conservar diagnóstico detallado sólo para logs/operación.\n\nFlujo
conceptual:\n`text\nEvidencia guardada ✓\n   ↓\nNormalización ✓\n   ↓\nAnálisis semántico\n   ├── éxito → Resultado disponible ✓\n   └── indisponibilidad/cuota/configuración/error interno\n          ↓\n      Análisis pendiente / no completado ⚠\n          ↓\n      reintento seguro, sin recargar evidencia\n`\n\nReglas
aprobadas:\n- `503`/indisponibilidad temporal: mensaje amigable y
posibilidad de reintento.\n- `429`/cuota: informar limitación temporal
sin atribuir culpa al usuario.\n- autenticación/configuración del
proveedor: tratar como incidencia interna.\n- errores de
validación/procesamiento propios: conservar evidencia, registrar
diagnóstico y mostrar fallo controlado.\n- No exponer tracebacks,
claves, nombres internos innecesarios ni errores crudos del proveedor al
usuario final.\n- La UX habla de **DATOS / análisis semántico**; el
proveedor concreto es intercambiable y no forma parte de la identidad de
producto.\n- Reintentos automáticos y fallback multi-proveedor quedan
previstos, pero no se implementan antes de validar al menos un backend
semántico real.\n\n### Próximo experimento\nContinuar hasta obtener la
primera inferencia semántica real sobre una muestra controlada y no
representativa de 20 contenidos. Si Gemini continúa temporalmente
indisponible, evaluar un segundo `SemanticBackend` remoto con cuota
gratuita vigente y procesamiento por lotes. Antes de integrar cualquier
proveedor se debe verificar su disponibilidad, límites, contrato/API,
política de datos y compatibilidad con salida estructurada.\n\n**Nota:**
la muestra de 20 contenidos es exclusivamente técnica para validar
inferencia y trazabilidad. No representa a una población ni habilita
rankings, predicciones o conclusiones electorales.\n\n---\n\n**Última
actualización:** 24/09/2026 — checkpoint 8.1 / serie temporal real,
contratos semánticos ejecutables, backend Gemini experimental y decisión
de degradación elegante ante fallos del proveedor.\n

## 21. CHECKPOINT 8.2 — MOTOR SEMÁNTICO INTEGRADO, PERSISTENCIA Y CONSOLIDACIÓN AUTOMÁTICA

**Estado: INTEGRACIÓN PRODUCTIVA EN CURSO — 24/09/2026**

> Este checkpoint supersede las decisiones transitorias de 8.1 sobre no
> persistir resultados semánticos. La necesidad concreta quedó validada
> por costo de re-ejecución, auditoría, reanálisis y recuperación
> inmediata desde la UI.

### Inferencia semántica real validada

- Backend remoto operativo: `GeminiSemanticBackend` v0.1.0 con
  `gemini-3.5-flash-lite`.
- La clave `GEMINI_API_KEY` se mantiene por sesión de PowerShell durante
  desarrollo; no se persiste ni se expone en UI.
- Se completaron pruebas controladas sobre muestras heterogéneas y luego
  análisis completos de t1 y t2.
- t1: 325 contenidos semánticos, 13 lotes de hasta 25, 13/13
  completados.
- t2: 344 contenidos semánticos, 14 lotes, 14/14 completados.
- El warning de AFC observado en consola no impidió las ejecuciones.
- El prompt fue endurecido para no atribuir motivaciones psicológicas no
  explícitas y para conservar acusaciones, rumores o denuncias como
  expresiones/alegaciones de los participantes, no como hechos
  comprobados.

### Procesamiento por lotes y principio de conteo

Se implementó `SemanticBatchRunner` como capa independiente del
proveedor. Divide el corpus, conserva identidad/orden, permite aislar
fallos por lote y entrega resultados parciales al consolidator.

Principio aprobado y vigente:

``` text
El LLM interpreta; DATOS cuenta.
```

`SemanticConsolidator` V1 normaliza etiquetas, agrupa coincidencias
exactas normalizadas, conserva variantes y descripciones, deduplica
evidencia por `contenido_id`, conserva la evidencia de mayor confianza
cuando se repite y calcula cantidades/proporciones desde IDs únicos. No
suma frecuencias declaradas por el LLM.

### Persistencia semántica implementada

Se creó la entidad `ResultadoSemantico` con relación 1 Ingesta → 0..N
resultados semánticos, preservando reanálisis sucesivos.

Campos principales:

- `ingesta_id` con FK CASCADE;
- `contrato_version`;
- `backend_nombre`, `backend_version`, `modelo`;
- `estado`;
- `total_contenidos`, `total_lotes`;
- `metodo_consolidacion`;
- `error`;
- `resultado` JSONB;
- `metadata_analisis` JSONB;
- timestamps.

Migración aplicada: `dded2061ef1b_agrega_resultados_semanticos.py`, con
`dded2061ef1b (head)` verificado.

`ResultadoSemanticoService` implementa guardado y recuperación del
último resultado por Ingesta.

### Circuito integrado real

Se integró el análisis a la aplicación, eliminando la dependencia de
scripts manuales para el flujo de producto:

``` text
Evidencia persistida
    ↓
InterpretacionContextualService
    ↓
SemanticBatchRunner
    ↓
GeminiSemanticBackend
    ↓
SemanticConsolidator
    ↓
ResultadoSemantico → PostgreSQL
    ↓
API
    ↓
Frontend DATOS
```

Endpoints operativos:

- `GET /resultados-ingesta/{ingesta_id}/semantico`
- `POST /resultados-ingesta/{ingesta_id}/semantico/analizar`

El POST integrado sobre t1 completó 13/13 lotes y devolvió HTTP 200. El
GET posterior recuperó el resultado persistido desde PostgreSQL sin
volver a ejecutar Gemini.

### Integración frontend validada

El resultado semántico se incorporó dentro de la página existente de
Resultados de Ingesta; no se creó un dashboard paralelo.

Se preservan en la misma vista:

- resumen descriptivo;
- calidad y composición de evidencia;
- interpretación semántica;
- trazabilidad;
- explorador de evidencia original.

La sección semántica muestra las siete categorías técnicas actuales y
mantiene la advertencia de que los hallazgos no representan por sí
mismos personas, votos ni preferencias de una población.

Se corrigió el bug visual `NaN%`: el frontend calcula el porcentaje
determinísticamente como `cantidad_evidencias / total_contenidos * 100`.
La corrección quedó verificada en la UI: por ejemplo 25/325 → 7.7%,
83/325 → 25.5%.

### Decisión de producto sobre presentación

La vista actual de tarjetas se considera útil como capa
técnica/auditable, pero no como presentación final para un usuario
general.

Principio de producto aprobado:

``` text
El motor produce detalle técnico; DATOS produce comprensión.
```

Las siete categorías pueden mantenerse como contrato interno, mientras
la presentación final deberá traducirlas a preguntas humanas, por
ejemplo:

- ¿De qué se habla?
- ¿Quiénes aparecen?
- ¿Qué se está expresando?
- ¿Qué problemas, necesidades o demandas aparecen?

La UI final deberá priorizar síntesis comprensible y permitir abrir
`Ver evidencias` / `Ver detalle técnico`, sin perder trazabilidad.

### Problema confirmado: fragmentación semántica entre lotes

La prueba integrada confirmó que la normalización determinista V1 no
alcanza para variantes conceptuales o nominales producidas en lotes
distintos. Ejemplos observados incluyen variantes
ortográficas/nominativas de una misma entidad y formulaciones muy
próximas de temas, posturas, tonos e intenciones.

Se descarta explícitamente resolver esto mediante aliases manuales o
reglas específicas de un corpus. DATOS debe seguir siendo genérico y
autónomo.

Reglas aprobadas para la consolidación:

- ninguna persona, apodo, tema o corpus específico hardcodeado;
- equivalencia semántica no es lo mismo que relación o jerarquía;
- ante duda, no fusionar;
- una mención no se transforma en apoyo, rechazo, preferencia ni
  intención;
- acusaciones/rumores conservan su carácter de alegación;
- no rankings, ganadores ni predicciones electorales;
- la IA puede interpretar equivalencias; DATOS conserva autoridad sobre
  evidencia, deduplicación, cantidades y proporciones.

### `SemanticConsolidator` V2 preparado

Se definió que `SemanticConsolidator.consolidar(datos)` continuará
siendo el único contrato externo. El resto de DATOS no debe conocer dos
consolidaciones diferentes.

La versión preparada del `consolidator.py` realiza internamente:

1.  consolidación determinista inicial;
2.  detección semántica conservadora de equivalencias entre hallazgos
    estructurados;
3.  validación de IDs y grupos propuestos;
4.  fusión sólo de equivalencias aceptadas;
5.  unión y deduplicación de `contenido_id`;
6.  recálculo determinista de cantidades y proporciones;
7.  fallback a V1 si la consolidación semántica avanzada falla.

Las entidades se mantienen en orden alfabético para presentación
técnica, evitando que el orden se interprete como ranking.

### Estado exacto al cierre del 24/09/2026

- `NaN%`: CORREGIDO Y VERIFICADO EN FRONTEND.
- Resultado semántico t1 persistido anterior: sigue siendo el que
  muestra actualmente el GET.
- Nuevo `consolidator.py` V2: PREPARADO, todavía no validado mediante
  una nueva ejecución integrada desde frontend.
- El PDF de control posterior confirma que siguen visibles las variantes
  anteriores; esto no demuestra un fallo del V2, sino que el frontend
  cargó el último resultado ya persistido y no ofreció reanálisis.
- La arquitectura 0..N de `ResultadoSemantico` permite conservar la
  ejecución anterior y guardar una nueva sin borrar historia.

### Próximo paso exacto

Modificar únicamente `ResultadosIngestaPage.tsx` para ofrecer
`Analizar nuevamente` cuando ya existe un resultado semántico. El botón
debe reutilizar `analizarResultadoSemantico()` y ejecutar el POST real.

Luego:

1.  reanalizar t1 desde la UI;
2.  verificar ejecución de 13 lotes + consolidación semántica V2;
3.  comprobar reducción real de variantes y coherencia de
    cantidades/evidencias;
4.  sólo después diseñar la capa de presentación humana y gráficos
    simples.

No borrar el resultado semántico anterior ni reemplazarlo manualmente.
Cada reanálisis debe generar una nueva ejecución persistida y el GET
debe recuperar la más reciente.

------------------------------------------------------------------------

**Última actualización:** 24/09/2026 — checkpoint 8.2 / análisis
semántico real integrado y persistido, batching completo t1/t2, frontend
operativo, `NaN%` corregido, consolidación semántica automática V2
preparada y pendiente de validación mediante reanálisis desde UI.
\n\n---\n\n# CHECKPOINT 8.3 — 25/09/2026\n## Auditoría de Presentación
Contextual y cierre metodológico pendiente\n\n### Objetivo de esta
etapa\nSe auditó la discrepancia entre la clasificación contextual
generada por DATOS y una revisión directa de la evidencia original de
t1. El objetivo no fue ajustar DATOS a este corpus ni crear
aliases/reglas para candidatos concretos, sino identificar reglas
generales y reproducibles que permitan cerrar los informes finales con
mayor consistencia, exhaustividad y trazabilidad.\n\nSe mantiene
congelado el `SemanticConsolidator` V4 para este corpus. Las
correcciones derivadas de esta auditoría deben concentrarse en la capa
de **Presentación Contextual**, salvo que una prueba posterior demuestre
un defecto en otra capa.\n\n### Auditoría directa sobre t1 — caso Rita
Soria\nIngesta auditada:\n- `c9db1c31-45fa-4901-873e-c5c3a6da24b4`\n\nLa
consulta directa a PostgreSQL encontró **88 contenidos cuyo
`texto_original` contiene literalmente `Rita` o `Soria`**. Al cruzarlos
con los IDs que la Presentación Contextual había asignado a la opción
Rita Soria se obtuvo:\n- 88 menciones literales Rita/Soria;\n- 36
coincidencias recuperadas entre los IDs clasificados por DATOS;\n- 52
contenidos con Rita/Soria que no estaban asignados a esa opción mediante
ese cruce textual.\n\nLa Presentación Contextual original informaba 37
evidencias para Rita. La diferencia 37 vs. 36 se explica porque uno de
los 37 IDs clasificados no aparece en la búsqueda literal `Rita|Soria`;
debe inspeccionarse por ID antes de juzgarlo, porque puede tratarse de
una referencia contextual/indirecta válida.\n\nLa auditoría encontró
falsos negativos candidatos muy claros, incluyendo formulaciones
como:\n- `Voto a Rita Soria ...`;\n- `Voto Rita Soria ...`;\n-
`A Rita Soria obvio`;\n- `Rita Soria sin ninguna duda`;\n- numerosas
respuestas formadas únicamente por `Rita Soria`, `Rita` o variantes
ortográficas equivalentes.\n\nAl mismo tiempo, el conjunto de 52
contiene casos que **no deben clasificarse automáticamente** como
respuesta favorable a Rita: críticas, rechazo explícito, comparaciones
entre opciones, comentarios sobre quienes la votarían, evaluaciones de
varios candidatos y simples menciones. Por lo tanto, buscar nombres no
puede convertirse en el clasificador productivo. La búsqueda literal
sólo fue una herramienta de auditoría.\n\n### Regla general descubierta:
respuesta explícita vs. respuesta contextual\nSe identificó una regla
universalizable que debe incorporarse a la Presentación
Contextual:\n\n`text\nCuando el Marco contiene una pregunta con opciones explícitas,\nuna evidencia formada únicamente por una de esas opciones puede\nconstituir una respuesta contextual inequívoca.\n\nNo requiere necesariamente verbos como elegir, votar, preferir,\ncomprar, usar o apoyar.\n`\n\nEjemplo
abstracto:\n\n`text\nPregunta: ¿Cuál elegís? A / B / C\nRespuesta: B\n`\n\n`B`
puede ser una respuesta contextual válida aunque no diga `Elijo B`. Esto
debe distinguirse de una mera mención de B dentro de una
conversación.\n\nLa regla anterior es general y no debe implementarse
como alias o condición específica del corpus político utilizado para la
prueba.\n\n### Revisión de `SemanticBatchRunner`\nSe inspeccionó
`app/services/semantic/batch_runner.py`. No se encontró evidencia de
pérdida física de contenidos entre lotes.\n\nComportamiento
confirmado:\n- divide `entrada.contenidos` en lotes de tamaño
configurable;\n- ejecuta cada lote independientemente;\n- hace `append`
de cada `ResultadoLoteSemantico`;\n- conserva `contenido_ids` por
lote;\n- devuelve todos los resultados parciales;\n- no consolida ni
persiste por sí mismo.\n\nConclusión provisional: **el batching no está
borrando ni reemplazando resultados anteriores**. Debe mantenerse como
estrategia técnica, pero nunca como frontera conceptual del
corpus.\n\nPrincipio
obligatorio:\n\n`text\nProcesar por lotes puede fragmentar el cálculo,\npero nunca debe fragmentar, sustituir ni reducir el corpus.\n`\n\n###
Revisión de `_preparar_para_consolidacion`\nSe verificó que
`AnalisisSemanticoService._preparar_para_consolidacion()`:\n- serializa
todos los lotes;\n- conserva sus `contenido_ids`;\n- construye además
`evidencias_contexto` desde **todos los contenidos originales de
`entrada.contenidos`**, indexados por `contenido_id`.\n\nPor lo tanto,
el consolidador dispone de un índice transitorio completo de evidencia
original para resolver ambigüedades. No se encontró aquí la causa de los
contenidos omitidos por Presentación.\n\n### Revisión de
`generar_presentacion()`\nSe confirmó un dato decisivo: Presentación
**no depende solamente del material que sobrevivió a los hallazgos
semánticos**. Antes de llamar al provider vuelve a consultar PostgreSQL
por todos los `Contenido` de la ingesta y construye una lista con:\n-
`contenido_id`;\n- `tipo`;\n- `texto_original`.\n\nLuego envía al
`GeminiRelationProvider.interpretar_presentacion()`:\n1. Marco de
análisis;\n2. resultado semántico consolidado persistido;\n3. evidencia
original de la ingesta.\n\nEsto permite concluir que los contenidos
omitidos en el resultado contextual **seguían disponibles al momento de
generar la Presentación**. La causa principal auditada se desplaza, por
tanto, hacia el contrato de `interpretar_presentacion()` y las
validaciones posteriores.\n\n### Problema estructural 1 — contrato
contextual no exhaustivo\nEl prompt actual dice `Para cada evidencia`,
pero el JSON de salida sólo exige:\n- `opciones[].contenido_ids`;\n-
`no_clasificables`.\n\nNo existe una categoría `NO_RESPONDE` ni una
validación que obligue a explicar todos los IDs recibidos. En
consecuencia, el proveedor puede omitir evidencias sin violar el
esquema.\n\nEsto explica el déficit observado en t1:\n- 326 evidencias
disponibles informadas por Presentación;\n- 149 clasificables;\n- 114 no
clasificables;\n- 149 + 114 = 263;\n- **63 evidencias quedan sin estado
contextual explícito**.\n\nEste comportamiento está permitido por el
código actual y debe corregirse antes de considerar cerrados los
informes finales.\n\n### Problema estructural 2 — `NO_CLASIFICABLE`
mezcla situaciones distintas\nLa arquitectura actual no distingue
adecuadamente:\n- una evidencia que sí responde a la pregunta pero no
permite elegir una única opción;\n- una evidencia que directamente no
responde al Marco.\n\nEjemplos conceptuales:\n- `Ninguna` → responde,
pero no corresponde a una de las opciones propuestas;\n- `A o B` →
responde, pero es ambigua/múltiple;\n- publicidad o discusión ajena a la
pregunta → no responde.\n\nContrato propuesto para la próxima
corrección:\n\n`text\nRESPONDE_CLASIFICABLE(option)\nRESPONDE_NO_CLASIFICABLE(reason)\nNO_RESPONDE(reason)\nCONFLICTO\n`\n\n`CONFLICTO`
debe ser determinado/validado por DATOS cuando un mismo `contenido_id`
aparece asignado a más de una opción.\n\n### Problema estructural 3 —
conflicto de asignación resuelto por orden\nEn `generar_presentacion()`
el código actual mantiene `ids_clasificados` y, al procesar cada opción,
elimina IDs ya vistos. Esto produce un comportamiento **first-wins**: si
el provider propone la misma evidencia para dos opciones, queda
adjudicada a la primera opción recorrida.\n\nEsto es metodológicamente
incorrecto porque el orden del JSON no debe decidir la
clasificación.\n\nCorrección acordada para la próxima etapa:\n- detectar
previamente IDs presentes en más de una opción;\n- retirarlos de todas
las opciones;\n- marcarlos como `CONFLICTO` o respuesta ambigua;\n- no
incluirlos en el denominador de respuestas inequívocamente
clasificables.\n\n### Problema estructural 4 — uso demasiado restrictivo
de “explícitamente”\nEl prompt actual indica que sólo debe clasificarse
una respuesta cuando la evidencia permita hacerlo `explícitamente`. La
auditoría mostró que esta formulación puede producir tratamientos
inconsistentes de respuestas contextuales breves.\n\nRedacción
conceptual acordada para la
corrección:\n\n`text\nClasificá una evidencia respecto del Marco solamente cuando\nla relación entre la evidencia y el Marco permita determinar\nuna respuesta inequívoca.\n\nLa respuesta puede ser:\n- explícita por sí misma; o\n- contextual, cuando su significado como respuesta surge\n  inequívocamente de la pregunta y sus opciones.\n\nNo confundas una mera mención de una opción con una respuesta.\n`\n\nSe
conserva como regla
fundamental:\n\n`text\nmención ≠ apoyo ≠ preferencia ≠ elección\n`\n\n###
Invariante matemática que debe imponer DATOS\nLa exhaustividad no debe
quedar confiada al LLM. Python debe validar la salida del
proveedor.\n\nPara el universo de evidencias elegibles debe
cumplirse:\n\n`text\nRESPONDE_CLASIFICABLE\n+ RESPONDE_NO_CLASIFICABLE\n+ NO_RESPONDE\n+ CONFLICTO\n= TOTAL_EVIDENCIAS_ELEGIBLES\n`\n\nAdemás:\n-
cada `contenido_id` debe quedar exactamente en un estado;\n- las
categorías deben ser disjuntas;\n- ningún ID inventado puede sobrevivir
la validación;\n- ningún ID elegible puede desaparecer
silenciosamente;\n- las cantidades y proporciones continúan siendo
calculadas por DATOS, no por Gemini.\n\nDebe definirse explícitamente el
universo elegible. En t1 existen 326 contenidos y 325 contenidos
textuales analizados semánticamente; antes de implementar la invariante
se debe decidir de forma determinista si Presentación contextual trabaja
con los 325 textos elegibles o con otro subconjunto definido por reglas
técnicas explícitas. No debe quedar a criterio del proveedor.\n\n###
`GeminiRelationProvider.resolver()` y Consolidator V4\nNo se encontró
motivo en esta auditoría para modificar `resolver()` ni para volver a
ajustar `SemanticConsolidator` V4. La resolución de relaciones está
separada de la Presentación Contextual y su prompt indica que no debe
reanalizar el corpus.\n\nDecisión: **no retocar V4 con este corpus**. El
segundo corpus/cliente será la prueba posterior de
generalización.\n\n### Implicancias para el informe final\nLa
Presentación final acordada sigue siendo:\n1. `Resultado de la consulta`
— distribución de respuestas/preferencias explícitas o contextuales
inequívocas observadas en la evidencia;\n2. `¿Qué está pasando?` — 3 a 5
temas principales consolidados;\n3. `¿Qué dice la gente?` —
posturas/expresiones agrupadas y trazables;\n4.
`Temas que requieren atención` — emergentes/sensibles, sin convertir
alegaciones en hechos;\n5. `Evidencia` — acceso a contenidos
originales.\n\nEl gráfico contextual no debe titularse
`intención de voto`. Debe presentarse como resultado observado en esta
evidencia/captura, sin extrapolación poblacional. El orden de opciones
debe provenir del Marco/fuente y no ordenarse como ranking.\n\nLa
cantidad mostrada en bloques de presentación no debe confundirse con
prevalencia cuando sólo se enviaron/seleccionaron ejemplos. Si se desea
frecuencia real por tema, DATOS deberá reconstruirla determinísticamente
mediante la unión de los `contenido_id` de los hallazgos originales
correspondientes.\n\n### Correcciones exactas pendientes para la próxima
sesión\n1. Modificar **sólo la capa de Presentación Contextual** en
primera instancia.\n2. En `gemini_relation_provider.py`, reformular
`interpretar_presentacion()` para distinguir respuesta explícita,
respuesta contextual, respuesta no clasificable y no respuesta.\n3.
Hacer exhaustivo el contrato de salida para que toda evidencia elegible
tenga estado.\n4. En `analisis_semantico_service.py`, reemplazar
`first-wins` por detección determinista de conflictos.\n5. Validar
matemáticamente cobertura total, unicidad y disjunción de IDs.\n6.
Definir determinísticamente `evidencias_elegibles` antes de
invocar/validar al provider.\n7. Corregir lenguaje de presentación para
evitar `intención de voto` y expresiones equivalentes que excedan lo
observado.\n8. Regenerar **solamente Presentación de t1**, sin volver a
ejecutar los 13 batches ni modificar V4.\n9. Comprobar que el nuevo
resultado explique el 100% del universo elegible.\n10. Repetir auditoría
sobre Gastón y opciones de baja frecuencia (Gerardo, Soledad, Ignacio)
para medir falsos positivos/negativos sin tomar ninguna distribución
externa como verdad de referencia.\n11. Repetir Presentación sobre t2 y
verificar estabilidad metodológica entre capturas.\n12. Sólo después
cerrar UI/gráfico/informe final y evaluar persistencia de la
Presentación.\n\n### Criterio de éxito para cerrar informes\nLa capa
final podrá considerarse lista cuando:\n- ninguna evidencia elegible
quede sin estado;\n- ninguna evidencia se cuente en dos opciones;\n- las
respuestas contextuales inequívocas se reconozcan consistentemente;\n-
menciones, críticas y comparaciones no se conviertan automáticamente en
elección;\n- `ninguno`, múltiples opciones y otras respuestas válidas se
distingan de contenido ajeno al Marco;\n- cada cifra sea reproducible
desde `contenido_id`;\n- las proporciones sean calculadas
determinísticamente;\n- la presentación preserve temas emergentes fuera
del Marco;\n- el informe sea comprensible para el usuario sin perder
acceso a la evidencia y al detalle técnico.\n\n### Estado al cierre del
25/09/2026\n- Auditoría Rita/Soria: **REALIZADA**.\n- Pérdida física por
batching: **NO OBSERVADA** en `SemanticBatchRunner` ni en
`_preparar_para_consolidacion`.\n- Evidencia original disponible en
Presentación: **CONFIRMADO**.\n- Contrato contextual no exhaustivo:
**CONFIRMADO**.\n- 63 evidencias t1 sin estado contextual en la salida
actual: **CONFIRMADO por aritmética de la salida**.\n- `first-wins` ante
asignación múltiple: **CONFIRMADO EN CÓDIGO**.\n- Necesidad de reconocer
respuestas contextuales inequívocas: **CONFIRMADA POR AUDITORÍA**.\n-
Correcciones de código: **PENDIENTES; deliberadamente no aplicadas
hoy**.\n- `SemanticConsolidator` V4: **CONGELADO** para este corpus.\n-
Próximo objetivo: corregir Presentación Contextual y cerrar informes
finales con cobertura exhaustiva, trazabilidad y reglas
generales.\n\n---\n\n**Última actualización:** 25/09/2026 — checkpoint
8.3 / auditoría contextual t1 completada; batching descartado
provisionalmente como causa de pérdida de evidencia; falla de
exhaustividad y conflicto por orden localizada en Presentación
Contextual; reglas generales y plan de corrección documentados para la
próxima sesión.\n

## 20. CHECKPOINT 8.4 — MARCOS DE INTERPRETACIÓN POR ESCUCHA Y MARCO GENERAL DE PROYECTO

**Estado: ARQUITECTURA APROBADA — 26/09/2026**

### Separación definitiva de marcos

DATOS separa dos niveles de interpretación que no deben mezclarse ni
heredarse silenciosamente:

``` text
PROYECTO
├── marco_analisis = Marco General del Proyecto
│   └── se utiliza únicamente al cruzar/comparar T1, T2, T3...Tn
│
├── ESCUCHA T1
│   └── marco_analisis propio = Marco de interpretación T1
├── ESCUCHA T2
│   └── marco_analisis propio = Marco de interpretación T2
└── ESCUCHA Tn
    └── marco_analisis propio = Marco de interpretación Tn
```

Reglas obligatorias:

- La presentación individual de una Escucha usa exclusivamente el Marco
  propio de esa Escucha.
- `Proyecto.marco_analisis` NO se usa como fallback para una Escucha
  individual.
- Vincular una Escucha a un Proyecto NO cambia ni reemplaza su Marco de
  interpretación.
- Una Escucha sin Marco propio debe declararlo explícitamente; DATOS no
  debe heredar silenciosamente el Marco General del Proyecto.
- El Marco General del Proyecto queda reservado para la futura
  comparación/consolidación transversal de varias Escuchas
  (`T1 + T2 + T3 + ... + Tn`).
- El análisis semántico V4 de una Ingesta continúa siendo independiente
  de Escucha y Proyecto: describe qué contiene la evidencia.
- El Marco de la Escucha responde a cómo interpretar esa evidencia
  particular.
- El Marco General del Proyecto responde a cómo interpretar
  conjuntamente varias Escuchas relacionadas.

### Evidencia reutilizable y contexto inequívoco de presentación

Una misma evidencia/ContextoFuente puede estar vinculada a más de una
Escucha. Por ello, una presentación contextual no puede deducir su
Escucha mediante `EscuchaContexto.first()` ni por cualquier selección
implícita.

``` text
MISMA INGESTA / EVIDENCIA
        │
        ├── Escucha A → Marco A → Presentación A
        └── Escucha B → Marco B → Presentación B
```

La generación de presentación debe recibir o resolver de forma
inequívoca el `escucha_id` correspondiente. `ingesta_id` identifica la
evidencia; `escucha_id` identifica el contexto de interpretación
individual.

### Cambio mínimo aprobado

- Extender `Escucha` con un `marco_analisis` nullable (Marco de
  interpretación).
- Extender los schemas existentes de Escucha; reutilizar CRUD, PATCH y
  servicio actuales.
- No crear un `MarcoService`, tabla paralela ni endpoint CRUD específico
  si el mecanismo existente de Escucha cubre la actualización.
- Adaptar posteriormente `generar_presentacion()` para trabajar con la
  Escucha explícita y su Marco propio.
- Transportar posteriormente `escucha_id` por el frontend hasta
  Presentación/Informe.
- Mantener `Proyecto.marco_analisis` existente, redefinido
  funcionalmente como Marco General del Proyecto.

### Componentes congelados / fuera de alcance de este cambio

No modificar por este cambio:

- análisis semántico V4;
- `SemanticBatchRunner`;
- consolidación V4;
- persistencia de resultados semánticos;
- evidencia original ni `contenido_id`;
- controles exhaustivos de clasificación contextual ya validados;
- procesamiento por lotes append-only y preservación de evidencias
  aceptadas.

### Invariante de procesamiento por lotes

El análisis por lotes no puede borrar ni reemplazar contenido obtenido
en lotes anteriores. Cada salida debe permanecer atribuible a sus
`contenido_id`; la consolidación puede fusionar hallazgos, pero debe
preservar determinísticamente la unión de evidencias. La cobertura de
procesamiento y la cobertura de evidencias se controlan por separado.

### Orden de implementación aprobado

``` text
1. Escucha model + schemas
2. migración Alembic
3. validación backend / DB
4. transporte explícito de escucha_id a Presentación
5. editor de Marco de interpretación en frontend
6. prueba controlada individual
7. comparación T1/T2/T3...Tn con Marco General del Proyecto (etapa posterior)
```

**Regla central 8.4:**

``` text
V4 = qué contiene la evidencia
Marco de Escucha = cómo se interpreta esa evidencia particular
Marco General de Proyecto = cómo se interpretan conjuntamente varias Escuchas
```

------------------------------------------------------------------------

**Actualización 8.4:** 26/09/2026 — auditoría de modelo, schemas,
servicio, repositorio, router de Escucha y endpoint de presentación;
aprobada separación estricta entre Marco de Escucha y Marco General de
Proyecto.

# CHECKPOINT 8.5 — INGESTA MULTICANAL, INSTAGRAM Y TRAZABILIDAD DEL PARSER

**Actualización 8.5:** 28/09/2026

## Objetivo cerrado

Se extendió la arquitectura de ingesta PDF para admitir parsers
específicos por plataforma sin introducir condicionales crecientes en
`IngestaArchivoService`. Facebook permanece funcionalmente congelado y
la selección del parser se centraliza en el registry de `FuenteParser`.

``` text
IngestaArchivoService
        │
        ▼
   FuenteParser
        │
        ▼
 registry por canal
    ├── FACEBOOK  → FacebookPDFParser
    └── INSTAGRAM → InstagramPDFParser
```

Regla de arquitectura: cada parser concreto es responsable de su
identidad (`NOMBRE`, `VERSION`) y de la normalización propia del formato
de captura. `IngestaArchivoService` permanece agnóstico de la
plataforma.

## FuenteParser como dispatcher genérico

Ruta actual: `app/services/parsers/fuente_parser.py`

Registry PDF validado:

- Facebook → `FacebookPDFParser()`
- Instagram → `InstagramPDFParser()`

Identidades verificadas en ejecución:

``` text
Facebook: ('DATOS Facebook PDF Parser', '1.0')
Instagram: ('DATOS Instagram PDF Parser', '1.0')
```

`FuenteParser.obtener_identidad_parser_pdf(canal)` expone la identidad
del parser registrado sin agregar lógica específica de plataforma al
servicio de ingesta.

## Regresión Facebook — cerrada y congelada

La extracción de la lógica histórica de Facebook hacia
`app/analytics/parsers/facebook_pdf_parser.py` no alteró el resultado
del corpus de control.

Regresión T2 validada:

- 349 registros
- 29 páginas
- 298 autores únicos
- 26 respuestas
- 4 truncados
- 9 editados
- sin errores ni advertencias

Conclusión: refactor estructural aprobado; no modificar el parser
Facebook por el trabajo de Instagram.

## InstagramPDFParser v1 — validación del corpus actual

Archivo de captura de control: `martinmiguelporretti.pdf`, obtenido
mediante impresión directa a PDF de Instagram.

Resultado final del dry-run:

- 134 registros
- 23 páginas
- 101 autores únicos
- 32 registros clasificados como respuestas por la lógica v1
- 0 truncados
- 3 editados
- sin errores ni advertencias
- 0 contaminaciones detectadas de UI/footer en la auditoría realizada

Se corrigió únicamente una anomalía técnica de orden de texto producida
por la extracción PDF para los marcadores `· Editado`. La normalización
convierte variantes como `· Editado4 sem` a la forma esperada antes del
reconocimiento. No constituye ajuste semántico del corpus.

Interacciones observables auditadas en la captura:

- 87 registros con valor visible de `Me gusta`
- suma de valores visibles: 267
- máximo observado en un registro: 22

Regla metodológica: estos valores son interacciones visibles de la
captura. No equivalen a personas, apoyo político ni votos.

## Deuda estructural conocida del parser Instagram

El parser v1 queda cerrado para el corpus actual, pero NO se considera
resuelta todavía la relación jerárquica de respuestas de Instagram.

Pendientes explícitos:

- una mención inicial `@usuario` no demuestra por sí sola que el
  comentario sea una respuesta;
- pueden existir respuestas anidadas sin mención inicial;
- `responde_a` debe representar la mención visible independientemente de
  la clasificación estructural `COMENTARIO/RESPUESTA`;
- la futura relación padre-hijo debe aprovechar señales de
  anidamiento/UI cuando sean recuperables;
- evaluar deduplicación genérica de solapamientos en límites de página;
- decidir posteriormente si la publicación/caption debe persistirse como
  contenido `PUBLICACION`.

No ajustar estas reglas utilizando conclusiones políticas o semánticas
del corpus.

## Sanitización genérica para persistencia PostgreSQL

Durante la primera persistencia real de Instagram se detectó un error
PostgreSQL por caracteres NUL (`0x00`) presentes en texto extraído del
PDF.

La solución se implementó en `app/services/importador_fuente_service.py`
como normalización técnica y genérica previa a persistencia:

- `_sanitizar_texto_bd(...)` elimina `\x00` de campos de texto;
- `_sanitizar_json_bd(...)` elimina recursivamente `\x00` de strings
  dentro de dict/list/tuple destinados a JSON;
- se sanitizan autor visible, texto original, fecha visible,
  `responde_a_visible` y `metadata_original`.

La corrección fue guardada y validada funcionalmente mediante una
ingesta completa. No modifica significado semántico ni reglas
específicas de Instagram.

## Ingesta Instagram productiva validada

Ingesta: `5fbd5d22-38bc-430c-a763-70493aa265ba`

Archivo: `martinmiguelporretti.pdf`

Estado final:

``` text
COMPLETADA
134 registros
DATOS Instagram PDF Parser · 1.0
```

La coincidencia exacta de 134 registros entre dry-run e ingesta
productiva confirma que el parser Instagram procesó la captura esperada
y que la persistencia completó el flujo.

## Corrección de identidad del parser en IngestaArchivoService

Se detectó que `app/services/ingesta_archivo_service.py` conservaba
metadata histórica hardcodeada:

``` text
DATOS Facebook PDF Parser · 1.0
```

para toda ingesta PDF, aunque el dispatcher ejecutara correctamente otro
parser.

Se eliminó esa dependencia. El servicio ahora obtiene antes de crear la
ingesta:

``` python
parser_nombre, parser_version = (
    self.parser.obtener_identidad_parser_pdf(
        fuente.canal
    )
)
```

y persiste:

``` python
parser=parser_nombre,
parser_version=parser_version,
```

Las constantes de clase `PARSER_NOMBRE` / `PARSER_VERSION` hardcodeadas
a Facebook quedaron eliminadas.

Invariante resultante:

``` text
Fuente.canal
   → FuenteParser registry
   → parser concreto
   → NOMBRE / VERSION
   → Ingesta.parser / parser_version
```

Agregar una plataforma futura no debe requerir un
`if FACEBOOK / INSTAGRAM / X / ...` en `IngestaArchivoService`.

## Corrección histórica de metadata de la ingesta existente

La ingesta Instagram productiva había quedado inicialmente etiquetada
como `DATOS Facebook PDF Parser · 1.0` debido al hardcode anterior. Se
corrigió únicamente la metadata de la fila existente:

``` text
5fbd5d22-38bc-430c-a763-70493aa265ba
martinmiguelporretti.pdf
DATOS Instagram PDF Parser
1.0
134
COMPLETADA
```

No se reimportó el PDF y no se modificaron los 134 contenidos, actores,
hash ni evidencia almacenada.

## Eliminación segura de ingestas vacías y limpieza física

Se incorporó eliminación controlada de ingestas únicamente cuando
`cantidad_registros == 0`.

Backend:

- `IngestaService.eliminar_vacia(...)` rechaza con 409 una ingesta con
  registros;
- `IngestaRepository.eliminar(...)` realiza delete + commit;
- `DELETE /ingestas/{ingesta_id}` verifica acceso al cliente antes de
  eliminar;
- tras borrar la fila se intenta eliminar exclusivamente el directorio
  físico cuyo nombre coincide exactamente con el UUID de la ingesta;
- un fallo de limpieza física posterior al borrado de DB no genera un
  falso error HTTP.

Frontend:

- acción DELETE incorporada en API;
- botón de eliminación visible únicamente para ingestas con cero
  registros;
- confirmación previa y recarga del contexto.

Dos ingestas fallidas/vacías de las primeras pruebas de Instagram fueron
eliminadas. También se limpiaron sus directorios huérfanos. Las ingestas
válidas con registros permanecen protegidas.

## Estado al cierre 8.5

CERRADO:

- dispatcher multicanal PDF;
- regresión Facebook;
- InstagramPDFParser v1 para el corpus actual;
- sanitización NUL previa a PostgreSQL;
- ingesta productiva Instagram de 134 registros;
- identidad dinámica de parser en nuevas ingestas;
- corrección de metadata de la ingesta Instagram existente;
- DELETE seguro para ingestas vacías + limpieza física acotada.

PENDIENTE / NO CONFUNDIR CON BUGS CERRADOS:

- mejorar jerarquía real comentario/respuesta de Instagram;
- resolver posibles solapamientos de página de forma genérica;
- decidir persistencia de caption/publicación;
- continuar luego con análisis/presentación de esta evidencia según el
  flujo DATOS.

**Regla central 8.5:**

``` text
El canal selecciona el parser.
El parser declara su identidad.
La ingesta registra esa identidad.
El importador persiste un contrato normalizado y agnóstico del canal.
La evidencia nunca se reinterpreta para corregir metadata técnica.
```

------------------------------------------------------------------------

## CHECKPOINT 8.6 — INSTAGRAM: REPARACIÓN DE PERSISTENCIA DE AUTOR/TEXTO (2026-09-28)

### Incidente detectado en Resultados

Tras completar correctamente la ingesta Instagram
`5fbd5d22-38bc-430c-a763-70493aa265ba` (`martinmiguelporretti.pdf`, 134
registros, estado COMPLETADA), la pantalla de Resultados mostraba una
contradicción:

- 134 contenidos recuperados.
- 101 actores únicos.
- 102 comentarios y 32 respuestas.
- 87 registros con interacción visible; total visible normalizado 267.
- Parser correctamente identificado como
  `DATOS Instagram PDF Parser · 1.0`.
- Pero cobertura: `Texto recuperado 0%` y `Autor identificado 0%`.
- En Evidencia del contexto cada fila aparecía como
  `Autor no identificado` y `Sin texto recuperado`, aunque sí conservaba
  tipo, `responde_a`, fecha visible, interacción y confianza.

### Diagnóstico confirmado

Consulta directa a PostgreSQL sobre los primeros contenidos de la
ingesta confirmó:

- `autor_visible_original = NULL`
- `texto_original = NULL`
- `responde_a_visible` sí persistido cuando correspondía.

El problema NO estaba en el frontend.

Se volvió a ejecutar `InstagramPDFParser` sobre el `original.pdf`
almacenado, sin escritura en base. Resultado:

- 134 registros exactos.
- autores presentes en el parser.
- textos presentes en el parser (salvo dos registros sin cuerpo
  textual).
- ejemplos iniciales recuperados correctamente: `al.ejandra9275`,
  `losada_g`, `junior_solari`, `silvia_anaflores`,
  `martinmiguelporretti` con sus respectivos textos.

Por lo tanto:

`InstagramPDFParser -> OK`

`ResultadoParseo -> OK`

`ImportadorFuenteService / construcción de Contenido -> BUG`

### Causa raíz

En `app/services/importador_fuente_service.py` ya se
calculaban/sanitizaban las variables:

- `autor_visible`
- `texto_original`
- `fecha_visible`
- `responde_a_visible`

pero el constructor `Contenido(...)` omitía por completo:

- `autor_visible_original`
- `texto_original`

Además `responde_a_visible` seguía tomando directamente
`registro.get("responde_a")` en lugar de la variable ya sanitizada.

### Corrección permanente

El constructor `Contenido(...)` quedó corregido para persistir:

``` python
autor_visible_original=(
    autor_visible or None
),
texto_original=(
    texto_original or None
),
responde_a_visible=(
    responde_a_visible or None
),
```

Se mantiene la sanitización genérica de NUL (`\x00`) previa a
PostgreSQL. Esta corrección aplica a futuras ingestas sin introducir
lógica específica de Instagram.

### Reparación de la ingesta existente

No se borró ni reimportó la ingesta productiva.

Se verificó que los 134 `Contenido` existentes conservaban en
`metadata_original["registro_importacion"]` una correspondencia
determinista completa:

- 134 contenidos.
- 134 con `registro_importacion`.
- 134 valores únicos.
- rango completo 1..134.
- ningún faltante.

Se volvió a parsear el `original.pdf` y se repararon IN SITU únicamente:

- `autor_visible_original`
- `texto_original`

emparejando registro parseado N con
`Contenido.metadata_original["registro_importacion"] == N`.

No se modificaron UUID, actores, tipos, respuestas, interacciones,
confianza, metadata, archivo ni identidad de la ingesta.

Resultado de reparación:

- `REPARADOS: 134`
- `CON AUTOR: 134`
- `CON TEXTO: 132`

Los dos registros sin texto se mantienen sin inventar contenido; deben
inspeccionarse aparte para determinar si son observaciones legítimas sin
cuerpo textual. No reabrir el parser por este dato sin evidencia
adicional.

### Verificación visual

Tras refrescar Resultados, la interfaz muestra correctamente:

- autores reales;
- textos originales;
- tipo COMENTARIO/RESPUESTA;
- destinatario visible de respuestas;
- fecha visible;
- interacciones visibles;
- confianza de extracción;
- 134 de 134 contenidos.

El incidente de `Autor no identificado / Sin texto recuperado` queda
RESUELTO.

### Estado al cierre 8.6

- Instagram parser: operativo para el corpus actual, 134 registros.
- Identidad parser: `DATOS Instagram PDF Parser · 1.0` corregida en
  código y en la ingesta existente.
- Persistencia NUL: sanitización genérica activa.
- Persistencia autor/texto: causa raíz corregida.
- Ingesta existente: reparada sin reimportación y sin pérdida de IDs.
- Próximo paso funcional: revisar el flujo/botón `Analizar evidencia`
  sobre esta ingesta Instagram ya reparada.
- Mantener pendientes estructurales previamente documentados
  (clasificación de replies por @mention, nesting visual, posible
  PUBLICACION/caption, overlap de páginas) separados de este incidente
  ya cerrado.

# CHECKPOINT 8.7 — PLAN DE INFORME ADAPTATIVO Y REGLA DE 0 LLAMADAS REDUNDANTES A IA

**Actualización 8.7:** 29/09/2026

## Objetivo

Se incorpora una capa analítica de planificación del informe contextual
sin alterar el análisis semántico V4, la clasificación contextual
persistida ni los casos cerrados ya estabilizados. La capa se ubica en
`app/analytics/reporting/`, separando lógica analítica de
orquestación/persistencia en `app/services/`.

``` text
Evidencia
   ↓
V4 — análisis universal persistido
   ↓
Marco de Escucha + clasificación contextual persistida
   ↓
PlanInformeContextual
   ↓
componentes del informe
   ↓
renderer / informe final
```

## PlanInformeContextual V1

Ruta: `app/analytics/reporting/plan_informe_contextual.py`.

Responsabilidad: decidir qué tipo de lectura y qué componentes de
presentación corresponden a partir del Marco interpretado y de los
resultados ya calculados. No modifica evidencia, no ejecuta V4, no
reclasifica contenidos, no recalcula el resultado contextual, no
persiste resultados y no genera gráficos.

Golden cases validados:

- estructura `CERRADA` con categorías → `DISTRIBUCION_CATEGORICA`;
  cantidades y proporciones habilitadas con base metodológica explícita.
- estructura `ABIERTA` → `OPINION_ABIERTA`; cantidades habilitadas,
  proporciones no protagonistas; componentes previstos: resumen
  ejecutivo, cobertura, mapa de posiciones, argumentos, tensiones,
  problemas/necesidades, emergentes, evidencias y metodología.

La decisión no depende del canal. Facebook e Instagram atraviesan el
mismo motor; el tipo de informe deriva de la estructura analítica y del
Marco, no de plantillas específicas por red social.

## Regla central — 0 llamadas redundantes a la IA

**Principio obligatorio:** una apertura o regeneración de un informe no
debe volver a solicitar a un modelo de IA información que DATOS ya tenga
persistida o pueda derivar determinísticamente de resultados existentes.

Orden obligatorio de resolución:

1.  reutilizar resultados V4 persistidos;
2.  reutilizar interpretación del Marco y clasificaciones contextuales
    persistidas;
3.  calcular con Python/reglas determinísticas todo lo derivable:
    cobertura, conteos, proporciones válidas, agrupaciones, ordenamiento
    y selección de componentes;
4.  consultar IA únicamente para una operación interpretativa nueva que
    no pueda derivarse de V4 + Presentación Contextual + evidencia ya
    procesada;
5.  cuando una nueva operación de IA sea realmente necesaria, preferir
    una ejecución integrada, trazable, versionada y persistible antes
    que múltiples llamadas independientes por componente;
6.  las reaperturas posteriores deben reutilizar el resultado persistido
    y tender a **0 nuevas llamadas a IA**.

Queda prohibido usar llamadas separadas y redundantes para generar,
sobre la misma evidencia ya procesada, posiciones, argumentos,
tensiones, emergentes y resumen si esos productos pueden derivarse del
análisis existente o resolverse en una única operación analítica
necesaria.

La IA interpreta cuando aporta información nueva; DATOS conserva el
control de validación, trazabilidad, conteo, metodología y
reutilización.

## Invariantes preservados

- V4 continúa respondiendo qué contiene la evidencia y permanece
  independiente de Escucha/Proyecto.
- El Marco propio de la Escucha continúa determinando cómo se interpreta
  esa evidencia particular.
- `PresentacionContextual` y sus checkpoints/reanudación no se
  reemplazan.
- Las categorías cerradas ya validadas no se reinterpretan ni se
  sobrescriben desde el Plan de Informe.
- No se fabrican categorías para forzar gráficos en estructuras
  abiertas.
- Porcentajes, promedios o distribuciones sólo pueden mostrarse con
  universo/base/denominador metodológicamente definidos.
- Los hallazgos deben permanecer trazables a evidencia real mediante
  `contenido_id`.

## Estado de prueba

- Caso cerrado de Facebook: informe existente preservado; distribución
  categórica, cantidades, proporciones y cobertura continúan operativas.
- Caso abierto de Instagram: endpoint de presentación validado HTTP 200
  y ejecución rápida por reutilización de resultados;
  `PlanInformeContextual V1` devolvió `OPINION_ABIERTA`, estructura
  `ABIERTA`, proporciones no protagonistas y componentes analíticos
  abiertos.

## Próximo foco aprobado

Cerrar el **informe final para usuario** aprovechando primero los datos
ya disponibles. La prioridad deja de ser agregar nuevas llamadas o
nuevas capas de IA y pasa a ser componer un informe útil, llamativo,
trazable y eficiente a partir de V4 + Presentación Contextual + Plan de
Informe.

# CHECKPOINT 8.8 — CONSOLIDACIÓN SEMÁNTICA GLOBAL Y LECTURA ANALÍTICA TRAZABLE

**Actualización 8.8:** 30/09/2026

## Objetivo

Cerrar el faltante cualitativo del informe final sin introducir una
llamada posterior exclusiva para “fabricar conclusiones”. La lectura
analítica general pasa a producirse durante la propia consolidación
semántica global de V4, permanece independiente del Marco de Escucha y
se persiste junto al resultado semántico para reutilización posterior.

## Cambios implementados

Se actualizaron los contratos y la consolidación semántica en:

- `app/services/semantic/relation_provider.py`
- `app/services/semantic/gemini_relation_provider.py`
- `app/services/semantic/consolidator.py`

La consolidación relacional deja de resolverse mediante múltiples
llamadas independientes por categoría y pasa a una resolución global
integrada. En esa misma respuesta se solicita y valida
`lectura_analitica`, con los siguientes componentes:

- `sintesis_general`
- `conclusiones`
- `argumentos`
- `tensiones`
- `advertencias`

Las conclusiones, argumentos y tensiones deben conservar trazabilidad
mediante `contenido_id`; DATOS valida que los IDs referenciados
pertenezcan a la evidencia disponible. Una salida sin evidencia válida
no debe aceptarse como hallazgo trazable. Las advertencias metodológicas
pueden no estar asociadas a un comentario particular.

No se fusionan automáticamente relaciones `INCIERTO`. La IA propone
relaciones semánticas; DATOS mantiene el control de validación, fusión,
conteo y persistencia.

## Incidente de JSON global y corrección 1.2.1

La primera prueba de consolidación global procesó correctamente los seis
lotes de la ingesta Instagram, pero la respuesta global del proveedor no
pudo parsearse como JSON. El sistema conservó correctamente la
consolidación determinista como fallback y registró el error sin perder
el análisis por lotes.

Se corrigió `gemini_relation_provider.py` y la versión del proveedor
quedó en `1.2.1`:

- parser JSON más tolerante a wrappers técnicos y fences Markdown;
- extracción acotada del objeto entre el primer `{` y el último `}`
  cuando existe texto envolvente;
- no se intenta completar ni “reparar” JSON truncado;
- diagnóstico de longitud y `finish_reason` sin imprimir el cuerpo
  completo ni comentarios;
- payload global compactado para reducir tokens de entrada.

La traza incorporada es:

``` text
[GEMINI][JSON] longitud=... finish_reason=...
```

## Validación productiva — caso Instagram / Enduro Pinamar

Ingesta validada:

`5fbd5d22-38bc-430c-a763-70493aa265ba`

Resultado de la nueva ejecución:

- 132 contenidos analizados.
- 6/6 lotes completados.
- respuesta global: `longitud=6073`.
- `finish_reason=FinishReason.STOP`, por lo que la generación terminó
  normalmente y no por corte de tokens.
- endpoint `POST /semantico/analizar`: HTTP 200.
- estado persistido: `ANALIZADO`.
- método persistido: `SEMANTICA_RELACIONAL_GLOBAL_V5`.
- `lectura_analitica` persistida y no vacía.
- relaciones semánticas globales persistidas.

La lectura resultante ya no es un contador. Sintetiza, con evidencia
trazable, ejes observados en la conversación como el conflicto entre
conservación ambiental y actividad económica/turística, la discusión
sobre la ubicación del evento, argumentos y contraargumentos, tensiones
y formas de confrontación presentes en los comentarios.

## Regla de redacción y seguridad metodológica

La lectura analítica describe lo expresado en la evidencia; no convierte
afirmaciones de usuarios en hechos verificados. Especialmente ante
acusaciones, motivaciones atribuidas a autoridades, daños no verificados
o contenido político, el informe debe usar formulaciones del tipo:

- “En la conversación analizada…”
- “Los comentarios críticos sostienen…”
- “Una postura expresada plantea…”

No adoptar como conclusión propia una acusación, causalidad o motivación
que sólo provenga de comentarios.

## Coste y reutilización

Este checkpoint NO significa que toda la ingesta se resuelva
literalmente con una única petición al proveedor: el análisis inicial
continúa procesándose por lotes. Sí elimina la necesidad de una llamada
posterior exclusiva para generar el cierre y reduce la consolidación
relacional a una resolución global integrada que produce también la
lectura analítica.

Una vez persistido el resultado, reabrir el informe debe reutilizarlo y
tender a 0 nuevas llamadas de IA, de acuerdo con la regla del checkpoint
8.7.

## Estado al cierre 8.8

- Consolidación semántica global: OPERATIVA.
- Fallback determinista ante fallo del proveedor: preservado.
- Parser global JSON 1.2.1: VALIDADO con `FinishReason.STOP`.
- Lectura analítica general: PERSISTIDA y TRAZABLE.
- Independencia de V4 respecto del Marco: preservada.
- No volver a ejecutar la ingesta Enduro sólo para validar este
  checkpoint.
- No agregar nuevas capas de IA antes de cerrar la presentación final.

## Próximo foco aprobado

Integrar `lectura_analitica` en `InformeEscucha` junto con el resultado
del Marco y `PlanInformeContextual`, reemplazando el cierre basado en
contadores por una presentación final orientada al usuario:

1.  resultado contra el Marco de análisis;
2.  bloque destacado “Lectura de la conversación”;
3.  claves analíticas compactas;
4.  argumentos y tensiones relevantes;
5.  evidencias representativas con acceso al comentario original;
6.  metodología compacta;
7.  CSS de pantalla/impresión y PDF más atractivo, evitando páginas
    vacías y cortes innecesarios.

La prioridad inmediata es UX/informe/CSS. No ampliar IA salvo que
aparezca una necesidad analítica nueva y demostrable.

# CHECKPOINT 8.9 — PROYECTO, CONTEXTO INICIAL Y PLANIFICADOR MULTIPROVEEDOR

**Actualización 8.9:** 02/10/2026

## Objetivo

Extender DATOS desde el informe individual de Escucha hacia una
arquitectura centrada en Proyecto, incorporando un Contexto Inicial
trazable (T0 funcional) y un Planificador inteligente de investigación
con proveedores de IA intercambiables y fallback controlado.

## Estado del informe de Escucha

- `InformeEscucha` C5: CERRADO.
- Impresión formal: sidebar oculto mediante CSS de impresión y acciones
  del informe ocultas con `.informe-escucha-page__acciones`.
- Se mantiene el botón de impresión desde la UI como camino principal.
- El informe individual de Escucha permanece autónomo; el Proyecto lo
  integra, no lo concatena.

## Arquitectura de Proyecto acordada

El Proyecto pasa a ser la unidad operativa central de DATOS. Flujo
objetivo:

``` text
Dashboard
→ Proyecto
  → Contexto inicial / Marco general
  → Trabajos y evidencias (Escuchas, Encuestas, documentos, fuentes)
  → Línea de tiempo / evolución
  → Análisis integrado
  → Informe de Proyecto
```

Se preservan los invariantes existentes: V4 describe qué contiene la
evidencia; el Marco de Escucha define cómo interpretar esa evidencia
particular; el Marco de Proyecto opera a nivel transversal y no es
fallback. La misma evidencia puede participar en distintos contextos sin
perder su origen.

## Regla temporal T0 / T1…Tn

- T0 se define funcionalmente como **Estado de conocimiento inicial del
  Proyecto**.
- T0 no se sobrescribe cuando aparece información nueva.
- La evidencia histórica puede ser anterior a la creación del Proyecto.
- T1…Tn serán estados/cortes analíticos, no cada operación técnica.
- No se crea todavía una tabla genérica de `Tiempos`; la regla funcional
  para nuevos cortes se resolverá cuando se implemente evolución.
- Comparación estricta sólo cuando instrumentos/universos/bases sean
  suficientemente comparables. Entre fuentes heterogéneas, la evolución
  se expresa de forma contextual (aparece, persiste, cambia, pierde
  presencia, contradice, etc.) sin fabricar series porcentuales.

## Contexto Inicial del Proyecto — P2

Se implementó `ContextoInicialProyecto` como entidad separada y
versionable conceptualmente. Estados actuales: `BORRADOR` y `APROBADO`.
La aprobación humana convierte funcionalmente el contexto en T0; generar
no equivale a aprobar.

Modelo principal: `app/models/contexto_inicial_proyecto.py`.

Se implementaron schemas, repository, service y API con operaciones de
obtener por Proyecto, crear, editar y aprobar. La aprobación de
contextos incompletos todavía requiere una validación de negocio más
estricta y queda pendiente antes de producción.

Proyecto piloto creado:

- Proyecto: `Rita Soria`
- proyecto_id: `f7975528-7872-430e-bbb1-d2fbc589b345`
- Contexto Inicial id: `4be0f594-7e89-4646-aeea-a05d92c97788`
- estado actual: `BORRADOR`
- ámbito configurado: `Villa Cura Brochero, Córdoba, Argentina`
- `sintesis`: null hasta realizar investigación real y revisión humana.

## Fuentes y Hallazgos del Contexto Inicial — P2.3

Se decidió NO reutilizar directamente `Fuente` de Escucha para las
fuentes documentales del Contexto Inicial. Una fuente operacional de
Escucha y una fuente documental de contexto pueden compartir
URL/plataforma, pero cumplen roles epistemológicos diferentes.

Nuevos modelos:

- `FuenteContextoProyecto`
- `HallazgoContextoProyecto`
- tabla N:M `hallazgo_fuente_contexto`

Los Hallazgos pueden estar respaldados por múltiples Fuentes y una
Fuente puede respaldar múltiples Hallazgos. Los hallazgos sin fuente
sólo pueden representar vacíos/incertidumbres y no deben presentarse
posteriormente como hechos documentados.

Se implementaron schemas, repositories, services y API bajo
`/conocimiento-contexto-proyecto`. Se validó creación, persistencia,
lectura y relación N:M. Los registros temporales de prueba fueron
eliminados y el Contexto de Rita quedó limpio antes de iniciar la
investigación real.

Migraciones aplicadas:

- `8071299c022d`: Contexto Inicial de Proyecto.
- `7809736f6f1a`: Fuentes, Hallazgos y relación N:M.

## Plan de Investigación del Contexto — P2.4

Se incorporó `PlanInvestigacionContexto` como entidad propia, asociada
en plural a `ContextoInicialProyecto` para conservar historial en lugar
de sobrescribir planes anteriores.

Campos actuales del plan:

- `estado`
- `objetivo`
- `preguntas`
- `ejes`
- `criterios_fuente`
- `exclusiones`
- `creado_en`

Migración aplicada:

- `eca71fab02ba`: agrega `planes_investigacion_contexto`.

Contrato de entrada/salida:

``` text
PlanificadorContextoInput
(objeto + ámbito + propósito, cargados desde DB por DATOS)
        ↓
Planificador
        ↓
PropuestaPlanInvestigacion
(objetivo + preguntas + ejes + criterios_fuente + exclusiones)
```

El modelo de IA nunca decide `contexto_id`, id, estado ni fecha. El
Planificador sólo decide QUÉ conviene investigar; no busca fuentes, no
produce hallazgos y no sintetiza el contexto.

## Planificador multiproveedor — P2.4.3

Se abandonó el acoplamiento directo a un único proveedor. Se implementó
un contrato común y selector con fallback controlado.

Archivos incorporados/ajustados:

- `app/services/planificador_contexto_provider.py`
- `app/services/planificador_contexto_openai.py`
- `app/services/planificador_contexto_gemini.py`
- `app/services/planificador_contexto_selector.py`
- `app/services/planificador_contexto_service.py`

`PlanificadorProvider` define:

- `nombre`
- `modelo`
- `esta_configurado()`
- `generar(entrada)`

`PlanificadorNoDisponibleError` identifica indisponibilidad que sí
permite fallback (por ejemplo proveedor no configurado o indisponible).
El selector NO captura indiscriminadamente `Exception`: errores de
contrato, validación o bugs internos no deben ocultarse saltando
silenciosamente a otro proveedor.

Prioridad actual configurada en el Service:

``` text
1. GeminiPlanificadorContexto
2. OpenAIPlanificadorContexto
```

El orden de prioridad pertenece a la composición del Service, no al
selector. Esto permite incorporar posteriormente Qwen, DeepSeek u otros
proveedores sin modificar el contrato central. OpenAI deja de impedir el
arranque cuando no existe `OPENAI_API_KEY`; simplemente queda no
configurado.

Si ningún proveedor puede generar el plan, el Service devuelve
indisponibilidad controlada HTTP 503 en lugar de dejar colgada la
plataforma.

El mock determinista se conserva como herramienta de desarrollo, pero ya
no participa del flujo normal.

## Primera validación inteligente de punta a punta

Se ejecutó una única generación real sobre el Contexto Inicial de Rita.
El selector utilizó Gemini, proveedor disponible en el entorno, y
persistió correctamente un nuevo Plan en estado `BORRADOR`.

Plan generado:

- id: `248c7b6f-52a2-48c9-9ee4-a6566ca79414`
- contexto_id: `4be0f594-7e89-4646-aeea-a05d92c97788`
- creado_en: `2026-10-02T20:47:59.995342-03:00`

La propuesta fue específica al objeto, ámbito y propósito: planteó
investigar antecedentes públicos/profesionales, roles institucionales,
declaraciones/documentos y vínculos institucionales; definió ejes y
criterios de fuente; y excluyó rumores, inferencias electorales/futuras
e información privada ajena al ámbito público. El plan no afirmó esos
antecedentes como hechos: formuló preguntas de investigación.

Esto valida el circuito:

``` text
ContextoInicialProyecto
→ construir entrada desde DB
→ selector multiproveedor
→ Gemini
→ PropuestaPlanInvestigacion validada
→ PlanInvestigacionContexto BORRADOR
→ PostgreSQL
```

## Pendiente inmediato al retomar

Antes de implementar el Investigador, completar trazabilidad mínima del
Plan persistiendo qué motor produjo cada resultado. Agregar al
modelo/schema/migración/service, como mínimo:

``` text
proveedor
modelo
```

y poblarlos desde el `PlanificadorProvider` devuelto por el selector. No
agregar todavía una megaestructura de auditoría, costos o tokens.
Evaluar posteriormente versión de generador/prompt cuando exista una
necesidad real.

Después de cerrar esa trazabilidad, continuar con el **Investigador de
Contexto**:

1.  tomar el Plan aprobado/revisado;
2.  buscar fuentes públicas;
3.  preservar procedencia y fecha de consulta/publicación;
4.  extraer hallazgos trazables;
5.  mantener contradicciones, vacíos e incertidumbres;
6.  recién después sintetizar el Contexto Inicial;
7.  revisión humana;
8.  aprobación → T0.

## Deudas conscientes antes de producción

- Definir lifecycle/regeneración de Planes (el actual se resuelve por
  último `creado_en`).
- Persistir proveedor/modelo del Plan.
- Reforzar provenance de fuentes/hallazgos antes del Investigador real
  (snapshot/raw, hash, consulta, agente/modelo cuando corresponda).
- Evitar aprobación de Contexto Inicial vacío/incompleto.
- Revisar consistencia timezone en servicios que aún usan
  `datetime.now()` sin timezone explícito.
- Mantener principio de 0 llamadas redundantes: reutilizar planes,
  hallazgos y síntesis persistidos cuando no cambió la evidencia/estado.

## Estado al cierre 02/10/2026

- Proyecto como unidad operativa: DISEÑO DEFINIDO / implementación V1 en
  curso.
- Contexto Inicial: OPERATIVO en backend, Rita en BORRADOR.
- Fuentes/Hallazgos de Contexto: CRUD mínimo y trazabilidad N:M
  VALIDADA.
- Plan de Investigación: MODELO/API/PERSISTENCIA OPERATIVOS.
- Planificador mock: VALIDADO y conservado sólo para desarrollo.
- Contrato multiproveedor: OPERATIVO.
- Gemini Planificador: OPERATIVO.
- OpenAI Planificador: integrado como fallback, actualmente no requerido
  para la prueba.
- Selector/fallback: OPERATIVO; indisponibilidad total → HTTP 503.
- Primera generación inteligente: VALIDADA y PERSISTIDA.
- Próximo checkpoint: trazabilidad `proveedor/modelo` → Investigador de
  Contexto.

------------------------------------------------------------------------

# CHECKPOINT 9.0 — 03/10/2026

## Proyecto → Contexto Inicial → Investigación documental → T0

Este checkpoint actualiza y reemplaza como referencia operativa al
cierre del checkpoint 8.9. Todo lo validado previamente se conserva
salvo contradicción explícita con esta sección.

## 1. Norte funcional confirmado

DATOS Intelligence se organiza alrededor del **Proyecto** como unidad
operativa central.

El circuito objetivo confirmado es:

``` text
Proyecto
→ Contexto Inicial / historia de partida
→ T0
→ Escuchas / Encuestas / otras evidencias sucesivas
→ cortes analíticos T1...Tn
→ evolución / línea de tiempo
→ consultas e informes integrados del Proyecto
```

T0 representa el **estado inicial de conocimiento aprobado del
Proyecto**, no una fecha ni una ingesta individual.

T1, T2...Tn representan **estados/cortes analíticos significativos**. No
deben crearse automáticamente por cada operación técnica o ingesta.

Una reingesta idéntica no constituye un nuevo Tn. Una nueva captura con
evidencia realmente modificada puede convertirse en insumo para un nuevo
corte, pero la decisión de corte analítico es independiente de la mera
captura técnica.

Caso piloto vigente: Proyecto Rita Soria. El objetivo técnico actual no
es afirmar hechos políticos sobre la persona, sino validar el circuito
documental y de conocimiento del Proyecto. Cualquier investigación
política real debe mantener neutralidad, trazabilidad y distinguir
evidencia de inferencias.

## 2. Contexto Inicial: arquitectura vigente

El Contexto Inicial permite que un Proyecto no nazca vacío.

Flujo aprobado:

``` text
Nuevo Proyecto
→ objeto + ámbito + propósito
→ Plan de Investigación
→ búsqueda documental pública
→ recuperación de documentos
→ preservación de evidencia
→ análisis documental
→ fuentes + hallazgos + contradicciones + vacíos
→ revisión humana
→ síntesis
→ aprobación
→ T0
```

La IA no debe escribir directamente una “biografía” ni completar huecos
con conocimiento propio. Primero se reúne evidencia trazable; luego se
analiza; finalmente se sintetiza y se somete a revisión humana.

## 3. Planificador de Contexto — CERRADO / VALIDADO

Se completó la trazabilidad mínima pendiente del checkpoint 8.9.

`PlanInvestigacionContexto` persiste ahora:

``` text
proveedor
modelo
```

La migración Alembic:

``` text
27e25ac2ffee — agrega proveedor y modelo a plan investigacion contexto
```

fue aplicada correctamente.

Los campos son nullable deliberadamente para mantener compatibilidad con
planes históricos.

El cliente/API no controla esos valores. La procedencia la establece la
plataforma a partir del proveedor que realmente ejecutó la generación.

### Contrato multiproveedor vigente

`PlanificadorProvider` expone:

``` text
nombre
modelo
esta_configurado()
generar(entrada)
```

Proveedores integrados:

``` text
GeminiPlanificadorContexto
OpenAIPlanificadorContexto
```

Prioridad actual:

``` text
1. Gemini
2. OpenAI
```

El selector captura únicamente `PlanificadorNoDisponibleError` para
fallback. No se debe introducir `except Exception` genérico que oculte
bugs de programación, validación o contrato.

### Validación de procedencia

Plan inteligente posterior a la migración:

``` text
id: e3f9dd66-8f70-498b-9b83-b2ed3a1bf632
proveedor: GeminiPlanificadorContexto
modelo: gemini-3.5-flash-lite
estado: BORRADOR
```

La persistencia de proveedor/modelo quedó validada.

**Checkpoint Planificador multiproveedor + trazabilidad: CERRADO.**

No generar nuevos planes de prueba salvo que una modificación afecte
directamente este circuito.

## 4. Investigador de Contexto — contrato definido

Se creó `app/schemas/investigador_contexto.py`.

Contratos principales:

``` text
InvestigarContextoRequest
InvestigadorContextoInput
FuenteEncontradaContexto
EvidenciaHallazgoContexto
HallazgoInvestigacionContexto
VacioInvestigacionContexto
ContradiccionInvestigacionContexto
ResultadoInvestigacionContexto
```

El Investigador no devuelve todavía la síntesis final del Contexto
Inicial.

Su responsabilidad es estructurar:

``` text
fuentes
hallazgos
vacíos
contradicciones
```

`nivel_certeza` es un estado epistemológico, no un porcentaje de
confianza artificial. Valores conceptuales previstos:

``` text
DOCUMENTADO
PARCIAL
CONTRADICTORIO
INCIERTO
```

Los hallazgos deben referenciar evidencia concreta.

Regla central:

> El LLM no puede actuar simultáneamente como buscador, fuente y
> certificador.

DATOS controla la búsqueda y recuperación. El LLM analiza únicamente
evidencia efectivamente recuperada por la plataforma.

Se creó `app/services/investigador_contexto_provider.py` con:

``` text
InvestigadorContextoProvider
InvestigadorNoDisponibleError
```

`InvestigadorNoDisponibleError` queda reservado a indisponibilidad real
del proveedor: configuración ausente, cuota/rate limit o caída externa.
No debe utilizarse para esconder errores de programación, validación o
contrato.

## 5. Buscador de Contexto — contrato definido

Se creó `app/services/buscador_contexto_provider.py`.

Contratos:

``` text
ConsultaBusquedaContexto
ResultadoBusquedaContexto
DocumentoRecuperadoContexto
BuscadorContextoProvider
BuscadorNoDisponibleError
DocumentoNoRecuperableError
```

Distinción obligatoria:

- `BuscadorNoDisponibleError`: el proveedor de búsqueda no puede operar.
- `DocumentoNoRecuperableError`: una fuente candidata concreta no pudo
  recuperarse.

Un 403/404 o un formato no soportado de una URL candidata no implica que
todo el buscador esté caído.

## 6. BuscadorContextoWeb v1.0 — VALIDADO

Se creó `app/services/buscador_contexto_web.py`.

Implementación v1.0:

``` text
DuckDuckGo HTML
+ httpx
+ BeautifulSoup
```

Capacidades validadas:

``` text
buscar()
recuperar()
normalización de URLs de redirección DuckDuckGo
extracción básica de HTML
```

### Prueba de búsqueda validada

Consulta:

``` text
Villa Cura Brochero Córdoba turismo
```

Resultados reales normalizados, entre otros:

``` text
https://cordobaturismo.gov.ar/localidades/villa-cura-brochero/
https://villacurabrochero.gov.ar/turista/
https://www.turismocordoba.com.ar/villacurabrochero/
```

Los snippets del buscador **NO son evidencia**.

### Prueba de recuperación validada

La primera URL devolvió HTTP 403. Se confirmó que debe tratarse como
fallo de documento individual, sin intentar evadir deliberadamente la
restricción del sitio.

La segunda URL fue recuperada correctamente:

``` text
https://villacurabrochero.gov.ar/turista/
titulo: Turismo en Cura Brochero
tipo: text/html; charset=UTF-8
contenido extraído: ~2197 caracteres
```

La extracción contiene todavía ruido de navegación. No optimizar
prematuramente el extractor antes de validar el circuito completo.

**Checkpoint Buscador Web v1.0: búsqueda + normalización + recuperación
HTML VALIDADO.**

No repetir estas pruebas salvo cambios directos al buscador.

### Límites conscientes v1.0

Todavía no soporta de forma general:

``` text
PDF
sitios JS-heavy
paywalls
redes sociales bloqueadas
formatos documentales adicionales
```

DuckDuckGo HTML es aceptable para prototipo, pero no se considera una
API estable de producción.

Antes de exponer `recuperar(url)` a URLs controladas directamente por
usuarios, implementar protección SSRF: permitir sólo HTTP/HTTPS y
bloquear localhost, rangos privados y link-local.

## 7. Auditoría del motor de evidencia existente

Se detuvo explícitamente la propuesta de crear una nueva tabla
`CapturaFuenteContexto`.

**NO crear esa tabla.**

La arquitectura ya existente resuelve la identidad física y temporal de
la evidencia:

``` text
Fuente
  └── ContextoFuente
        └── Ingesta
              └── Contenido
```

Responsabilidades confirmadas:

### Fuente

Identidad estable de la fuente operacional dentro del cliente.

### ContextoFuente

Manifestación/contexto concreto de la fuente.

Ya posee, entre otros:

``` text
contenido_original
url_origen
id_externo
fecha_origen
metadata_original
```

### Ingesta

Es la capa existente de captura/snapshot.

Ya posee:

``` text
fecha_captura
archivo_hash
archivo_referencia
parser
parser_version
estado
completitud_fuente
cantidad_registros
metadata_ingesta
```

`IngestaService` y `IngestaRepository` ya impiden duplicar el mismo
`archivo_hash` dentro del mismo `ContextoFuente`.

Para la primera versión web, `archivo_hash` puede almacenar SHA-256 del
contenido recuperado. No crear otra columna sólo por el nombre histórico
`archivo_hash`.

### Contenido

Preserva la evidencia original:

``` text
texto_original
autor_visible_original
fecha_origen
interacciones
metadata_original
...
```

y mantiene vínculo tanto con `Ingesta` como con `ContextoFuente`.

### Regla temporal

``` text
misma URL + mismo hash
→ misma evidencia física; no nuevo estado analítico

misma URL + hash distinto
→ contenido modificado / nueva captura física candidata

nueva ingesta
≠ automáticamente nuevo Tn
```

## 8. Dos capas que NO deben confundirse

Se confirmó que existen dos responsabilidades distintas.

### Motor físico de evidencia

``` text
Fuente
→ ContextoFuente
→ Ingesta
→ Contenido
```

### Conocimiento documental del Contexto Inicial

``` text
FuenteContextoProyecto
↔ HallazgoContextoProyecto
```

`FuenteContextoProyecto` documenta cómo una fuente es utilizada dentro
del conocimiento del Proyecto.

No reemplaza a `Fuente`, `ContextoFuente`, `Ingesta` ni `Contenido`.

No fusionar estas entidades prematuramente.

Flujo conceptual aprobado:

``` text
MOTOR DE EVIDENCIA
Fuente → ContextoFuente → Ingesta → Contenido
                              │
                              ▼
                        Investigador
                              │
                              ▼
CONOCIMIENTO DEL PROYECTO
FuenteContextoProyecto ↔ HallazgoContextoProyecto
```

## 9. Auditoría de servicios/repositories existentes

Se revisaron específicamente:

``` text
investigacion_contexto_service.py
investigacion_contexto_repository.py
ingesta_service.py
ingesta_repository.py
contenido_service.py
contenido_repository.py
```

Conclusiones:

### InvestigacionContextoService

No es el Investigador IA del Contexto Inicial.

Su responsabilidad existente es administrar el vínculo N:M entre una
`Investigacion` operacional y un `ContextoFuente`, validando además
investigación, contexto y pertenencia al mismo cliente.

**No reutilizarlo como orquestador del T0 y no cambiar su
responsabilidad.**

### IngestaService / IngestaRepository

Ya proporcionan la creación de ingestas y protección contra duplicados
por hash dentro del contexto.

**Reutilizar. No duplicar.**

### ContenidoService / ContenidoRepository

Ya validan existencia y consistencia de Ingesta/Contexto, pertenencia y
duplicados por `id_externo` cuando corresponde.

**Reutilizar. No duplicar.**

## 10. Auditoría integral del backend — decisión de arquitectura

Después de revisar el circuito backend disponible, el hueco principal no
es una nueva tabla ni un nuevo modelo de captura.

Actualmente existen tres tramos funcionales pero todavía separados:

``` text
A. Contexto Inicial → Planificador → Plan persistido

B. BuscadorContextoWeb → búsqueda → recuperación documental

C. Motor de evidencia + FuenteContextoProyecto/HallazgoContextoProyecto
```

Falta el puente/orquestador que conecte esos tramos.

Responsabilidad propuesta:

``` text
InvestigadorContextoProyectoService
```

Este nombre evita colisión conceptual con el ya existente
`InvestigacionContextoService`.

El orquestador debe realizar:

``` text
plan
→ validar contexto
→ generar consultas
→ buscar
→ deduplicar URLs
→ recuperar documentos
→ continuar ante documentos individuales no recuperables
→ calcular SHA-256
→ crear/reutilizar Fuente + ContextoFuente
→ crear/reutilizar Ingesta
→ persistir Contenido original
→ construir corpus desde evidencia controlada por DATOS
→ ejecutar Investigador IA
→ validar referencias devueltas
→ persistir FuenteContextoProyecto
→ persistir HallazgoContextoProyecto
```

## 11. Restricción anti-alucinación del Investigador

No alcanza con un prompt que diga “no inventes”.

Después de recibir el JSON del proveedor IA, DATOS debe validar
programáticamente que cada URL utilizada como evidencia por un hallazgo
pertenezca al conjunto de documentos realmente recuperados/controlados
por la ejecución.

Regla:

``` text
URL citada por el LLM ∉ corpus recuperado
→ no aceptar esa evidencia como válida
```

El universo documental del Investigador debe construirse desde evidencia
controlada por DATOS, no desde textos externos implícitos del modelo.

No pasar snippets de buscador como evidencia.

## 12. Decisión sobre documentos en InvestigadorContextoInput

Se había considerado agregar directamente documentos descargados a
`InvestigadorContextoInput`.

La auditoría refinó la decisión:

**no pasar documentos “sueltos” directamente desde el buscador como
fuente canónica.**

Primero deben incorporarse/referenciarse en el circuito de evidencia
existente. Luego el orquestador construirá el corpus que recibe el
proveedor IA a partir de esa evidencia controlada.

El schema exacto de transporte del corpus al provider se definirá al
implementar esa conexión, sin crear una segunda representación
persistente de evidencia.

## 13. Trazabilidad entre evidencia física y FuenteContextoProyecto

Actualmente `FuenteContextoProyecto` no posee una FK directa a
`ContextoFuente`, `Ingesta` o `Contenido`.

No agregar una tabla o migración sólo para resolver esto antes de la
primera prueba.

Para el primer circuito real se permite registrar referencias de
procedencia en `FuenteContextoProyecto.metadatos`, por ejemplo:

``` json
{
  "contexto_fuente_id": "...",
  "ingesta_id": "...",
  "contenido_id": "...",
  "buscador": "BuscadorContextoWeb",
  "consulta": "..."
}
```

Después de probar el circuito completo se evaluará, con evidencia de uso
real, si estas referencias necesitan convertirse en relaciones formales.

## 14. Etapas de prueba aprobadas

No mezclar todos los fallos en una única ejecución.

### PRUEBA A — siguiente paso

``` text
Plan existente de Rita
→ consultas
→ búsqueda
→ recuperación
→ SHA-256
→ evidencia persistida en infraestructura existente
```

Objetivo: demostrar que el Plan puede producir un pequeño corpus
documental real y trazable sin IA investigadora.

### PRUEBA B

``` text
evidencia persistida
→ corpus controlado por DATOS
→ Investigador IA
→ hallazgos estructurados
→ validación de URLs/evidencias
```

### PRUEBA C

``` text
resultado validado
→ FuenteContextoProyecto
→ HallazgoContextoProyecto
→ contradicciones/vacíos
→ revisión humana
```

### PRUEBA D

``` text
conocimiento revisado
→ síntesis
→ aprobación Contexto Inicial
→ T0
```

No avanzar a una etapa posterior hasta validar la anterior.

No repetir pruebas de componentes que ya fueron validados salvo que el
cambio realizado pueda afectarlos.

## 15. Próximo paso real al retomar

**Implementar PRUEBA A.**

Antes de escribir `GeminiInvestigadorContexto`, conectar:

``` text
PlanInvestigacionContexto
→ generación determinista de consultas
→ BuscadorContextoWeb
→ recuperación documental
→ motor existente Fuente / ContextoFuente / Ingesta / Contenido
```

El primer corpus debe ser deliberadamente pequeño y observable.

No crear todavía:

``` text
CapturaFuenteContexto
nueva tabla de snapshots
nuevo modelo de tiempo Tn
selector genérico de buscadores con un solo proveedor
megaestructura de auditoría/costos/tokens
```

## 16. Deudas técnicas detectadas y no bloqueantes

Antes de un checkpoint de instalación/reproducción limpia, revisar que
`requirements.txt` declare las dependencias incorporadas por el
desarrollo reciente, en particular:

``` text
google-genai
httpx
beautifulsoup4
```

También revisar el registro de `investigacion_contexto_router.py` en
`app/main.py`: el servicio/modelo existe, pero la auditoría detectó que
ese router no estaba incorporado al conjunto de routers registrados.

Estas deudas no justifican desviar ahora el desarrollo del circuito T0
salvo que bloqueen una prueba.

## 17. Invariantes que siguen vigentes

- No sobrescribir evidencia original con interpretación.
- Preservar procedencia, fechas, URL, hash y versión de parser cuando
  corresponda.
- Una misma evidencia puede participar en más de un contexto
  interpretativo sin duplicar falsamente la evidencia física.
- Reingestas/snapshots sucesivos preservan histórico.
- `ingesta_id` identifica evidencia física; el contexto analítico
  pertenece a la capa de interpretación.
- Comentarios/interacciones no equivalen a población representativa.
- Mención no equivale a apoyo, preferencia ni intención de voto.
- No fabricar series porcentuales cuando las fuentes no son comparables.
- Informes deben adaptarse al Marco de Interpretación y naturaleza de la
  evidencia; porcentajes no son siempre la salida principal.
- Reutilizar resultados persistidos y evitar llamadas IA redundantes.
- Mantener evidencia y conclusiones trazables.
- En política, mantener neutralidad descriptiva y no producir rankings,
  ganadores ni predicciones electorales.

## 18. Estado al cierre 03/10/2026

``` text
Proyecto como unidad operativa                  DEFINIDO / EN IMPLEMENTACIÓN
Contexto Inicial backend                        OPERATIVO
Rita Contexto Inicial                           BORRADOR
FuenteContextoProyecto / Hallazgos              OPERATIVOS
Plan de Investigación                           OPERATIVO
Planificador multiproveedor                     VALIDADO
Provenance proveedor/modelo del Plan            VALIDADA
Gemini Planificador                             VALIDADO
OpenAI Planificador                             INTEGRADO COMO FALLBACK
InvestigadorContexto schema/provider contract   DEFINIDO
BuscadorContextoProvider                        DEFINIDO
BuscadorContextoWeb v1.0                        VALIDADO
Búsqueda web real                               VALIDADA
Normalización URL DDG                           VALIDADA
Recuperación HTML                               VALIDADA
Fallo por documento 403                         TAXONOMÍA DEFINIDA
Motor Fuente→Contexto→Ingesta→Contenido         REUTILIZAR / NO DUPLICAR
Orquestador T0                                  PENDIENTE
Investigador IA real                            PENDIENTE
Persistencia automática del corpus web          PENDIENTE
Validación anti-alucinación                      PENDIENTE
Síntesis Contexto Inicial                       PENDIENTE
Aprobación → T0                                 PENDIENTE
T1...Tn / evolución integrada                   POSTERIOR A T0
```

### Checkpoint operativo

El próximo trabajo comienza en:

``` text
PRUEBA A
Plan existente
→ consultas deterministas
→ BuscadorContextoWeb
→ documentos recuperados
→ SHA-256
→ Fuente / ContextoFuente / Ingesta / Contenido
```

Antes de implementar cualquier estructura nueva, verificar si la
responsabilidad ya existe en modelos, repositories o services actuales.

**Principio operativo reforzado desde este checkpoint: analizar primero
lo ya construido, reutilizar lo validado y agregar únicamente la pieza
mínima que falte.**

------------------------------------------------------------------------

# CHECKPOINT 9.1 — CIERRE 03/10/2026

## Proyecto → Marco → T0 analítico: pruebas D4/D5/D6 y estado para retomar

Este checkpoint continúa 9.0 y conserva todo lo previamente validado salvo contradicción explícita en esta sección.

## 19. Contexto Inicial: pruebas A/B/C cerradas

Las pruebas A/B/C del piloto Rita Soria quedan CERRADAS y NO deben repetirse para continuar el desarrollo.

- PRUEBA A: Plan persistido → consultas deterministas → búsqueda/recuperación → persistencia en cadena canónica Fuente → ContextoFuente → Ingesta → Contenido. Resultado: 9 Ingestas + 9 Contenidos del corpus físico de investigación contextual. Idempotencia por hash validada.
- PRUEBA B: corpus persistido → Gemini investigador → hallazgos estructurados → validación determinística contra evidencia exacta. Cerrada.
- PRUEBA C: hallazgos validados → FuenteContextoProyecto + HallazgoContextoProyecto → revisión humana. Resultado persistido: 6 fuentes + 7 hallazgos. El Contexto Inicial de Rita continúa BORRADOR. No rerun C2.

No se creó tabla nueva para captura: se reutiliza la evidencia canónica existente. La interpretación permanece separada de la evidencia física.

## 20. UI T0 conectada al Proyecto

Frontend validado en Proyecto Rita Soria:

- tarjeta superior `Contexto inicial · T0` conectada a backend;
- sección inferior `Línea base · T0` conectada a backend;
- estado visible: BORRADOR;
- fuentes visibles: 6;
- hallazgos visibles: 7;
- síntesis aún no persistida;
- aprobación aún no realizada.

API frontend creada: `frontend/src/api/contextoInicialProyecto.ts`.

No repetir esta prueba salvo modificación de esa integración.

## 21. Regla conceptual consolidada: evidencia, Marco y T0

Se fija la siguiente separación:

``` text
Contexto documental / evidencia
= qué sabemos documentalmente del objeto

Marco de análisis del Proyecto
= qué quiere comprender el Proyecto

T0 analítico
= qué permite sostener el conocimiento inicial respecto de ese Marco
```

El Contexto documental puede construirse antes del Marco. El Marco NO modifica evidencia, NO elimina antecedentes documentados y NO convierte hipótesis en hechos. Su función es orientar relevancia, jerarquía, preguntas, dimensiones y vacíos.

En proyectos electorales el Marco puede declarar explícitamente la finalidad de construir una base de conocimiento útil para seguimiento de campaña, manteniendo neutralidad y límites epistemológicos. No debe inferirse intención de voto, apoyo, representatividad, popularidad, aceptación, rechazo ni resultado electoral a partir de exposición, publicaciones, comentarios o interacciones.

Antecedentes locales aparentemente accesorios pueden conservar relevancia contextual sin dominar el informe. Ejemplo piloto: la vinculación documentada de Rita Soria con una fábrica familiar de alfajores puede aportar a inserción territorial/productiva, pero su centralidad debe ser proporcional al Marco y a la evidencia.

## 22. Marco electoral vigente del piloto Rita Soria

El Proyecto Rita Soria tiene guardado un Marco orientado a comprender presencia pública y territorial en contexto electoral y a construir base de conocimiento para seguimiento de campaña.

El Marco pide observar, cuando la evidencia lo permita:

- nivel y formas de exposición pública observable;
- roles, antecedentes y atributos asociados;
- temas y problemas públicos vinculados;
- actores, organizaciones, territorios y espacios asociados;
- discurso y posicionamientos públicos;
- presentación propia versus presentación por terceros;
- evolución temporal;
- indicadores observables diferenciando presencia, alcance, interacción, conversación y valoración.

Los antecedentes personales/profesionales/institucionales/productivos/comerciales/sociales/comunitarios se conservan cuando aportan a inserción territorial, trayectoria o presencia pública, pero no deben desplazar dimensiones centrales por mera abundancia documental.

## 23. D4 — schema de síntesis evolucionado

`app/schemas/sintesis_contexto_inicial.py` fue reemplazado y quedó limpio.

Nuevo contrato:

``` text
SintesisContextoInicialResultado
├─ sintesis
├─ dimensiones[]
│  ├─ nombre
│  ├─ estado_conocimiento
│  ├─ evidencias[]
│  └─ limites[]
├─ tensiones_contradicciones[]
├─ vacios[]
└─ advertencias[]
```

`dimensiones` dejó de ser `list[str]`. El objetivo es obligar al sintetizador a mostrar qué sabe, con qué evidencia y hasta dónde puede afirmarlo.

## 24. D5 — fuentes enriquecidas y reglas anti-inferencia

`GeneradorSintesisContextoInicialService` ahora envía por cada fuente asociada al hallazgo:

``` text
id
titulo
url
tipo
publicado_en
consultado_en
metadatos
```

No hubo cambio de DB ni migración. `FuenteContextoProyecto` ya poseía esos campos y relación N:M con hallazgos.

`GeminiSintetizadorContextoInicial` quedó con 24 reglas ordenadas. Principios incorporados:

- no agregar hechos fuera de hallazgos;
- conservar atribuciones;
- no convertir terceros en hechos independientes;
- no inferir causas/intenciones/relaciones no documentadas;
- Marco orienta pero no modifica evidencia;
- dimensiones deben surgir de hallazgos en relación con Marco;
- cada dimensión debe exponer estado, evidencias y límites;
- tensiones/contradicciones sólo si están documentadas; de lo contrario `[]`;
- vacíos deben responder también al Marco;
- `tipo` y `metadatos` sólo pueden usarse cuando existen;
- no inferir naturaleza, oficialidad, autoridad, calidad o confiabilidad por dominio/título/URL;
- advertencias sólo sobre límites observables del corpus;
- guardrails políticos reforzados;
- publicaciones/menciones/interacciones no equivalen por sí solas a conocimiento público, popularidad, aceptación, rechazo o apoyo.

El `response_schema` de Gemini usa directamente `SintesisContextoInicialResultado`; no duplicar manualmente el JSON del schema en el prompt.

## 25. D6 — resultado de las pruebas de síntesis

Se realizaron ejecuciones de síntesis SIN persistir ni aprobar T0.

Una ejecución inicial posterior a D4/D5 resultó inválida como prueba porque la sesión REPL de Python conservaba módulos anteriores cargados. Regla operativa: si se modifican clases/modelos Python utilizados por una sesión interactiva, reiniciar la sesión antes de validar.

Con sesión nueva se validó el nuevo schema: Gemini devolvió dimensiones estructuradas, evidencia, límites y `tensiones_contradicciones`.

Luego se guardó el Marco electoral nuevo y se ejecutó nuevamente con el MISMO corpus, MISMO plan, MISMAS fuentes y MISMO conjunto de hallazgos. Esta última prueba es válida y mostró:

- mejora clara de estructura y trazabilidad;
- atribuciones políticas mantenidas como atribuciones;
- `tensiones_contradicciones: []` cuando no hay evidencia de contradicción;
- desaparición de la clasificación automática global de todas las fuentes como secundarias;
- antecedente productivo/comercial conservado pero subordinado;
- aparición de un vacío relevante: el corpus no permite evaluar alcance, repercusión o valoración de actividad pública por la comunidad.

Sin embargo, NO se persistió la síntesis y NO se aprobó T0.

Motivo: el Marco ya influye, pero todavía no gobierna suficientemente la selección de dimensiones. La salida continúa privilegiando categorías descriptivas (actividad institucional/turística; antecedentes comerciales/productivos; presencia política) y no explicita suficientemente dimensiones centrales del Marco cuando la evidencia es escasa.

## 26. Hallazgo de diseño al cierre: estado epistemológico por dimensión

Próximo ajuste propuesto, todavía NO implementado:

Una dimensión relevante para el Marco no debe desaparecer simplemente porque el corpus tenga poca evidencia. Debe poder existir declarando explícitamente su estado epistemológico.

Estados candidatos:

``` text
DOCUMENTADO
PARCIAL
INSUFICIENTE
CONTRADICTORIO
```

Ejemplo conceptual:

``` text
Dimensión: Exposición pública observable
Estado epistemológico: INSUFICIENTE
Estado de conocimiento:
  El corpus documenta apariciones/menciones en determinados medios
  y una publicación en red social.
Límite:
  No permite establecer alcance, frecuencia, conocimiento público
  ni evolución temporal.
```

Esto recupera un requisito ya definido para el T0 manual: el motor debe declarar qué sabe y qué no sabe respecto de aquello que el Proyecto quiere comprender.

No implementar a ciegas: al retomar revisar primero si conviene agregar `estado_epistemologico` a `DimensionContextoInicial` y ajustar mínimamente el prompt/contrato. Evitar una nueva tabla o migración salvo necesidad demostrada.

## 27. Evolución cuantitativa T1...Tn — requisito confirmado

Se confirma un requisito de producto para la futura evolución:

Si DATOS dispone de evidencia cuantitativa persistida (comentarios, respuestas, reacciones, publicaciones, fechas, cantidades u otras interacciones), la evolución no debe quedar sólo en narrativa. Debe poder visualizarse mediante gráficos temporales y métricas determinísticas.

Separación obligatoria:

``` text
EVIDENCIA OBSERVABLE
→ MÉTRICAS DETERMINÍSTICAS
→ GRÁFICOS / SERIES T1...Tn
→ INTERPRETACIÓN SEGÚN MARCO
```

La IA no debe calcular números que puedan derivarse determinísticamente de evidencia persistida.

Ejemplo actual conocido del piloto:

``` text
T1 · 17/09/2026 · 326 contenidos
T2 · 23/09/2026 · 349 contenidos
```

Estos valores pueden visualizar cantidad de contenidos capturados, pero NO deben etiquetarse automáticamente como crecimiento de conversación o interacción sin verificar qué mide exactamente cada registro y las condiciones de captura.

Futuras capturas T1/T2/T3...Tn deben preservar las interacciones/comentarios recuperables para permitir series observables y comparación temporal real.

## 28. Estado exacto al cierre 03/10/2026

``` text
Proyecto como unidad operativa                         DEFINIDO / EN IMPLEMENTACIÓN
Contexto Inicial backend                               OPERATIVO
Rita Contexto Inicial                                  BORRADOR
Corpus físico investigación T0                         9 INGESTAS / 9 CONTENIDOS
Fuentes de contexto persistidas                        6
Hallazgos de contexto persistidos                      7
Prueba A                                               CERRADA
Prueba B                                               CERRADA
Prueba C                                               CERRADA
UI T0 en Proyecto                                      VALIDADA
Marco electoral Rita                                   GUARDADO
Schema D4                                              IMPLEMENTADO / LIMPIO
Fuentes enriquecidas D5.1                              IMPLEMENTADO
Reglas sintetizador D5.2                               IMPLEMENTADAS
D6 síntesis estructurada                               VALIDADA TÉCNICAMENTE
Síntesis T0 persistida                                 NO
T0 aprobado                                            NO
Estado epistemológico por dimensión                    PENDIENTE
Guard de aprobación T0                                 PENDIENTE
Timeline visible T0→T1→T2                              PENDIENTE
Comparador/evolución                                   POSTERIOR A T0
Gráficos de métricas observables T1...Tn               REQUISITO CONFIRMADO / PENDIENTE
```

## 29. Próximo punto exacto para retomar

NO repetir A/B/C ni las pruebas frontend ya validadas.

Retomar desde:

``` text
D7
→ revisar `DimensionContextoInicial`
→ decidir/agregar estado_epistemologico
   DOCUMENTADO | PARCIAL | INSUFICIENTE | CONTRADICTORIO
→ ajustar mínimamente reglas/schema si corresponde
→ una nueva síntesis controlada con el mismo corpus
→ evaluar candidato T0
→ persistir síntesis sólo si supera revisión humana
→ agregar guard de aprobación
→ aprobar T0
```

Después de cerrar T0:

``` text
Proyecto Rita
→ verificar Escucha existente vinculada
→ mostrar T0 / T1 / T2 en línea de tiempo
→ reutilizar análisis T1/T2 ya persistidos
→ comparación/evolución
→ métricas determinísticas y gráficos cuando la evidencia lo permita
```

No crear nuevos Tn por cada ingesta técnica. No reingestar ni rerunear análisis ya validados sólo para integración.

### Checkpoint operativo de cierre

**Primer paso del próximo hilo:** D7 — estado epistemológico por dimensión del T0.

**Principio a conservar:** la evidencia permanece universal y trazable; el Marco determina qué preguntas son relevantes; el T0 declara qué sabe, qué sabe parcialmente, qué contradicciones existen y qué todavía no puede responder el Proyecto.
