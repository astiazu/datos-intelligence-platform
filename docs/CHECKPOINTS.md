# DATOS CONSULTORA --- MASTER INDEX

> Índice maestro operativo de DATOS Intelligence Platform. Actualizar al
> cerrar cada paso importante.

## 1. Estado general

-   Backend v1: **CERRADO / FROZEN** (salvo correcciones de bugs).
-   Frontend v1: **EN DESARROLLO**.
-   Módulo Escucha: **EN DESARROLLO**.
-   Base de datos: PostgreSQL 16.
-   Backend: FastAPI + Services + Repositories + SQLAlchemy + Alembic.
-   Frontend: React + Vite + TypeScript.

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

## 5. Módulo Escucha --- arquitectura aprobada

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

-   **Fuente ≠ Contexto.**
-   **Canal ≠ Instrumento.**
-   **Ingesta ≠ Fuente.**
-   **Contenido original ≠ Análisis semántico.**
-   **ActorFuente ≠ Contacto.**
-   Un perfil/nombre visible no se vincula automáticamente con una
    persona de la base de contactos.
-   Una Encuesta DATOS puede distribuirse por distintos canales
    manteniendo el mismo instrumento.
-   Escucha espontánea y medición estructurada deben conservar su
    diferencia metodológica.
-   Disponibilidad de datos no implica representatividad.

## 8. Modelo persistente mínimo aprobado para Escucha

### fuentes

-   id UUID PK
-   cliente_id UUID FK clientes.id
-   nombre
-   tipo
-   canal
-   descripcion NULL
-   configuracion JSONB NULL
-   activo
-   creado_en
-   actualizado_en

### contextos_fuente

-   id UUID PK
-   fuente_id UUID FK fuentes.id
-   tipo
-   titulo NULL
-   descripcion NULL
-   contenido_original NULL
-   url_origen NULL
-   id_externo NULL
-   fecha_origen NULL
-   metadata_original JSONB NULL
-   activo
-   creado_en
-   actualizado_en

### actores_fuente

-   id UUID PK
-   fuente_id UUID FK fuentes.id
-   id_externo NULL
-   nombre_visible NULL
-   clave_normalizada NULL
-   metadata_original JSONB NULL
-   primera_aparicion NULL
-   ultima_aparicion NULL
-   activo
-   creado_en
-   actualizado_en

### ingestas

-   id UUID PK
-   contexto_id UUID FK contextos_fuente.id
-   metodo
-   fecha_captura
-   archivo_nombre NULL
-   archivo_hash NULL
-   archivo_referencia NULL
-   parser NULL
-   parser_version NULL
-   estado
-   extraccion_archivo
-   completitud_fuente
-   cantidad_registros
-   metadata_ingesta JSONB NULL
-   creado_en

### contenidos

-   id UUID PK
-   ingesta_id UUID FK ingestas.id
-   contexto_id UUID FK contextos_fuente.id
-   actor_fuente_id UUID FK actores_fuente.id NULL
-   contenido_padre_id UUID FK contenidos.id NULL
-   id_externo NULL
-   tipo
-   autor_visible_original NULL
-   responde_a_visible NULL
-   texto_original NULL
-   fecha_origen NULL
-   fecha_visible_original NULL
-   interacciones JSONB NULL
-   editado
-   truncado
-   confianza_extraccion
-   metadata_original JSONB NULL
-   creado_en

### investigacion_contextos

-   investigacion_id UUID FK investigaciones.id
-   contexto_id UUID FK contextos_fuente.id
-   rol NULL
-   notas NULL
-   creado_en
-   PK (investigacion_id, contexto_id)

## 9. Principios de trazabilidad

-   Conservar el archivo/origen bruto cuando sea posible.
-   El contenido original no debe ser sobrescrito por interpretaciones
    posteriores.
-   El análisis semántico será una capa separada y
    versionable/recalculable.
-   Conservar autor visible original aunque exista ActorFuente
    normalizado.
-   Conservar timestamps/textos relativos originales; derivaciones
    posteriores deben indicar confianza.
-   Conservar URL/origen, fecha de captura, hash del archivo y versión
    del parser.
-   Procesar completamente un archivo no implica que la fuente original
    estuviera completa.

## 10. Privacidad e identidad

-   Los autores de redes no se convierten automáticamente en Contactos
    DATOS.
-   Los nombres visibles sirven como evidencia de fuente, no como
    identidad verificada.
-   Futuras vinculaciones ActorFuente ↔ Contacto deberán ser explícitas
    y justificadas.
-   Datos personales brutos deben quedar restringidos; analytics debe
    privilegiar agregación/pseudonimización.
-   Grupos/chats sólo se incorporan con autorización/consentimiento
    legítimos y respetando las condiciones del canal.

## 11. Caso real de validación --- Facebook PDF

Fuente observada: Facebook / Radio Argentina Mina Clavero 99.7 FM.

Método de captura: impresión manual a PDF de contenido visible.

Archivo de prueba: `pagunaPdf.pdf`.

Resultados de normalización actual:

-   27 páginas procesadas.
-   326 registros normalizados.
-   286 autores visibles distintos.
-   20 respuestas/hilos detectados.
-   13 contenidos marcados como truncados.

Estado metodológico:

-   Extracción del archivo: COMPLETA.
-   Completitud respecto de Facebook: DESCONOCIDA / NO VERIFICADA.
-   La participación observada en redes es escucha
    espontánea/autoseleccionada y no se presume representativa de una
    población.

## 12. Decisiones de arquitectura

### D-001 --- Escucha depende de Cliente, no de Investigación

**Estado:** CERRADA.

Motivo: la escucha puede existir antes de que se defina una
investigación y puede originarla posteriormente.

### D-002 --- Fuente y Contexto son entidades distintas

**Estado:** CERRADA.

Motivo: una misma fuente genera múltiples publicaciones, conversaciones
o situaciones a lo largo del tiempo.

### D-003 --- ActorFuente separado de Contacto

**Estado:** CERRADA.

Motivo: una identidad observada en una red/canal no equivale a una
identidad personal verificada dentro de la base DATOS.

### D-004 --- Contenido original separado del análisis semántico

**Estado:** CERRADA.

Motivo: preservar evidencia, auditoría y capacidad de reprocesar con
nuevos modelos/reglas.

### D-005 --- Contexto e Investigación se relacionan N:M

**Estado:** CERRADA.

Motivo: una investigación puede usar varios contextos y un contexto
puede reutilizarse sin duplicar sus contenidos.

### D-006 --- Ingesta conserva trazabilidad independiente

**Estado:** CERRADA.

Motivo: el mismo contexto puede ser capturado más de una vez y mediante
métodos diferentes (PDF, API, webhook, CSV, etc.).

### D-007 --- Completitud de archivo y completitud de fuente son diferentes

**Estado:** CERRADA.

Motivo: procesar todas las páginas de un PDF no demuestra que la
plataforma de origen hubiera mostrado todos sus contenidos.

### D-008 --- Cada captura de un Contexto genera una nueva Ingesta

**Estado:** CERRADA.

Motivo: las ingestas son evidencia temporal e inmutable de una captura.
Una captura posterior del mismo Contexto no sobrescribe la anterior;
permitirá comparar snapshots sin sobrescribir historia.

### D-009 --- El método de adquisición es intercambiable respecto del modelo normalizado

**Estado:** CERRADA.

Motivo: PDF, API, webhook, CSV/XLSX, carga manual u otras integraciones
son mecanismos de Ingesta. Una vez normalizado el contenido, alimentan
el mismo modelo de Escucha. El acceso por URL/API dependerá de permisos
y accesibilidad legítima, sin mecanismos de bypass.

### D-010 --- Igualdad visible no equivale a identidad de observación

**Estado:** CERRADA.

Motivo: autor + texto + fecha visible pueden coincidir en observaciones
distintas. DATOS no las colapsa automáticamente. Si la fuente no aporta
un `id_externo` verificable, la Ingesta conserva identidad técnica de
captura; el importador actual usa
`metadata_original.registro_importacion`. Los IDs externos sólo se
almacenan cuando provienen realmente de la fuente.

### D-011 --- Un único dashboard final por Cliente con procedencia metodológica explícita

**Estado:** CERRADA.

Motivo: DATOS debe presentar una visión integrada de inteligencia para
cada Cliente aunque la evidencia provenga de encuestas DATOS, Facebook,
Instagram, WhatsApp u otras fuentes. La integración visual no elimina
las diferencias metodológicas: cada indicador o resultado debe conservar
fuente, contexto, instrumento/método, período, volumen y condición de
representatividad. Un comentario social no se transforma en encuestado
ni en medición poblacional.

### D-012 --- El nombre del archivo es informativo; la evidencia se identifica por Ingesta, Contexto y hash

**Estado:** CERRADA.

Motivo: cambiar el nombre de un archivo no crea evidencia nueva. El
control de repetición usa `contexto_id + archivo_hash`. Una captura
legítimamente nueva genera una nueva Ingesta y no sobrescribe evidencia
histórica. El original se preserva en almacenamiento controlado asociado
a Cliente → Contexto → Ingesta.

## 13. Progreso del módulo Escucha

-   PASO 1 --- Identificar campos recuperables: **CERRADO**.
-   PASO 2 --- Normalización sobre caso real: **CERRADO**.
-   PASO 3 --- Arquitectura conceptual: **CERRADO**.
-   PASO 4 --- Modelo persistente conceptual: **CERRADO**.
-   PASO 5 --- Implementación backend y persistencia: **CERRADO**.
-   PASO 6 --- Primera ingesta real: **CERRADO**.
-   PASO 7 --- API / exposición operativa de Escucha: **CERRADO /
    VALIDADO --- 7.1 a 7.7 COMPLETOS**.

## 14. Paso actual

### PASO 5 --- IMPLEMENTACIÓN BACKEND

**Estado: CERRADO**

Implementado:

-   5.1 `Fuente`: enums, modelo y relación
    `Cliente.fuentes ↔ Fuente.cliente`.
-   5.2 `ContextoFuente`: enum, modelo, relación con Fuente y
    `contenido_original` como evidencia.
-   5.3 `ActorFuente`: modelo y relación con Fuente; separado de
    Contacto.
-   5.4 `Ingesta`: enums, modelo, trazabilidad y `metadata_ingesta`.
-   5.5 `Contenido`: enums, modelo, relaciones con
    Ingesta/Contexto/Actor y jerarquía padre-respuestas.
-   5.6 `InvestigacionContexto`: enum, modelo N:M explícito y PK
    compuesta.

Validaciones:

-   imports y columnas: OK
-   `configure_mappers()`: OK
-   6 tablas registradas en `Base.metadata`: OK
-   `app/models/__init__.py`: actualizado
-   `alembic/env.py`: verificado con `target_metadata = Base.metadata`
-   autogenerate: limpio, sin cambios inesperados del backend v1
-   `alembic upgrade head`: OK
-   tablas verificadas directamente en PostgreSQL: OK
-   resultado general: **0 rojos**

Migración:

-   revisión anterior: `6c99dc1cd26e`
-   revisión Escucha: `cc1eb57eda27`
-   mensaje: `add escucha source ingestion models`
-   estado: `cc1eb57eda27 (head)`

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

-   `metadata` es reservado en SQLAlchemy Declarative; se renombró a
    `metadata_ingesta`.
-   `ingestas` pertenece a `ContextoFuente`, no a `Fuente`; quedó
    `ContextoFuente.ingestas ↔ Ingesta.contexto`.

### PASO 6 --- PRIMERA INGESTA REAL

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

-   6.1 Fuente real persistida y recuperable.
-   6.2 ContextoFuente real persistido con trazabilidad de publicación.
-   6.3 Ingesta real persistida con captura, hash, parser, estados y
    completitud.
-   6.4 ActorFuente con normalización y reutilización por clave.
-   6.5 Contenido con lectura end-to-end Fuente → Contexto → Ingesta →
    Actor → Contenido.
-   6.6 FuenteParser genérico con primera implementación PDF_MANUAL /
    Facebook.
-   6.6C ImportadorFuenteService con validación, dry-run, transacción,
    rollback e idempotencia.

Resultado real final:

-   27 páginas procesadas.
-   326 registros normalizados.
-   286 actores visibles únicos.
-   326 contenidos persistidos.
-   20 respuestas detectadas.
-   13 contenidos truncados.
-   10 contenidos editados.
-   1 contenido sin texto observado, conservado con confianza BAJA.
-   extracción del archivo: COMPLETA.
-   completitud de la fuente: NO_VERIFICADA.
-   segunda ejecución de la misma Ingesta: 0 creados, 326 omitidos, 326
    finales.
-   rollback controlado validado.
-   código final: 0 rojos / 0 amarillos.

Hallazgos:

-   `flush()` permite obtener UUIDs dentro de una transacción sin
    commits parciales.
-   La importación confirma una sola transacción; ante error corresponde
    rollback.
-   El PDF no aporta ID verificable de Facebook por comentario; no se
    fabrica `id_externo`.
-   `responde_a_visible` conserva evidencia, pero no se crea
    `contenido_padre_id` sólo por nombre.
-   Las interacciones visibles se preservan como dato crudo sin
    semántica inferida.
-   Dos observaciones distintas pueden compartir autor, texto y fecha
    visible; no deben colapsarse.
-   `metadata_original.registro_importacion` identifica la posición
    técnica dentro de esta Ingesta y permite reprocesamiento
    idempotente.
-   El caso real confirmó dos observaciones consecutivas distintas (250
    y 251) con valores visibles idénticos; ambas se preservan.

### PASO 7 --- API / EXPOSICIÓN OPERATIVA DE ESCUCHA

**Estado: CERRADO / VALIDADO --- 7.1 a 7.7 COMPLETOS**

Objetivo:

-   exponer Escucha mediante la arquitectura REST existente;
-   mantener API → Service → Repository → SQLAlchemy → PostgreSQL;
-   consultar Fuente, Contexto, Ingesta, Contenido y ActorFuente con
    aislamiento por Cliente;
-   cargar archivos mediante API y ejecutar automáticamente parser +
    importador;
-   no incorporar todavía análisis semántico.

Implementado y validado:

-   7.1 API Fuente: CRUD operativo controlado por tenant; lectura real
    validada.
-   7.2 API ContextoFuente: endpoints por Fuente y por ID; escritura
    restringida y acceso derivado desde la Fuente real.
-   7.3 API Ingesta: consulta, creación y actualización con trazabilidad
    y control de duplicado por `contexto_id + archivo_hash`.
-   7.4 API Contenido: lectura por Ingesta y por ID; deliberadamente sin
    edición manual de evidencia.
-   7.5 API ActorFuente: lectura por Fuente y por ID;
    creación/reutilización bajo control del importador.
-   7.6 Upload/orquestación de archivo PDF: **CERRADO / VALIDADO**.
-   7.7 API Investigación ↔ Contexto: **CERRADO / VALIDADO**.
    -   Repository `InvestigacionContextoRepository`.
    -   Schemas `Create`, `Update` y `Read`; la identidad compuesta no
        se modifica mediante `Update`.
    -   Service con validación de existencia, aislamiento por Cliente y
        protección contra vínculos duplicados.
    -   Router REST registrado en FastAPI; aplicación validada con 27
        rutas cargadas.
    -   Vínculo válido persistido en PostgreSQL: OK.
    -   Vínculo duplicado: HTTP 409 /
        `El contexto ya está vinculado a esta investigación`.
    -   Cruce Investigación/Contexto de clientes diferentes: HTTP 409 /
        bloqueado.
    -   Actualización de `rol` y `notas`: OK; prueba con
        `rol = EVIDENCIA`.
    -   `investigacion_id` y `contexto_id` permanecen inmutables durante
        la actualización.
    -   Desvinculación: OK; elimina sólo la relación N:M y preserva
        Investigación y ContextoFuente.
    -   Estado final de prueba: 0 vínculos residuales.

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

-   HTTP 200.
-   nueva Ingesta: `83704136-d4bb-45b7-96cd-6fe7626329eb`.
-   27 páginas procesadas.
-   326 registros recibidos.
-   286 actores reutilizados.
-   0 actores creados.
-   326 contenidos creados.
-   0 contenidos omitidos.
-   0 advertencias.
-   0 errores.
-   transacción confirmada.
-   326 contenidos finales en la nueva Ingesta.
-   repetición del mismo archivo dentro del mismo Contexto: HTTP 409,
    sin crear una Ingesta duplicada.

Blindajes validados:

-   el nombre del archivo no define identidad;
-   el SHA-256 detecta repetición del mismo archivo dentro del mismo
    Contexto;
-   el archivo original se preserva bajo almacenamiento controlado por
    Cliente → Contexto → Ingesta;
-   una Ingesta se persiste antes del procesamiento pesado y puede
    conservar estado FALLIDA ante errores posteriores;
-   el dry-run y la importación real usan
    `metadata_original.registro_importacion` como identidad técnica de
    captura cuando no existe ID externo verificable;
-   no se colapsan observaciones distintas sólo por compartir autor +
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

## 16. Próximas capas --- NO IMPLEMENTAR AÚN

Reservadas para etapas posteriores:

-   análisis semántico
-   temas/subtemas
-   entidades
-   intención
-   reclamos/sugerencias/necesidades
-   posición
-   urgencia/severidad
-   señales
-   tendencias
-   recurrencia
-   prioridad
-   embeddings/memoria histórica
-   alertas
-   DATOS Copilot

------------------------------------------------------------------------

**Última actualización:** 19/09/2026 --- Paso 7.1 a 7.7 cerrados y
validados / API Escucha operativa / upload PDF end-to-end con
preservación, SHA-256, parser, importador e idempotencia HTTP 409 /
puente Investigación ↔ Contexto validado con aislamiento multicliente,
duplicados 409, actualización y desvinculación segura.

**Siguiente frente sugerido:** retomar **Frontend v1**, manteniendo el
backend v1 congelado salvo correcciones de bugs y consumiendo la API de
Escucha ya validada.

## 17. CHECKPOINT 7.8 --- ESCUCHA EXPLORATORIA, EVIDENCIA NUEVA Y COMPARACIÓN TEMPORAL

**Estado: EN DESARROLLO --- checkpoint 23/09/2026**

### Arquitectura vigente de Escucha

-   `Escucha` pertenece establemente a `Cliente` mediante
    `cliente_id NOT NULL`.
-   `proyecto_id` es opcional: una Escucha puede nacer como exploratoria
    y asociarse posteriormente a un Proyecto sin duplicar la Escucha ni
    su evidencia.
-   `Fuente` y `ContextoFuente` continúan siendo infraestructura de
    evidencia reutilizable perteneciente al Cliente.
-   `EscuchaContexto` mantiene la relación N:M entre Escucha y
    ContextoFuente.
-   Una Escucha creada dentro de un Proyecto nace asociada; una Escucha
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

### Frontend PDF existente --- reutilizable

-   `ContextoDetallePage.tsx` ya permite seleccionar PDF y fecha/hora de
    captura, ejecutar el procesamiento y recargar las Ingestas del
    Contexto.
-   `frontend/src/api/ingestas.ts` ya expone
    `importarPdfEnContexto(contextoId, archivo, fechaCaptura, token)`.
-   El endpoint utilizado es
    `POST /ingestas/contexto/{contexto_id}/importar-pdf` mediante
    `FormData`.
-   El endpoint de importación NO devuelve una entidad `Ingesta`:
    devuelve un resultado técnico con `ingesta_id`, conteos de
    importación, advertencias, errores y metadata.
-   `frontend/src/api/ingestas.ts` fue corregido para tipar ese contrato
    como `ResultadoImportacionPdf`.
-   `EscuchaDetallePage.tsx` toma `resultadoImportacion.ingesta_id`,
    obtiene luego la `Ingesta` canónica mediante `obtenerIngesta()` y
    recién entonces navega a Resultados.
-   Esta corrección elimina el bug post-upload que producía
    `GET /resultados-ingesta/undefined` y HTTP 422.
-   El cliente conserva el `detail` devuelto por backend ante errores,
    incluido el control de PDF duplicado.

### Hallazgo de auditoría --- dos Ingestas registradas, una sola evidencia física

Consulta directa a PostgreSQL realizada el 23/09/2026:

**Ingesta A**

-   ID: `c9db1c31-45fa-4901-873e-c5c3a6da24b4`
-   Contexto: `Publicación Facebook - candidatura a intendente`
-   Contexto ID: `eb2f5a33-f8b8-48c5-91b8-97e66d2e37ed`
-   Archivo: `pagunaPdf(1).pdf`
-   SHA-256:
    `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
-   Fecha de captura: `2026-09-17 15:21:00-03:00`
-   Registros declarados: 326
-   Contenidos persistidos: 326
-   Estado: COMPLETADA

**Ingesta B**

-   ID: `83704136-d4bb-45b7-96cd-6fe7626329eb`
-   Contexto: `Prueba importación automática PDF`
-   Contexto ID: `a44d9960-a7bd-4585-9bbd-ae45259b0def`
-   Archivo: `pagunaPdf.pdf`
-   SHA-256:
    `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`
-   Fecha de captura: `2026-09-17 15:21:00-03:00`
-   Registros declarados: 326
-   Contenidos persistidos: 326
-   Estado: COMPLETADA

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

-   UI global de Escuchas implementada con filtros
    `Todas / Exploratorias / Vinculadas`.
-   Escuchas vinculadas: identificación visual verde.
-   Escuchas exploratorias sin Proyecto: identificación visual ámbar.
-   Creación desde UI de `Escucha Exploratoria UI`: validada, sin
    Proyecto y sin evidencias inicialmente.
-   Acción de asociación posterior a Proyecto disponible sin duplicar la
    Escucha.
-   `Usar evidencia existente` permanece disponible como camino
    secundario.
-   Pendiente: incorporar `Analizar nueva evidencia` como acción
    principal dentro de `EscuchaDetallePage`.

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

**Última actualización:** 23/09/2026 --- checkpoint 7.8 / Escucha
exploratoria, auditoría de Ingestas y próximo flujo de evidencia nueva.

## 18. CHECKPOINT 7.9 --- RESULTADOS POR CAPTURA Y MOTOR SEMÁNTICO TRANSVERSAL

**Estado: DISEÑO ARQUITECTÓNICO CERRADO --- 23/09/2026**

### Caso temporal validado

Para el mismo `ContextoFuente` **Publicación Facebook - candidatura a
intendente** existen ahora dos capturas físicas distintas y válidas:

-   **t1 --- 17/09/2026:** Ingesta
    `c9db1c31-45fa-4901-873e-c5c3a6da24b4`, hash SHA-256
    `416b003fee7d0f991fe658be7ee1b8b26dbfadfb15ba2ee26130ee3de524183d`,
    326 contenidos normalizados, estado `COMPLETADA`.
-   **t2 --- 23/09/2026:** Ingesta
    `f4323742-2f56-43e4-ab62-7ed821de1523`, archivo
    `EncuestaFacebook(1).pdf`, hash SHA-256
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

### Decisión arquitectónica --- motor semántico transversal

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

-   temas y subtemas;
-   entidades mencionadas (persona, organización, lugar,
    producto/servicio u otras);
-   posturas expresadas respecto de una entidad o tema;
-   sentimiento / tono cuando sea metodológicamente aplicable;
-   intención comunicativa (opinión, pregunta, reclamo, propuesta,
    experiencia, etc.);
-   problemas, necesidades o demandas;
-   patrones emergentes;
-   evidencia trazable mediante los `contenido_id` que sustentan cada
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

-   Un contenido, comentario o intervención no equivale automáticamente
    a una persona única.
-   Una mención no equivale automáticamente a apoyo, preferencia,
    satisfacción, intención de compra o intención de voto.
-   Un aumento de menciones no implica por sí solo una mejora o
    deterioro de posición.
-   Los resultados observables y los resultados semánticos deben
    conservar su procedencia y metodología.
-   La comparación temporal debe comparar capturas reales distintas del
    mismo Contexto y nunca tratar archivos byte-a-byte idénticos como
    t1/t2.
-   El motor debe ser agnóstico respecto del canal de adquisición; la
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

## 19. CHECKPOINT 8.0 --- CONTRATO DE SALIDA DEL MOTOR SEMÁNTICO v1

**Estado: DISEÑO FUNCIONAL APROBADO --- 23/09/2026**

El Motor Semántico v1 se define como una capa transversal que recibe
evidencia normalizada y contexto de análisis. Su contrato de salida debe
ser independiente del canal de adquisición y del dominio observado. No
presupone Facebook, encuesta, política, empresa, profesional ni otra
vertical específica.

El contrato se divide en cuatro bloques obligatorios a nivel
estructural. Un bloque puede contener colecciones vacías cuando una
dimensión no sea aplicable o no exista evidencia suficiente.

### BLOQUE A --- Identidad y trazabilidad del análisis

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

-   El análisis semántico de una captura pertenece primariamente a una
    `Ingesta`.
-   Debe conservar `contexto_id` para interpretación y comparación
    posterior.
-   `escucha_id` y `proyecto_id` aportan contexto de uso, pero no
    cambian la identidad de la evidencia original.
-   Debe persistirse la versión del motor y del contrato para permitir
    reproducibilidad y futuras re-ejecuciones.
-   Una re-ejecución con otro motor o versión NO debe sobrescribir
    silenciosamente el análisis anterior.

### BLOQUE B --- Hallazgos semánticos universales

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

-   `frecuencia_observada` describe ocurrencias en el corpus analizado;
    no equivale automáticamente a cantidad de personas únicas.
-   `proporcion_observada` debe declarar su denominador.
-   Una mención no se transforma automáticamente en apoyo, rechazo,
    satisfacción, intención de compra, intención de voto ni otra
    inferencia contextual.
-   `posturas_expresadas` requieren un objeto explícito: postura
    respecto de qué tema, entidad, producto, servicio, propuesta, etc.
-   Sentimiento/tono sólo se informa cuando sea metodológicamente
    aplicable y con evidencia suficiente.
-   Las categorías pueden ser producidas por componentes
    determinísticos, modelos de IA o una combinación, pero el origen
    debe quedar registrado.

### BLOQUE C --- Hallazgos contextuales y dinámicos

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

-   publicación con pregunta: consigna, opciones observadas,
    respuestas/menciones relacionadas y argumentos presentes;
-   negocio/empresa: atención, precio, calidad, demora,
    producto/servicio, reclamos, experiencias u otras dimensiones
    emergentes;
-   profesional: trato, comunicación, puntualidad, calidad percibida,
    experiencia u otras dimensiones emergentes;
-   reunión/acto/transcripción: temas tratados, preguntas, reclamos,
    propuestas, entidades y preocupaciones expresadas.

Reglas:

-   El `marco_analisis` orienta pero no limita el descubrimiento.
-   Una Escucha sin Proyecto y sin `marco_analisis` debe poder producir
    análisis contextual a partir del propio `ContextoFuente` y de la
    evidencia.
-   El motor puede proponer dimensiones no previstas cuando emergen del
    corpus.
-   Una categoría contextual debe conservar la distinción entre dato
    observado e interpretación.

### BLOQUE D --- Evidencias que respaldan cada hallazgo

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

-   Todo hallazgo interpretativo debe poder navegar hasta uno o más
    `contenido_id`.
-   El fragmento relevante es auxiliar; la fuente de verdad continúa
    siendo `Contenido.texto_original` y su trazabilidad de Ingesta.
-   No duplicar el contenido original dentro del resultado semántico
    como nueva fuente de verdad.
-   Los agregados deben poder reconstruirse o auditarse desde estas
    relaciones.
-   La UI futura debe permitir pasar de un tema, entidad, postura o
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

-   resultado independiente de t1;
-   resultado independiente de t2;
-   comparación t1 ↔ t2;
-   futuras series t1 ↔ t2 ↔ t3... sin perder la historia individual.

### Criterio de implementación

No crear todavía una tabla por cada dimensión semántica ni una taxonomía
universal cerrada. El siguiente paso técnico será convertir este
contrato conceptual en schemas/modelos de dominio mínimos y decidir qué
parte requiere persistencia relacional estable y qué parte puede
conservarse inicialmente como estructura versionada, manteniendo
trazabilidad por `contenido_id`.

------------------------------------------------------------------------

**Última actualización:** 23/09/2026 --- checkpoint 8.0 / contrato
funcional del Motor Semántico v1 aprobado en cuatro bloques: identidad y
trazabilidad, hallazgos universales, hallazgos contextuales/dinámicos y
evidencia respaldatoria. `\n`{=tex}`\n`{=tex}\## 20. CHECKPOINT 8.1 ---
MOTOR SEMÁNTICO EJECUTABLE, SERIE TEMPORAL Y DEGRADACIÓN
ELEGANTE`\n*`{=tex}\*Estado: IMPLEMENTACIÓN EXPERIMENTAL EN CURSO ---
24/09/2026**`\n`{=tex}`\n`{=tex}\### Decisiones de persistencia y
temporalidad`\n`{=tex}- Semantic Engine v1 **no agrega nuevas tablas**.
Opera sobre la evidencia persistente existente y devuelve un contrato
estructurado versionado.`\n`{=tex}- La persistencia específica de
resultados semánticos se posterga hasta que exista una necesidad
concreta: caché/costo de re-ejecución, auditoría/versionado, revisión
humana o consultas analíticas masivas.`\n`{=tex}- Un `ContextoFuente`
puede contener `t1, t2, t3 ... tn`. Estas etiquetas son posiciones
calculadas ordenando las Ingestas por `fecha_captura`; no son identidad
persistente ni columnas de base de datos.`\n`{=tex}- Cada Ingesta se
analiza independientemente. La evolución consume la serie ordenada de
resultados y deberá admitir comparación adyacente, acumulada y
trayectoria completa, usando medidas relativas/normalizadas cuando los
corpus difieran en tamaño.`\n`{=tex}`\n`{=tex}\### Serie temporal real
verificada`\nEl `{=tex}runner `probar_serie_semantica.py` reconstruyó
correctamente la serie real del Contexto
`eb2f5a33-f8b8-48c5-91b8-97e66d2e37ed`:`\n`{=tex}- t1
`c9db1c31-45fa-4901-873e-c5c3a6da24b4` --- 17/09/2026 --- 326
contenidos, 325 con texto, 13 truncados --- COMPLETADA.`\n`{=tex}- t2
`f4323742-2f56-43e4-ab62-7ed821de1523` --- 23/09/2026 --- 349
contenidos, 344 con texto, 4 truncados --- COMPLETADA.`\n`{=tex}- Orden
reconstruido:
`t1 -> t2`.`\n`{=tex}`\n`{=tex}`InterpretacionContextualService.preparar_serie_temporal()`
reutiliza los repositories existentes, ordena cronológicamente y asigna
etiquetas temporales sólo en la respuesta. Queda pendiente definir
explícitamente el tratamiento de Ingestas no COMPLETADAS antes de
habilitar evolución productiva.`\n`{=tex}`\n`{=tex}\### Contratos
técnicos implementados`\n`{=tex}- `app/schemas/resultado_semantico.py`:
`ResultadoSemanticoV1`, identidad, hallazgos universales, hallazgos
contextuales y evidencia trazable por `contenido_id`.`\n`{=tex}-
`app/schemas/entrada_semantica.py`: DTO de entrada desacoplado de
persistencia/canal; incorpora `fecha_captura`.`\n`{=tex}-
`InterpretacionContextualService.analizar_ingesta()`: prepara un
resultado real en estado `PREPARADO`, sin fingir inferencia
semántica.`\n`{=tex}-
`InterpretacionContextualService.preparar_entrada_semantica()`:
convierte la evidencia persistente a DTO semántico. En t1 preparó 325
contenidos: 305 COMENTARIO, 20 RESPUESTA y 13 truncados.`\n`{=tex}-
Deuda detectada: los 20 registros `RESPUESTA` no tienen
`contenido_padre_id`; pueden analizarse como texto, pero la
reconstrucción conversacional queda pendiente del
parser/normalización.`\n`{=tex}- `app/services/semantic/base.py`:
interfaz `SemanticBackend`, sin dependencia de SQLAlchemy/PostgreSQL ni
del canal de origen.`\n`{=tex}`\n`{=tex}\### Primer backend remoto ---
Gemini`\nSe `{=tex}instaló `google-genai 2.25.0` en `.venv` y se
configuró `GEMINI_API_KEY` por sesión de
PowerShell.`\n`{=tex}`\nSe`{=tex} creó
`app/services/semantic/gemini_backend.py` y
`probar_gemini_semantico.py`. El backend:`\n`{=tex}- consume
`EntradaSemantica`;`\n`{=tex}- solicita salida JSON
estructurada;`\n`{=tex}- valida que los `contenido_id` citados por el
modelo pertenezcan realmente al lote enviado;`\n`{=tex}- descarta
hallazgos sin evidencia válida;`\n`{=tex}- construye la identidad
técnica DATOS independientemente del proveedor;`\n`{=tex}- mantiene
reglas explícitas contra extrapolación, rankings, predicciones y
confusión entre mención y
postura/preferencia.`\n`{=tex}`\nIncidencias`{=tex} encontradas y
diagnóstico:`\n1`{=tex}. El schema abierto `metadata: dict[...]` produjo
`additionalProperties` no admitido por Gemini Developer API. Se eliminó
`metadata` del DTO de respuesta del LLM y DATOS conserva `metadata=None`
en su propio contrato.`\n2`{=tex}. La primera credencial cargada era un
placeholder; se corrigió con una API key real.`\n3`{=tex}.
`gemini-2.5-flash` fue rechazado por el proveedor como no disponible
para nuevos usuarios; se cambió el backend experimental al modelo
indicado por el propio servicio.`\n4`{=tex}. La llamada posterior
alcanzó correctamente el modelo pero recibió `503 UNAVAILABLE` por alta
demanda. Esto se clasifica como indisponibilidad temporal del proveedor,
no como fallo de Ingesta ni pérdida de
evidencia.`\n`{=tex}`\n`{=tex}\### Decisión UX --- degradación elegante
del análisis semántico`\nUn `{=tex}error del proveedor semántico **no
debe romper la experiencia del usuario ni confundirse con un fallo de
Ingesta**. La evidencia ya cargada y normalizada permanece preservada.
DATOS debe traducir errores técnicos a estados comprensibles y conservar
diagnóstico detallado sólo para logs/operación.`\n`{=tex}`\nFlujo`{=tex}
conceptual:`\n`{=tex}`text\nEvidencia guardada ✓\n   ↓\nNormalización ✓\n   ↓\nAnálisis semántico\n   ├── éxito → Resultado disponible ✓\n   └── indisponibilidad/cuota/configuración/error interno\n          ↓\n      Análisis pendiente / no completado ⚠\n          ↓\n      reintento seguro, sin recargar evidencia\n``\n`{=tex}`\nReglas`{=tex}
aprobadas:`\n`{=tex}- `503`/indisponibilidad temporal: mensaje amigable
y posibilidad de reintento.`\n`{=tex}- `429`/cuota: informar limitación
temporal sin atribuir culpa al usuario.`\n`{=tex}-
autenticación/configuración del proveedor: tratar como incidencia
interna.`\n`{=tex}- errores de validación/procesamiento propios:
conservar evidencia, registrar diagnóstico y mostrar fallo
controlado.`\n`{=tex}- No exponer tracebacks, claves, nombres internos
innecesarios ni errores crudos del proveedor al usuario
final.`\n`{=tex}- La UX habla de **DATOS / análisis semántico\*\*; el
proveedor concreto es intercambiable y no forma parte de la identidad de
producto.`\n`{=tex}- Reintentos automáticos y fallback multi-proveedor
quedan previstos, pero no se implementan antes de validar al menos un
backend semántico real.`\n`{=tex}`\n`{=tex}\### Próximo
experimento`\nContinuar `{=tex}hasta obtener la primera inferencia
semántica real sobre una muestra controlada y no representativa de 20
contenidos. Si Gemini continúa temporalmente indisponible, evaluar un
segundo `SemanticBackend` remoto con cuota gratuita vigente y
procesamiento por lotes. Antes de integrar cualquier proveedor se debe
verificar su disponibilidad, límites, contrato/API, política de datos y
compatibilidad con salida estructurada.`\n`{=tex}`\n*`{=tex}\*Nota:\*\*
la muestra de 20 contenidos es exclusivamente técnica para validar
inferencia y trazabilidad. No representa a una población ni habilita
rankings, predicciones o conclusiones
electorales.`\n`{=tex}`\n`{=tex}---`\n`{=tex}`\n*`{=tex}\*Última
actualización:\*\* 24/09/2026 --- checkpoint 8.1 / serie temporal real,
contratos semánticos ejecutables, backend Gemini experimental y decisión
de degradación elegante ante fallos del proveedor.`\n`{=tex}

## 21. CHECKPOINT 8.2 --- MOTOR SEMÁNTICO INTEGRADO, PERSISTENCIA Y CONSOLIDACIÓN AUTOMÁTICA

**Estado: INTEGRACIÓN PRODUCTIVA EN CURSO --- 24/09/2026**

> Este checkpoint supersede las decisiones transitorias de 8.1 sobre no
> persistir resultados semánticos. La necesidad concreta quedó validada
> por costo de re-ejecución, auditoría, reanálisis y recuperación
> inmediata desde la UI.

### Inferencia semántica real validada

-   Backend remoto operativo: `GeminiSemanticBackend` v0.1.0 con
    `gemini-3.5-flash-lite`.
-   La clave `GEMINI_API_KEY` se mantiene por sesión de PowerShell
    durante desarrollo; no se persiste ni se expone en UI.
-   Se completaron pruebas controladas sobre muestras heterogéneas y
    luego análisis completos de t1 y t2.
-   t1: 325 contenidos semánticos, 13 lotes de hasta 25, 13/13
    completados.
-   t2: 344 contenidos semánticos, 14 lotes, 14/14 completados.
-   El warning de AFC observado en consola no impidió las ejecuciones.
-   El prompt fue endurecido para no atribuir motivaciones psicológicas
    no explícitas y para conservar acusaciones, rumores o denuncias como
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

-   `ingesta_id` con FK CASCADE;
-   `contrato_version`;
-   `backend_nombre`, `backend_version`, `modelo`;
-   `estado`;
-   `total_contenidos`, `total_lotes`;
-   `metodo_consolidacion`;
-   `error`;
-   `resultado` JSONB;
-   `metadata_analisis` JSONB;
-   timestamps.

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

-   `GET /resultados-ingesta/{ingesta_id}/semantico`
-   `POST /resultados-ingesta/{ingesta_id}/semantico/analizar`

El POST integrado sobre t1 completó 13/13 lotes y devolvió HTTP 200. El
GET posterior recuperó el resultado persistido desde PostgreSQL sin
volver a ejecutar Gemini.

### Integración frontend validada

El resultado semántico se incorporó dentro de la página existente de
Resultados de Ingesta; no se creó un dashboard paralelo.

Se preservan en la misma vista:

-   resumen descriptivo;
-   calidad y composición de evidencia;
-   interpretación semántica;
-   trazabilidad;
-   explorador de evidencia original.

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

-   ¿De qué se habla?
-   ¿Quiénes aparecen?
-   ¿Qué se está expresando?
-   ¿Qué problemas, necesidades o demandas aparecen?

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

-   ninguna persona, apodo, tema o corpus específico hardcodeado;
-   equivalencia semántica no es lo mismo que relación o jerarquía;
-   ante duda, no fusionar;
-   una mención no se transforma en apoyo, rechazo, preferencia ni
    intención;
-   acusaciones/rumores conservan su carácter de alegación;
-   no rankings, ganadores ni predicciones electorales;
-   la IA puede interpretar equivalencias; DATOS conserva autoridad
    sobre evidencia, deduplicación, cantidades y proporciones.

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

-   `NaN%`: CORREGIDO Y VERIFICADO EN FRONTEND.
-   Resultado semántico t1 persistido anterior: sigue siendo el que
    muestra actualmente el GET.
-   Nuevo `consolidator.py` V2: PREPARADO, todavía no validado mediante
    una nueva ejecución integrada desde frontend.
-   El PDF de control posterior confirma que siguen visibles las
    variantes anteriores; esto no demuestra un fallo del V2, sino que el
    frontend cargó el último resultado ya persistido y no ofreció
    reanálisis.
-   La arquitectura 0..N de `ResultadoSemantico` permite conservar la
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

**Última actualización:** 24/09/2026 --- checkpoint 8.2 / análisis
semántico real integrado y persistido, batching completo t1/t2, frontend
operativo, `NaN%` corregido, consolidación semántica automática V2
preparada y pendiente de validación mediante reanálisis desde UI.
`\n`{=tex}`\n`{=tex}---`\n`{=tex}`\n`{=tex}\# CHECKPOINT 8.3 ---
25/09/2026`\n`{=tex}\## Auditoría de Presentación Contextual y cierre
metodológico pendiente`\n`{=tex}`\n`{=tex}\### Objetivo de esta
etapa`\nSe `{=tex}auditó la discrepancia entre la clasificación
contextual generada por DATOS y una revisión directa de la evidencia
original de t1. El objetivo no fue ajustar DATOS a este corpus ni crear
aliases/reglas para candidatos concretos, sino identificar reglas
generales y reproducibles que permitan cerrar los informes finales con
mayor consistencia, exhaustividad y
trazabilidad.`\n`{=tex}`\nSe `{=tex}mantiene congelado el
`SemanticConsolidator` V4 para este corpus. Las correcciones derivadas
de esta auditoría deben concentrarse en la capa de **Presentación
Contextual**, salvo que una prueba posterior demuestre un defecto en
otra capa.`\n`{=tex}`\n`{=tex}\### Auditoría directa sobre t1 --- caso
Rita Soria`\nIngesta `{=tex}auditada:`\n`{=tex}-
`c9db1c31-45fa-4901-873e-c5c3a6da24b4``\n`{=tex}`\nLa`{=tex} consulta
directa a PostgreSQL encontró **88 contenidos cuyo `texto_original`
contiene literalmente `Rita` o `Soria`**. Al cruzarlos con los IDs que
la Presentación Contextual había asignado a la opción Rita Soria se
obtuvo:`\n`{=tex}- 88 menciones literales Rita/Soria;`\n`{=tex}- 36
coincidencias recuperadas entre los IDs clasificados por
DATOS;`\n`{=tex}- 52 contenidos con Rita/Soria que no estaban asignados
a esa opción mediante ese cruce
textual.`\n`{=tex}`\nLa `{=tex}Presentación Contextual original
informaba 37 evidencias para Rita. La diferencia 37 vs. 36 se explica
porque uno de los 37 IDs clasificados no aparece en la búsqueda literal
`Rita|Soria`; debe inspeccionarse por ID antes de juzgarlo, porque puede
tratarse de una referencia contextual/indirecta
válida.`\n`{=tex}`\nLa `{=tex}auditoría encontró falsos negativos
candidatos muy claros, incluyendo formulaciones como:`\n`{=tex}-
`Voto a Rita Soria ...`;`\n`{=tex}- `Voto Rita Soria ...`;`\n`{=tex}-
`A Rita Soria obvio`;`\n`{=tex}-
`Rita Soria sin ninguna duda`;`\n`{=tex}- numerosas respuestas formadas
únicamente por `Rita Soria`, `Rita` o variantes ortográficas
equivalentes.`\n`{=tex}`\nAl `{=tex}mismo tiempo, el conjunto de 52
contiene casos que **no deben clasificarse automáticamente** como
respuesta favorable a Rita: críticas, rechazo explícito, comparaciones
entre opciones, comentarios sobre quienes la votarían, evaluaciones de
varios candidatos y simples menciones. Por lo tanto, buscar nombres no
puede convertirse en el clasificador productivo. La búsqueda literal
sólo fue una herramienta de auditoría.`\n`{=tex}`\n`{=tex}\### Regla
general descubierta: respuesta explícita vs. respuesta
contextual`\nSe `{=tex}identificó una regla universalizable que debe
incorporarse a la Presentación
Contextual:`\n`{=tex}`\n`{=tex}`text\nCuando el Marco contiene una pregunta con opciones explícitas,\nuna evidencia formada únicamente por una de esas opciones puede\nconstituir una respuesta contextual inequívoca.\n\nNo requiere necesariamente verbos como elegir, votar, preferir,\ncomprar, usar o apoyar.\n``\n`{=tex}`\nEjemplo`{=tex}
abstracto:`\n`{=tex}`\n`{=tex}`text\nPregunta: ¿Cuál elegís? A / B / C\nRespuesta: B\n``\n`{=tex}`\n`{=tex}`B`
puede ser una respuesta contextual válida aunque no diga `Elijo B`. Esto
debe distinguirse de una mera mención de B dentro de una
conversación.`\n`{=tex}`\nLa `{=tex}regla anterior es general y no debe
implementarse como alias o condición específica del corpus político
utilizado para la prueba.`\n`{=tex}`\n`{=tex}\### Revisión de
`SemanticBatchRunner``\nSe `{=tex}inspeccionó
`app/services/semantic/batch_runner.py`. No se encontró evidencia de
pérdida física de contenidos entre
lotes.`\n`{=tex}`\nComportamiento`{=tex} confirmado:`\n`{=tex}- divide
`entrada.contenidos` en lotes de tamaño configurable;`\n`{=tex}- ejecuta
cada lote independientemente;`\n`{=tex}- hace `append` de cada
`ResultadoLoteSemantico`;`\n`{=tex}- conserva `contenido_ids` por
lote;`\n`{=tex}- devuelve todos los resultados parciales;`\n`{=tex}- no
consolida ni persiste por sí
mismo.`\n`{=tex}`\nConclusión `{=tex}provisional: **el batching no está
borrando ni reemplazando resultados anteriores**. Debe mantenerse como
estrategia técnica, pero nunca como frontera conceptual del
corpus.`\n`{=tex}`\nPrincipio`{=tex}
obligatorio:`\n`{=tex}`\n`{=tex}`text\nProcesar por lotes puede fragmentar el cálculo,\npero nunca debe fragmentar, sustituir ni reducir el corpus.\n``\n`{=tex}`\n`{=tex}\###
Revisión de `_preparar_para_consolidacion``\nSe `{=tex}verificó que
`AnalisisSemanticoService._preparar_para_consolidacion()`:`\n`{=tex}-
serializa todos los lotes;`\n`{=tex}- conserva sus
`contenido_ids`;`\n`{=tex}- construye además `evidencias_contexto` desde
**todos los contenidos originales de `entrada.contenidos`**, indexados
por `contenido_id`.`\n`{=tex}`\nPor `{=tex}lo tanto, el consolidador
dispone de un índice transitorio completo de evidencia original para
resolver ambigüedades. No se encontró aquí la causa de los contenidos
omitidos por Presentación.`\n`{=tex}`\n`{=tex}\### Revisión de
`generar_presentacion()``\nSe `{=tex}confirmó un dato decisivo:
Presentación **no depende solamente del material que sobrevivió a los
hallazgos semánticos**. Antes de llamar al provider vuelve a consultar
PostgreSQL por todos los `Contenido` de la ingesta y construye una lista
con:`\n`{=tex}- `contenido_id`;`\n`{=tex}- `tipo`;`\n`{=tex}-
`texto_original`.`\n`{=tex}`\nLuego `{=tex}envía al
`GeminiRelationProvider.interpretar_presentacion()`:`\n1`{=tex}. Marco
de análisis;`\n2`{=tex}. resultado semántico consolidado
persistido;`\n3`{=tex}. evidencia original de la
ingesta.`\n`{=tex}`\nEsto `{=tex}permite concluir que los contenidos
omitidos en el resultado contextual **seguían disponibles al momento de
generar la Presentación**. La causa principal auditada se desplaza, por
tanto, hacia el contrato de `interpretar_presentacion()` y las
validaciones posteriores.`\n`{=tex}`\n`{=tex}\### Problema estructural 1
--- contrato contextual no exhaustivo`\nEl `{=tex}prompt actual dice
`Para cada evidencia`, pero el JSON de salida sólo exige:`\n`{=tex}-
`opciones[].contenido_ids`;`\n`{=tex}-
`no_clasificables`.`\n`{=tex}`\nNo `{=tex}existe una categoría
`NO_RESPONDE` ni una validación que obligue a explicar todos los IDs
recibidos. En consecuencia, el proveedor puede omitir evidencias sin
violar el esquema.`\n`{=tex}`\nEsto `{=tex}explica el déficit observado
en t1:`\n`{=tex}- 326 evidencias disponibles informadas por
Presentación;`\n`{=tex}- 149 clasificables;`\n`{=tex}- 114 no
clasificables;`\n`{=tex}- 149 + 114 = 263;`\n`{=tex}- **63 evidencias
quedan sin estado contextual
explícito**.`\n`{=tex}`\nEste `{=tex}comportamiento está permitido por
el código actual y debe corregirse antes de considerar cerrados los
informes finales.`\n`{=tex}`\n`{=tex}\### Problema estructural 2 ---
`NO_CLASIFICABLE` mezcla situaciones distintas`\nLa `{=tex}arquitectura
actual no distingue adecuadamente:`\n`{=tex}- una evidencia que sí
responde a la pregunta pero no permite elegir una única
opción;`\n`{=tex}- una evidencia que directamente no responde al
Marco.`\n`{=tex}`\nEjemplos `{=tex}conceptuales:`\n`{=tex}- `Ninguna` →
responde, pero no corresponde a una de las opciones
propuestas;`\n`{=tex}- `A o B` → responde, pero es
ambigua/múltiple;`\n`{=tex}- publicidad o discusión ajena a la pregunta
→ no responde.`\n`{=tex}`\nContrato `{=tex}propuesto para la próxima
corrección:`\n`{=tex}`\n`{=tex}`text\nRESPONDE_CLASIFICABLE(option)\nRESPONDE_NO_CLASIFICABLE(reason)\nNO_RESPONDE(reason)\nCONFLICTO\n``\n`{=tex}`\n`{=tex}`CONFLICTO`
debe ser determinado/validado por DATOS cuando un mismo `contenido_id`
aparece asignado a más de una opción.`\n`{=tex}`\n`{=tex}\### Problema
estructural 3 --- conflicto de asignación resuelto por
orden`\nEn `{=tex}`generar_presentacion()` el código actual mantiene
`ids_clasificados` y, al procesar cada opción, elimina IDs ya vistos.
Esto produce un comportamiento **first-wins**: si el provider propone la
misma evidencia para dos opciones, queda adjudicada a la primera opción
recorrida.`\n`{=tex}`\nEsto `{=tex}es metodológicamente incorrecto
porque el orden del JSON no debe decidir la
clasificación.`\n`{=tex}`\nCorrección `{=tex}acordada para la próxima
etapa:`\n`{=tex}- detectar previamente IDs presentes en más de una
opción;`\n`{=tex}- retirarlos de todas las opciones;`\n`{=tex}-
marcarlos como `CONFLICTO` o respuesta ambigua;`\n`{=tex}- no incluirlos
en el denominador de respuestas inequívocamente
clasificables.`\n`{=tex}`\n`{=tex}\### Problema estructural 4 --- uso
demasiado restrictivo de "explícitamente"`\nEl `{=tex}prompt actual
indica que sólo debe clasificarse una respuesta cuando la evidencia
permita hacerlo `explícitamente`. La auditoría mostró que esta
formulación puede producir tratamientos inconsistentes de respuestas
contextuales breves.`\n`{=tex}`\nRedacción`{=tex} conceptual acordada
para la
corrección:`\n`{=tex}`\n`{=tex}`text\nClasificá una evidencia respecto del Marco solamente cuando\nla relación entre la evidencia y el Marco permita determinar\nuna respuesta inequívoca.\n\nLa respuesta puede ser:\n- explícita por sí misma; o\n- contextual, cuando su significado como respuesta surge\n  inequívocamente de la pregunta y sus opciones.\n\nNo confundas una mera mención de una opción con una respuesta.\n``\n`{=tex}`\nSe`{=tex}
conserva como regla
fundamental:`\n`{=tex}`\n`{=tex}`text\nmención ≠ apoyo ≠ preferencia ≠ elección\n``\n`{=tex}`\n`{=tex}\###
Invariante matemática que debe imponer DATOS`\nLa `{=tex}exhaustividad
no debe quedar confiada al LLM. Python debe validar la salida del
proveedor.`\n`{=tex}`\nPara `{=tex}el universo de evidencias elegibles
debe
cumplirse:`\n`{=tex}`\n`{=tex}`text\nRESPONDE_CLASIFICABLE\n+ RESPONDE_NO_CLASIFICABLE\n+ NO_RESPONDE\n+ CONFLICTO\n= TOTAL_EVIDENCIAS_ELEGIBLES\n``\n`{=tex}`\nAdemás`{=tex}:`\n`{=tex}-
cada `contenido_id` debe quedar exactamente en un estado;`\n`{=tex}- las
categorías deben ser disjuntas;`\n`{=tex}- ningún ID inventado puede
sobrevivir la validación;`\n`{=tex}- ningún ID elegible puede
desaparecer silenciosamente;`\n`{=tex}- las cantidades y proporciones
continúan siendo calculadas por DATOS, no por
Gemini.`\n`{=tex}`\nDebe `{=tex}definirse explícitamente el universo
elegible. En t1 existen 326 contenidos y 325 contenidos textuales
analizados semánticamente; antes de implementar la invariante se debe
decidir de forma determinista si Presentación contextual trabaja con los
325 textos elegibles o con otro subconjunto definido por reglas técnicas
explícitas. No debe quedar a criterio del
proveedor.`\n`{=tex}`\n`{=tex}\### `GeminiRelationProvider.resolver()` y
Consolidator V4`\nNo `{=tex}se encontró motivo en esta auditoría para
modificar `resolver()` ni para volver a ajustar `SemanticConsolidator`
V4. La resolución de relaciones está separada de la Presentación
Contextual y su prompt indica que no debe reanalizar el
corpus.`\n`{=tex}`\nDecisión`{=tex}: **no retocar V4 con este corpus**.
El segundo corpus/cliente será la prueba posterior de
generalización.`\n`{=tex}`\n`{=tex}\### Implicancias para el informe
final`\nLa`{=tex} Presentación final acordada sigue siendo:`\n1`{=tex}.
`Resultado de la consulta` --- distribución de respuestas/preferencias
explícitas o contextuales inequívocas observadas en la
evidencia;`\n2`{=tex}. `¿Qué está pasando?` --- 3 a 5 temas principales
consolidados;`\n3`{=tex}. `¿Qué dice la gente?` --- posturas/expresiones
agrupadas y trazables;`\n4`{=tex}. `Temas que requieren atención` ---
emergentes/sensibles, sin convertir alegaciones en hechos;`\n5`{=tex}.
`Evidencia` --- acceso a contenidos
originales.`\n`{=tex}`\nEl `{=tex}gráfico contextual no debe titularse
`intención de voto`. Debe presentarse como resultado observado en esta
evidencia/captura, sin extrapolación poblacional. El orden de opciones
debe provenir del Marco/fuente y no ordenarse como
ranking.`\n`{=tex}`\nLa`{=tex} cantidad mostrada en bloques de
presentación no debe confundirse con prevalencia cuando sólo se
enviaron/seleccionaron ejemplos. Si se desea frecuencia real por tema,
DATOS deberá reconstruirla determinísticamente mediante la unión de los
`contenido_id` de los hallazgos originales
correspondientes.`\n`{=tex}`\n`{=tex}\### Correcciones exactas
pendientes para la próxima sesión`\n1`{=tex}. Modificar **sólo la capa
de Presentación Contextual** en primera instancia.`\n2`{=tex}. En
`gemini_relation_provider.py`, reformular `interpretar_presentacion()`
para distinguir respuesta explícita, respuesta contextual, respuesta no
clasificable y no respuesta.`\n3`{=tex}. Hacer exhaustivo el contrato de
salida para que toda evidencia elegible tenga estado.`\n4`{=tex}. En
`analisis_semantico_service.py`, reemplazar `first-wins` por detección
determinista de conflictos.`\n5`{=tex}. Validar matemáticamente
cobertura total, unicidad y disjunción de IDs.`\n6`{=tex}. Definir
determinísticamente `evidencias_elegibles` antes de invocar/validar al
provider.`\n7`{=tex}. Corregir lenguaje de presentación para evitar
`intención de voto` y expresiones equivalentes que excedan lo
observado.`\n8`{=tex}. Regenerar **solamente Presentación de t1**, sin
volver a ejecutar los 13 batches ni modificar V4.`\n9`{=tex}. Comprobar
que el nuevo resultado explique el 100% del universo
elegible.`\n10`{=tex}. Repetir auditoría sobre Gastón y opciones de baja
frecuencia (Gerardo, Soledad, Ignacio) para medir falsos
positivos/negativos sin tomar ninguna distribución externa como verdad
de referencia.`\n11`{=tex}. Repetir Presentación sobre t2 y verificar
estabilidad metodológica entre capturas.`\n12`{=tex}. Sólo después
cerrar UI/gráfico/informe final y evaluar persistencia de la
Presentación.`\n`{=tex}`\n`{=tex}\### Criterio de éxito para cerrar
informes`\nLa `{=tex}capa final podrá considerarse lista
cuando:`\n`{=tex}- ninguna evidencia elegible quede sin
estado;`\n`{=tex}- ninguna evidencia se cuente en dos
opciones;`\n`{=tex}- las respuestas contextuales inequívocas se
reconozcan consistentemente;`\n`{=tex}- menciones, críticas y
comparaciones no se conviertan automáticamente en elección;`\n`{=tex}-
`ninguno`, múltiples opciones y otras respuestas válidas se distingan de
contenido ajeno al Marco;`\n`{=tex}- cada cifra sea reproducible desde
`contenido_id`;`\n`{=tex}- las proporciones sean calculadas
determinísticamente;`\n`{=tex}- la presentación preserve temas
emergentes fuera del Marco;`\n`{=tex}- el informe sea comprensible para
el usuario sin perder acceso a la evidencia y al detalle
técnico.`\n`{=tex}`\n`{=tex}\### Estado al cierre del
25/09/2026`\n`{=tex}- Auditoría Rita/Soria: **REALIZADA**.`\n`{=tex}-
Pérdida física por batching: **NO OBSERVADA** en `SemanticBatchRunner`
ni en `_preparar_para_consolidacion`.`\n`{=tex}- Evidencia original
disponible en Presentación: **CONFIRMADO**.`\n`{=tex}- Contrato
contextual no exhaustivo: **CONFIRMADO**.`\n`{=tex}- 63 evidencias t1
sin estado contextual en la salida actual: **CONFIRMADO por aritmética
de la salida**.`\n`{=tex}- `first-wins` ante asignación múltiple:
**CONFIRMADO EN CÓDIGO**.`\n`{=tex}- Necesidad de reconocer respuestas
contextuales inequívocas: **CONFIRMADA POR AUDITORÍA**.`\n`{=tex}-
Correcciones de código: **PENDIENTES; deliberadamente no aplicadas
hoy**.`\n`{=tex}- `SemanticConsolidator` V4: **CONGELADO** para este
corpus.`\n`{=tex}- Próximo objetivo: corregir Presentación Contextual y
cerrar informes finales con cobertura exhaustiva, trazabilidad y reglas
generales.`\n`{=tex}`\n`{=tex}---`\n`{=tex}`\n*`{=tex}\*Última
actualización:\*\* 25/09/2026 --- checkpoint 8.3 / auditoría contextual
t1 completada; batching descartado provisionalmente como causa de
pérdida de evidencia; falla de exhaustividad y conflicto por orden
localizada en Presentación Contextual; reglas generales y plan de
corrección documentados para la próxima sesión.`\n`{=tex}

## 20. CHECKPOINT 8.4 --- MARCOS DE INTERPRETACIÓN POR ESCUCHA Y MARCO GENERAL DE PROYECTO

**Estado: ARQUITECTURA APROBADA --- 26/09/2026**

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

-   La presentación individual de una Escucha usa exclusivamente el
    Marco propio de esa Escucha.
-   `Proyecto.marco_analisis` NO se usa como fallback para una Escucha
    individual.
-   Vincular una Escucha a un Proyecto NO cambia ni reemplaza su Marco
    de interpretación.
-   Una Escucha sin Marco propio debe declararlo explícitamente; DATOS
    no debe heredar silenciosamente el Marco General del Proyecto.
-   El Marco General del Proyecto queda reservado para la futura
    comparación/consolidación transversal de varias Escuchas
    (`T1 + T2 + T3 + ... + Tn`).
-   El análisis semántico V4 de una Ingesta continúa siendo
    independiente de Escucha y Proyecto: describe qué contiene la
    evidencia.
-   El Marco de la Escucha responde a cómo interpretar esa evidencia
    particular.
-   El Marco General del Proyecto responde a cómo interpretar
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

-   Extender `Escucha` con un `marco_analisis` nullable (Marco de
    interpretación).
-   Extender los schemas existentes de Escucha; reutilizar CRUD, PATCH y
    servicio actuales.
-   No crear un `MarcoService`, tabla paralela ni endpoint CRUD
    específico si el mecanismo existente de Escucha cubre la
    actualización.
-   Adaptar posteriormente `generar_presentacion()` para trabajar con la
    Escucha explícita y su Marco propio.
-   Transportar posteriormente `escucha_id` por el frontend hasta
    Presentación/Informe.
-   Mantener `Proyecto.marco_analisis` existente, redefinido
    funcionalmente como Marco General del Proyecto.

### Componentes congelados / fuera de alcance de este cambio

No modificar por este cambio:

-   análisis semántico V4;
-   `SemanticBatchRunner`;
-   consolidación V4;
-   persistencia de resultados semánticos;
-   evidencia original ni `contenido_id`;
-   controles exhaustivos de clasificación contextual ya validados;
-   procesamiento por lotes append-only y preservación de evidencias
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

**Actualización 8.4:** 26/09/2026 --- auditoría de modelo, schemas,
servicio, repositorio, router de Escucha y endpoint de presentación;
aprobada separación estricta entre Marco de Escucha y Marco General de
Proyecto.

# CHECKPOINT 8.5 --- INGESTA MULTICANAL, INSTAGRAM Y TRAZABILIDAD DEL PARSER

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

-   Facebook → `FacebookPDFParser()`
-   Instagram → `InstagramPDFParser()`

Identidades verificadas en ejecución:

``` text
Facebook: ('DATOS Facebook PDF Parser', '1.0')
Instagram: ('DATOS Instagram PDF Parser', '1.0')
```

`FuenteParser.obtener_identidad_parser_pdf(canal)` expone la identidad
del parser registrado sin agregar lógica específica de plataforma al
servicio de ingesta.

## Regresión Facebook --- cerrada y congelada

La extracción de la lógica histórica de Facebook hacia
`app/analytics/parsers/facebook_pdf_parser.py` no alteró el resultado
del corpus de control.

Regresión T2 validada:

-   349 registros
-   29 páginas
-   298 autores únicos
-   26 respuestas
-   4 truncados
-   9 editados
-   sin errores ni advertencias

Conclusión: refactor estructural aprobado; no modificar el parser
Facebook por el trabajo de Instagram.

## InstagramPDFParser v1 --- validación del corpus actual

Archivo de captura de control: `martinmiguelporretti.pdf`, obtenido
mediante impresión directa a PDF de Instagram.

Resultado final del dry-run:

-   134 registros
-   23 páginas
-   101 autores únicos
-   32 registros clasificados como respuestas por la lógica v1
-   0 truncados
-   3 editados
-   sin errores ni advertencias
-   0 contaminaciones detectadas de UI/footer en la auditoría realizada

Se corrigió únicamente una anomalía técnica de orden de texto producida
por la extracción PDF para los marcadores `· Editado`. La normalización
convierte variantes como `· Editado4 sem` a la forma esperada antes del
reconocimiento. No constituye ajuste semántico del corpus.

Interacciones observables auditadas en la captura:

-   87 registros con valor visible de `Me gusta`
-   suma de valores visibles: 267
-   máximo observado en un registro: 22

Regla metodológica: estos valores son interacciones visibles de la
captura. No equivalen a personas, apoyo político ni votos.

## Deuda estructural conocida del parser Instagram

El parser v1 queda cerrado para el corpus actual, pero NO se considera
resuelta todavía la relación jerárquica de respuestas de Instagram.

Pendientes explícitos:

-   una mención inicial `@usuario` no demuestra por sí sola que el
    comentario sea una respuesta;
-   pueden existir respuestas anidadas sin mención inicial;
-   `responde_a` debe representar la mención visible independientemente
    de la clasificación estructural `COMENTARIO/RESPUESTA`;
-   la futura relación padre-hijo debe aprovechar señales de
    anidamiento/UI cuando sean recuperables;
-   evaluar deduplicación genérica de solapamientos en límites de
    página;
-   decidir posteriormente si la publicación/caption debe persistirse
    como contenido `PUBLICACION`.

No ajustar estas reglas utilizando conclusiones políticas o semánticas
del corpus.

## Sanitización genérica para persistencia PostgreSQL

Durante la primera persistencia real de Instagram se detectó un error
PostgreSQL por caracteres NUL (`0x00`) presentes en texto extraído del
PDF.

La solución se implementó en `app/services/importador_fuente_service.py`
como normalización técnica y genérica previa a persistencia:

-   `_sanitizar_texto_bd(...)` elimina `\x00` de campos de texto;
-   `_sanitizar_json_bd(...)` elimina recursivamente `\x00` de strings
    dentro de dict/list/tuple destinados a JSON;
-   se sanitizan autor visible, texto original, fecha visible,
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

-   `IngestaService.eliminar_vacia(...)` rechaza con 409 una ingesta con
    registros;
-   `IngestaRepository.eliminar(...)` realiza delete + commit;
-   `DELETE /ingestas/{ingesta_id}` verifica acceso al cliente antes de
    eliminar;
-   tras borrar la fila se intenta eliminar exclusivamente el directorio
    físico cuyo nombre coincide exactamente con el UUID de la ingesta;
-   un fallo de limpieza física posterior al borrado de DB no genera un
    falso error HTTP.

Frontend:

-   acción DELETE incorporada en API;
-   botón de eliminación visible únicamente para ingestas con cero
    registros;
-   confirmación previa y recarga del contexto.

Dos ingestas fallidas/vacías de las primeras pruebas de Instagram fueron
eliminadas. También se limpiaron sus directorios huérfanos. Las ingestas
válidas con registros permanecen protegidas.

## Estado al cierre 8.5

CERRADO:

-   dispatcher multicanal PDF;
-   regresión Facebook;
-   InstagramPDFParser v1 para el corpus actual;
-   sanitización NUL previa a PostgreSQL;
-   ingesta productiva Instagram de 134 registros;
-   identidad dinámica de parser en nuevas ingestas;
-   corrección de metadata de la ingesta Instagram existente;
-   DELETE seguro para ingestas vacías + limpieza física acotada.

PENDIENTE / NO CONFUNDIR CON BUGS CERRADOS:

-   mejorar jerarquía real comentario/respuesta de Instagram;
-   resolver posibles solapamientos de página de forma genérica;
-   decidir persistencia de caption/publicación;
-   continuar luego con análisis/presentación de esta evidencia según el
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

## CHECKPOINT 8.6 --- INSTAGRAM: REPARACIÓN DE PERSISTENCIA DE AUTOR/TEXTO (2026-09-28)

### Incidente detectado en Resultados

Tras completar correctamente la ingesta Instagram
`5fbd5d22-38bc-430c-a763-70493aa265ba` (`martinmiguelporretti.pdf`, 134
registros, estado COMPLETADA), la pantalla de Resultados mostraba una
contradicción:

-   134 contenidos recuperados.
-   101 actores únicos.
-   102 comentarios y 32 respuestas.
-   87 registros con interacción visible; total visible normalizado 267.
-   Parser correctamente identificado como
    `DATOS Instagram PDF Parser · 1.0`.
-   Pero cobertura: `Texto recuperado 0%` y `Autor identificado 0%`.
-   En Evidencia del contexto cada fila aparecía como
    `Autor no identificado` y `Sin texto recuperado`, aunque sí
    conservaba tipo, `responde_a`, fecha visible, interacción y
    confianza.

### Diagnóstico confirmado

Consulta directa a PostgreSQL sobre los primeros contenidos de la
ingesta confirmó:

-   `autor_visible_original = NULL`
-   `texto_original = NULL`
-   `responde_a_visible` sí persistido cuando correspondía.

El problema NO estaba en el frontend.

Se volvió a ejecutar `InstagramPDFParser` sobre el `original.pdf`
almacenado, sin escritura en base. Resultado:

-   134 registros exactos.
-   autores presentes en el parser.
-   textos presentes en el parser (salvo dos registros sin cuerpo
    textual).
-   ejemplos iniciales recuperados correctamente: `al.ejandra9275`,
    `losada_g`, `junior_solari`, `silvia_anaflores`,
    `martinmiguelporretti` con sus respectivos textos.

Por lo tanto:

`InstagramPDFParser -> OK`

`ResultadoParseo -> OK`

`ImportadorFuenteService / construcción de Contenido -> BUG`

### Causa raíz

En `app/services/importador_fuente_service.py` ya se
calculaban/sanitizaban las variables:

-   `autor_visible`
-   `texto_original`
-   `fecha_visible`
-   `responde_a_visible`

pero el constructor `Contenido(...)` omitía por completo:

-   `autor_visible_original`
-   `texto_original`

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

-   134 contenidos.
-   134 con `registro_importacion`.
-   134 valores únicos.
-   rango completo 1..134.
-   ningún faltante.

Se volvió a parsear el `original.pdf` y se repararon IN SITU únicamente:

-   `autor_visible_original`
-   `texto_original`

emparejando registro parseado N con
`Contenido.metadata_original["registro_importacion"] == N`.

No se modificaron UUID, actores, tipos, respuestas, interacciones,
confianza, metadata, archivo ni identidad de la ingesta.

Resultado de reparación:

-   `REPARADOS: 134`
-   `CON AUTOR: 134`
-   `CON TEXTO: 132`

Los dos registros sin texto se mantienen sin inventar contenido; deben
inspeccionarse aparte para determinar si son observaciones legítimas sin
cuerpo textual. No reabrir el parser por este dato sin evidencia
adicional.

### Verificación visual

Tras refrescar Resultados, la interfaz muestra correctamente:

-   autores reales;
-   textos originales;
-   tipo COMENTARIO/RESPUESTA;
-   destinatario visible de respuestas;
-   fecha visible;
-   interacciones visibles;
-   confianza de extracción;
-   134 de 134 contenidos.

El incidente de `Autor no identificado / Sin texto recuperado` queda
RESUELTO.

### Estado al cierre 8.6

-   Instagram parser: operativo para el corpus actual, 134 registros.
-   Identidad parser: `DATOS Instagram PDF Parser · 1.0` corregida en
    código y en la ingesta existente.
-   Persistencia NUL: sanitización genérica activa.
-   Persistencia autor/texto: causa raíz corregida.
-   Ingesta existente: reparada sin reimportación y sin pérdida de IDs.
-   Próximo paso funcional: revisar el flujo/botón `Analizar evidencia`
    sobre esta ingesta Instagram ya reparada.
-   Mantener pendientes estructurales previamente documentados
    (clasificación de replies por @mention, nesting visual, posible
    PUBLICACION/caption, overlap de páginas) separados de este incidente
    ya cerrado.

# CHECKPOINT 8.7 --- PLAN DE INFORME ADAPTATIVO Y REGLA DE 0 LLAMADAS REDUNDANTES A IA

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

-   estructura `CERRADA` con categorías → `DISTRIBUCION_CATEGORICA`;
    cantidades y proporciones habilitadas con base metodológica
    explícita.
-   estructura `ABIERTA` → `OPINION_ABIERTA`; cantidades habilitadas,
    proporciones no protagonistas; componentes previstos: resumen
    ejecutivo, cobertura, mapa de posiciones, argumentos, tensiones,
    problemas/necesidades, emergentes, evidencias y metodología.

La decisión no depende del canal. Facebook e Instagram atraviesan el
mismo motor; el tipo de informe deriva de la estructura analítica y del
Marco, no de plantillas específicas por red social.

## Regla central --- 0 llamadas redundantes a la IA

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

-   V4 continúa respondiendo qué contiene la evidencia y permanece
    independiente de Escucha/Proyecto.
-   El Marco propio de la Escucha continúa determinando cómo se
    interpreta esa evidencia particular.
-   `PresentacionContextual` y sus checkpoints/reanudación no se
    reemplazan.
-   Las categorías cerradas ya validadas no se reinterpretan ni se
    sobrescriben desde el Plan de Informe.
-   No se fabrican categorías para forzar gráficos en estructuras
    abiertas.
-   Porcentajes, promedios o distribuciones sólo pueden mostrarse con
    universo/base/denominador metodológicamente definidos.
-   Los hallazgos deben permanecer trazables a evidencia real mediante
    `contenido_id`.

## Estado de prueba

-   Caso cerrado de Facebook: informe existente preservado; distribución
    categórica, cantidades, proporciones y cobertura continúan
    operativas.
-   Caso abierto de Instagram: endpoint de presentación validado HTTP
    200 y ejecución rápida por reutilización de resultados;
    `PlanInformeContextual V1` devolvió `OPINION_ABIERTA`, estructura
    `ABIERTA`, proporciones no protagonistas y componentes analíticos
    abiertos.

## Próximo foco aprobado

Cerrar el **informe final para usuario** aprovechando primero los datos
ya disponibles. La prioridad deja de ser agregar nuevas llamadas o
nuevas capas de IA y pasa a ser componer un informe útil, llamativo,
trazable y eficiente a partir de V4 + Presentación Contextual + Plan de
Informe.

# CHECKPOINT 8.8 --- CONSOLIDACIÓN SEMÁNTICA GLOBAL Y LECTURA ANALÍTICA TRAZABLE

**Actualización 8.8:** 30/09/2026

## Objetivo

Cerrar el faltante cualitativo del informe final sin introducir una
llamada posterior exclusiva para "fabricar conclusiones". La lectura
analítica general pasa a producirse durante la propia consolidación
semántica global de V4, permanece independiente del Marco de Escucha y
se persiste junto al resultado semántico para reutilización posterior.

## Cambios implementados

Se actualizaron los contratos y la consolidación semántica en:

-   `app/services/semantic/relation_provider.py`
-   `app/services/semantic/gemini_relation_provider.py`
-   `app/services/semantic/consolidator.py`

La consolidación relacional deja de resolverse mediante múltiples
llamadas independientes por categoría y pasa a una resolución global
integrada. En esa misma respuesta se solicita y valida
`lectura_analitica`, con los siguientes componentes:

-   `sintesis_general`
-   `conclusiones`
-   `argumentos`
-   `tensiones`
-   `advertencias`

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

-   parser JSON más tolerante a wrappers técnicos y fences Markdown;
-   extracción acotada del objeto entre el primer `{` y el último `}`
    cuando existe texto envolvente;
-   no se intenta completar ni "reparar" JSON truncado;
-   diagnóstico de longitud y `finish_reason` sin imprimir el cuerpo
    completo ni comentarios;
-   payload global compactado para reducir tokens de entrada.

La traza incorporada es:

``` text
[GEMINI][JSON] longitud=... finish_reason=...
```

## Validación productiva --- caso Instagram / Enduro Pinamar

Ingesta validada:

`5fbd5d22-38bc-430c-a763-70493aa265ba`

Resultado de la nueva ejecución:

-   132 contenidos analizados.
-   6/6 lotes completados.
-   respuesta global: `longitud=6073`.
-   `finish_reason=FinishReason.STOP`, por lo que la generación terminó
    normalmente y no por corte de tokens.
-   endpoint `POST /semantico/analizar`: HTTP 200.
-   estado persistido: `ANALIZADO`.
-   método persistido: `SEMANTICA_RELACIONAL_GLOBAL_V5`.
-   `lectura_analitica` persistida y no vacía.
-   relaciones semánticas globales persistidas.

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

-   "En la conversación analizada..."
-   "Los comentarios críticos sostienen..."
-   "Una postura expresada plantea..."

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

-   Consolidación semántica global: OPERATIVA.
-   Fallback determinista ante fallo del proveedor: preservado.
-   Parser global JSON 1.2.1: VALIDADO con `FinishReason.STOP`.
-   Lectura analítica general: PERSISTIDA y TRAZABLE.
-   Independencia de V4 respecto del Marco: preservada.
-   No volver a ejecutar la ingesta Enduro sólo para validar este
    checkpoint.
-   No agregar nuevas capas de IA antes de cerrar la presentación final.

## Próximo foco aprobado

Integrar `lectura_analitica` en `InformeEscucha` junto con el resultado
del Marco y `PlanInformeContextual`, reemplazando el cierre basado en
contadores por una presentación final orientada al usuario:

1.  resultado contra el Marco de análisis;
2.  bloque destacado "Lectura de la conversación";
3.  claves analíticas compactas;
4.  argumentos y tensiones relevantes;
5.  evidencias representativas con acceso al comentario original;
6.  metodología compacta;
7.  CSS de pantalla/impresión y PDF más atractivo, evitando páginas
    vacías y cortes innecesarios.

La prioridad inmediata es UX/informe/CSS. No ampliar IA salvo que
aparezca una necesidad analítica nueva y demostrable.

# CHECKPOINT 8.9 --- PROYECTO, CONTEXTO INICIAL Y PLANIFICADOR MULTIPROVEEDOR

**Actualización 8.9:** 02/10/2026

## Objetivo

Extender DATOS desde el informe individual de Escucha hacia una
arquitectura centrada en Proyecto, incorporando un Contexto Inicial
trazable (T0 funcional) y un Planificador inteligente de investigación
con proveedores de IA intercambiables y fallback controlado.

## Estado del informe de Escucha

-   `InformeEscucha` C5: CERRADO.
-   Impresión formal: sidebar oculto mediante CSS de impresión y
    acciones del informe ocultas con `.informe-escucha-page__acciones`.
-   Se mantiene el botón de impresión desde la UI como camino principal.
-   El informe individual de Escucha permanece autónomo; el Proyecto lo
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

## Regla temporal T0 / T1...Tn

-   T0 se define funcionalmente como **Estado de conocimiento inicial
    del Proyecto**.
-   T0 no se sobrescribe cuando aparece información nueva.
-   La evidencia histórica puede ser anterior a la creación del
    Proyecto.
-   T1...Tn serán estados/cortes analíticos, no cada operación técnica.
-   No se crea todavía una tabla genérica de `Tiempos`; la regla
    funcional para nuevos cortes se resolverá cuando se implemente
    evolución.
-   Comparación estricta sólo cuando instrumentos/universos/bases sean
    suficientemente comparables. Entre fuentes heterogéneas, la
    evolución se expresa de forma contextual (aparece, persiste, cambia,
    pierde presencia, contradice, etc.) sin fabricar series
    porcentuales.

## Contexto Inicial del Proyecto --- P2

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

-   Proyecto: `Rita Soria`
-   proyecto_id: `f7975528-7872-430e-bbb1-d2fbc589b345`
-   Contexto Inicial id: `4be0f594-7e89-4646-aeea-a05d92c97788`
-   estado actual: `BORRADOR`
-   ámbito configurado: `Villa Cura Brochero, Córdoba, Argentina`
-   `sintesis`: null hasta realizar investigación real y revisión
    humana.

## Fuentes y Hallazgos del Contexto Inicial --- P2.3

Se decidió NO reutilizar directamente `Fuente` de Escucha para las
fuentes documentales del Contexto Inicial. Una fuente operacional de
Escucha y una fuente documental de contexto pueden compartir
URL/plataforma, pero cumplen roles epistemológicos diferentes.

Nuevos modelos:

-   `FuenteContextoProyecto`
-   `HallazgoContextoProyecto`
-   tabla N:M `hallazgo_fuente_contexto`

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

-   `8071299c022d`: Contexto Inicial de Proyecto.
-   `7809736f6f1a`: Fuentes, Hallazgos y relación N:M.

## Plan de Investigación del Contexto --- P2.4

Se incorporó `PlanInvestigacionContexto` como entidad propia, asociada
en plural a `ContextoInicialProyecto` para conservar historial en lugar
de sobrescribir planes anteriores.

Campos actuales del plan:

-   `estado`
-   `objetivo`
-   `preguntas`
-   `ejes`
-   `criterios_fuente`
-   `exclusiones`
-   `creado_en`

Migración aplicada:

-   `eca71fab02ba`: agrega `planes_investigacion_contexto`.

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

## Planificador multiproveedor --- P2.4.3

Se abandonó el acoplamiento directo a un único proveedor. Se implementó
un contrato común y selector con fallback controlado.

Archivos incorporados/ajustados:

-   `app/services/planificador_contexto_provider.py`
-   `app/services/planificador_contexto_openai.py`
-   `app/services/planificador_contexto_gemini.py`
-   `app/services/planificador_contexto_selector.py`
-   `app/services/planificador_contexto_service.py`

`PlanificadorProvider` define:

-   `nombre`
-   `modelo`
-   `esta_configurado()`
-   `generar(entrada)`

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

-   id: `248c7b6f-52a2-48c9-9ee4-a6566ca79414`
-   contexto_id: `4be0f594-7e89-4646-aeea-a05d92c97788`
-   creado_en: `2026-10-02T20:47:59.995342-03:00`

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

-   Definir lifecycle/regeneración de Planes (el actual se resuelve por
    último `creado_en`).
-   Persistir proveedor/modelo del Plan.
-   Reforzar provenance de fuentes/hallazgos antes del Investigador real
    (snapshot/raw, hash, consulta, agente/modelo cuando corresponda).
-   Evitar aprobación de Contexto Inicial vacío/incompleto.
-   Revisar consistencia timezone en servicios que aún usan
    `datetime.now()` sin timezone explícito.
-   Mantener principio de 0 llamadas redundantes: reutilizar planes,
    hallazgos y síntesis persistidos cuando no cambió la
    evidencia/estado.

## Estado al cierre 02/10/2026

-   Proyecto como unidad operativa: DISEÑO DEFINIDO / implementación V1
    en curso.
-   Contexto Inicial: OPERATIVO en backend, Rita en BORRADOR.
-   Fuentes/Hallazgos de Contexto: CRUD mínimo y trazabilidad N:M
    VALIDADA.
-   Plan de Investigación: MODELO/API/PERSISTENCIA OPERATIVOS.
-   Planificador mock: VALIDADO y conservado sólo para desarrollo.
-   Contrato multiproveedor: OPERATIVO.
-   Gemini Planificador: OPERATIVO.
-   OpenAI Planificador: integrado como fallback, actualmente no
    requerido para la prueba.
-   Selector/fallback: OPERATIVO; indisponibilidad total → HTTP 503.
-   Primera generación inteligente: VALIDADA y PERSISTIDA.
-   Próximo checkpoint: trazabilidad `proveedor/modelo` → Investigador
    de Contexto.

------------------------------------------------------------------------

# CHECKPOINT 9.0 --- 03/10/2026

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

La IA no debe escribir directamente una "biografía" ni completar huecos
con conocimiento propio. Primero se reúne evidencia trazable; luego se
analiza; finalmente se sintetiza y se somete a revisión humana.

## 3. Planificador de Contexto --- CERRADO / VALIDADO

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

## 4. Investigador de Contexto --- contrato definido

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

## 5. Buscador de Contexto --- contrato definido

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

-   `BuscadorNoDisponibleError`: el proveedor de búsqueda no puede
    operar.
-   `DocumentoNoRecuperableError`: una fuente candidata concreta no pudo
    recuperarse.

Un 403/404 o un formato no soportado de una URL candidata no implica que
todo el buscador esté caído.

## 6. BuscadorContextoWeb v1.0 --- VALIDADO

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

## 10. Auditoría integral del backend --- decisión de arquitectura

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

No alcanza con un prompt que diga "no inventes".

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

**no pasar documentos "sueltos" directamente desde el buscador como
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

### PRUEBA A --- siguiente paso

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

-   No sobrescribir evidencia original con interpretación.
-   Preservar procedencia, fechas, URL, hash y versión de parser cuando
    corresponda.
-   Una misma evidencia puede participar en más de un contexto
    interpretativo sin duplicar falsamente la evidencia física.
-   Reingestas/snapshots sucesivos preservan histórico.
-   `ingesta_id` identifica evidencia física; el contexto analítico
    pertenece a la capa de interpretación.
-   Comentarios/interacciones no equivalen a población representativa.
-   Mención no equivale a apoyo, preferencia ni intención de voto.
-   No fabricar series porcentuales cuando las fuentes no son
    comparables.
-   Informes deben adaptarse al Marco de Interpretación y naturaleza de
    la evidencia; porcentajes no son siempre la salida principal.
-   Reutilizar resultados persistidos y evitar llamadas IA redundantes.
-   Mantener evidencia y conclusiones trazables.
-   En política, mantener neutralidad descriptiva y no producir
    rankings, ganadores ni predicciones electorales.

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

# CHECKPOINT 9.1 --- CIERRE 03/10/2026

## Proyecto → Marco → T0 analítico: pruebas D4/D5/D6 y estado para retomar

Este checkpoint continúa 9.0 y conserva todo lo previamente validado
salvo contradicción explícita en esta sección.

## 19. Contexto Inicial: pruebas A/B/C cerradas

Las pruebas A/B/C del piloto Rita Soria quedan CERRADAS y NO deben
repetirse para continuar el desarrollo.

-   PRUEBA A: Plan persistido → consultas deterministas →
    búsqueda/recuperación → persistencia en cadena canónica Fuente →
    ContextoFuente → Ingesta → Contenido. Resultado: 9 Ingestas + 9
    Contenidos del corpus físico de investigación contextual.
    Idempotencia por hash validada.
-   PRUEBA B: corpus persistido → Gemini investigador → hallazgos
    estructurados → validación determinística contra evidencia exacta.
    Cerrada.
-   PRUEBA C: hallazgos validados → FuenteContextoProyecto +
    HallazgoContextoProyecto → revisión humana. Resultado persistido: 6
    fuentes + 7 hallazgos. El Contexto Inicial de Rita continúa
    BORRADOR. No rerun C2.

No se creó tabla nueva para captura: se reutiliza la evidencia canónica
existente. La interpretación permanece separada de la evidencia física.

## 20. UI T0 conectada al Proyecto

Frontend validado en Proyecto Rita Soria:

-   tarjeta superior `Contexto inicial · T0` conectada a backend;
-   sección inferior `Línea base · T0` conectada a backend;
-   estado visible: BORRADOR;
-   fuentes visibles: 6;
-   hallazgos visibles: 7;
-   síntesis aún no persistida;
-   aprobación aún no realizada.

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

El Contexto documental puede construirse antes del Marco. El Marco NO
modifica evidencia, NO elimina antecedentes documentados y NO convierte
hipótesis en hechos. Su función es orientar relevancia, jerarquía,
preguntas, dimensiones y vacíos.

En proyectos electorales el Marco puede declarar explícitamente la
finalidad de construir una base de conocimiento útil para seguimiento de
campaña, manteniendo neutralidad y límites epistemológicos. No debe
inferirse intención de voto, apoyo, representatividad, popularidad,
aceptación, rechazo ni resultado electoral a partir de exposición,
publicaciones, comentarios o interacciones.

Antecedentes locales aparentemente accesorios pueden conservar
relevancia contextual sin dominar el informe. Ejemplo piloto: la
vinculación documentada de Rita Soria con una fábrica familiar de
alfajores puede aportar a inserción territorial/productiva, pero su
centralidad debe ser proporcional al Marco y a la evidencia.

## 22. Marco electoral vigente del piloto Rita Soria

El Proyecto Rita Soria tiene guardado un Marco orientado a comprender
presencia pública y territorial en contexto electoral y a construir base
de conocimiento para seguimiento de campaña.

El Marco pide observar, cuando la evidencia lo permita:

-   nivel y formas de exposición pública observable;
-   roles, antecedentes y atributos asociados;
-   temas y problemas públicos vinculados;
-   actores, organizaciones, territorios y espacios asociados;
-   discurso y posicionamientos públicos;
-   presentación propia versus presentación por terceros;
-   evolución temporal;
-   indicadores observables diferenciando presencia, alcance,
    interacción, conversación y valoración.

Los antecedentes
personales/profesionales/institucionales/productivos/comerciales/sociales/comunitarios
se conservan cuando aportan a inserción territorial, trayectoria o
presencia pública, pero no deben desplazar dimensiones centrales por
mera abundancia documental.

## 23. D4 --- schema de síntesis evolucionado

`app/schemas/sintesis_contexto_inicial.py` fue reemplazado y quedó
limpio.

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

`dimensiones` dejó de ser `list[str]`. El objetivo es obligar al
sintetizador a mostrar qué sabe, con qué evidencia y hasta dónde puede
afirmarlo.

## 24. D5 --- fuentes enriquecidas y reglas anti-inferencia

`GeneradorSintesisContextoInicialService` ahora envía por cada fuente
asociada al hallazgo:

``` text
id
titulo
url
tipo
publicado_en
consultado_en
metadatos
```

No hubo cambio de DB ni migración. `FuenteContextoProyecto` ya poseía
esos campos y relación N:M con hallazgos.

`GeminiSintetizadorContextoInicial` quedó con 24 reglas ordenadas.
Principios incorporados:

-   no agregar hechos fuera de hallazgos;
-   conservar atribuciones;
-   no convertir terceros en hechos independientes;
-   no inferir causas/intenciones/relaciones no documentadas;
-   Marco orienta pero no modifica evidencia;
-   dimensiones deben surgir de hallazgos en relación con Marco;
-   cada dimensión debe exponer estado, evidencias y límites;
-   tensiones/contradicciones sólo si están documentadas; de lo
    contrario `[]`;
-   vacíos deben responder también al Marco;
-   `tipo` y `metadatos` sólo pueden usarse cuando existen;
-   no inferir naturaleza, oficialidad, autoridad, calidad o
    confiabilidad por dominio/título/URL;
-   advertencias sólo sobre límites observables del corpus;
-   guardrails políticos reforzados;
-   publicaciones/menciones/interacciones no equivalen por sí solas a
    conocimiento público, popularidad, aceptación, rechazo o apoyo.

El `response_schema` de Gemini usa directamente
`SintesisContextoInicialResultado`; no duplicar manualmente el JSON del
schema en el prompt.

## 25. D6 --- resultado de las pruebas de síntesis

Se realizaron ejecuciones de síntesis SIN persistir ni aprobar T0.

Una ejecución inicial posterior a D4/D5 resultó inválida como prueba
porque la sesión REPL de Python conservaba módulos anteriores cargados.
Regla operativa: si se modifican clases/modelos Python utilizados por
una sesión interactiva, reiniciar la sesión antes de validar.

Con sesión nueva se validó el nuevo schema: Gemini devolvió dimensiones
estructuradas, evidencia, límites y `tensiones_contradicciones`.

Luego se guardó el Marco electoral nuevo y se ejecutó nuevamente con el
MISMO corpus, MISMO plan, MISMAS fuentes y MISMO conjunto de hallazgos.
Esta última prueba es válida y mostró:

-   mejora clara de estructura y trazabilidad;
-   atribuciones políticas mantenidas como atribuciones;
-   `tensiones_contradicciones: []` cuando no hay evidencia de
    contradicción;
-   desaparición de la clasificación automática global de todas las
    fuentes como secundarias;
-   antecedente productivo/comercial conservado pero subordinado;
-   aparición de un vacío relevante: el corpus no permite evaluar
    alcance, repercusión o valoración de actividad pública por la
    comunidad.

Sin embargo, NO se persistió la síntesis y NO se aprobó T0.

Motivo: el Marco ya influye, pero todavía no gobierna suficientemente la
selección de dimensiones. La salida continúa privilegiando categorías
descriptivas (actividad institucional/turística; antecedentes
comerciales/productivos; presencia política) y no explicita
suficientemente dimensiones centrales del Marco cuando la evidencia es
escasa.

## 26. Hallazgo de diseño al cierre: estado epistemológico por dimensión

Próximo ajuste propuesto, todavía NO implementado:

Una dimensión relevante para el Marco no debe desaparecer simplemente
porque el corpus tenga poca evidencia. Debe poder existir declarando
explícitamente su estado epistemológico.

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

Esto recupera un requisito ya definido para el T0 manual: el motor debe
declarar qué sabe y qué no sabe respecto de aquello que el Proyecto
quiere comprender.

No implementar a ciegas: al retomar revisar primero si conviene agregar
`estado_epistemologico` a `DimensionContextoInicial` y ajustar
mínimamente el prompt/contrato. Evitar una nueva tabla o migración salvo
necesidad demostrada.

## 27. Evolución cuantitativa T1...Tn --- requisito confirmado

Se confirma un requisito de producto para la futura evolución:

Si DATOS dispone de evidencia cuantitativa persistida (comentarios,
respuestas, reacciones, publicaciones, fechas, cantidades u otras
interacciones), la evolución no debe quedar sólo en narrativa. Debe
poder visualizarse mediante gráficos temporales y métricas
determinísticas.

Separación obligatoria:

``` text
EVIDENCIA OBSERVABLE
→ MÉTRICAS DETERMINÍSTICAS
→ GRÁFICOS / SERIES T1...Tn
→ INTERPRETACIÓN SEGÚN MARCO
```

La IA no debe calcular números que puedan derivarse determinísticamente
de evidencia persistida.

Ejemplo actual conocido del piloto:

``` text
T1 · 17/09/2026 · 326 contenidos
T2 · 23/09/2026 · 349 contenidos
```

Estos valores pueden visualizar cantidad de contenidos capturados, pero
NO deben etiquetarse automáticamente como crecimiento de conversación o
interacción sin verificar qué mide exactamente cada registro y las
condiciones de captura.

Futuras capturas T1/T2/T3...Tn deben preservar las
interacciones/comentarios recuperables para permitir series observables
y comparación temporal real.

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

No crear nuevos Tn por cada ingesta técnica. No reingestar ni rerunear
análisis ya validados sólo para integración.

### Checkpoint operativo de cierre

**Primer paso del próximo hilo:** D7 --- estado epistemológico por
dimensión del T0.

## **Principio a conservar:** la evidencia permanece universal y trazable; el Marco determina qué preguntas son relevantes; el T0 declara qué sabe, qué sabe parcialmente, qué contradicciones existen y qué todavía no puede responder el Proyecto.

# ACTUALIZACIÓN --- CHECKPOINT 9.2 · 07/10/2026

> Esta sección actualiza el estado operativo posterior al checkpoint
> 9.1.\
> Conserva el historial anterior como registro de decisiones y
> reemplaza, para continuidad de trabajo, los apartados de "estado
> exacto" y "próximo punto" anteriores.

## 30. P2 --- Evolución del Proyecto: cierre funcional

Queda cerrado el camino acumulativo de evolución del Proyecto.

### P2.5 --- serie evolutiva acumulativa

La serie evolutiva se calcula de manera determinística a partir de
resultados semánticos ya persistidos.

Reglas cerradas:

-   T0 funciona como línea de base contextual y no recibe un valor
    numérico artificial.
-   T1, T2, T3...Tn utilizan incidencia ponderada acumulativa.
-   `valor_corte` representa la incidencia del corte aislado.
-   `valor` representa la incidencia acumulada hasta ese corte.
-   antes de la primera observación real, el valor público acumulado
    permanece `null`; no se inventa un cero;
-   después de la primera observación, si un corte posterior no contiene
    la dimensión, el numerador acumulado permanece y el denominador
    continúa creciendo;
-   los porcentajes representan incidencia sobre evidencia observada, NO
    intención de voto, popularidad, aceptación ni tendencia poblacional.

Validación conocida de la dimensión "Mencionar nombres de personas":

``` text
T0  → null
T1  → sin observación: null
T2  → 25 / 344 = 7,27 % en el corte
      25 / 669 = 3,74 % acumulado
T3  → 1 / 296 = 0,34 % en el corte
      26 / 965 = 2,69 % acumulado
```

### Regla dura del gráfico

``` text
ABRIR UN GRÁFICO NUNCA DEBE CONSUMIR IA.
```

Para Proyecto → Evolución:

-   no ejecutar Gemini, OpenAI ni otro LLM al abrir, calcular o mostrar
    el gráfico;
-   no utilizar IA como fallback de homologación;
-   no hardcodear alias específicos del caso Rita Soria;
-   homologar únicamente mediante información semántica ya persistida y
    reglas determinísticas seguras;
-   una equivalencia ambigua permanece separada;
-   Recharts se mantiene como capa de visualización;
-   "sin evidencia" no equivale a cero.

La construcción de la serie llama al conocimiento del Proyecto en modo
determinístico (`usar_resolucion_semantica=False`).

El frontend `GraficoEvolucionProyecto.tsx` utiliza `punto.valor`,
presenta el último valor no nulo como "Actual", conserva T0 como
contextual y muestra en tooltip acumulado, incidencia del corte y
evidencia.

No reabrir P2.5 salvo aparición de un defecto nuevo.

## 31. P3 --- Observación / Presencia Digital

Se incorpora como dominio propio relacionado con `Proyecto`, separado
metodológicamente de Escuchas e Investigaciones/Encuestas.

Pregunta de producto:

> ¿Cómo cambia en el tiempo la presencia pública digital de un objeto de
> análisis, qué interacción observable genera y qué expresa esa
> interacción?

P3 distingue tres dimensiones:

1.  **Presencia:** cuánto y dónde aparece el objeto de análisis.
2.  **Interacción observable:** reacciones, comentarios, compartidos,
    vistas y demás métricas disponibles alrededor de esas apariciones.
3.  **Sentimiento / lectura de conversación:** qué expresan los textos
    efectivamente observados.

No convertir likes, comentarios o vistas en apoyo, aprobación, intención
o valoración política. Las métricas entre plataformas tampoco se
consideran directamente equivalentes.

### 31.1 Regla metodológica principal

``` text
EL MARCO MANDA.
```

Estructura conceptual:

``` text
PROYECTO
├── Marco General
├── Escucha → Marco propio
├── Encuesta / Investigación → marco metodológico propio
└── Observación Digital → Marco de Observación propio
```

El Marco General aporta contexto transversal, pero **no reemplaza
silenciosamente** al Marco de Observación.

Toda Observación Digital debe tener `marco_observacion` explícito.

El Marco determina qué preguntas se hacen a la evidencia y qué se busca
observar. No puede modificar, completar ni inventar evidencia.

### 31.2 Invariantes P3

``` text
P3-INV-01
Toda Observación Digital pertenece a un Proyecto y posee Marco de Observación explícito.

P3-INV-02
El Marco determina búsqueda y preguntas de interpretación, pero nunca altera la evidencia observada.

P3-INV-03
No poder observar una fuente significa falta de cobertura, no valor cero ni ausencia de actividad.

P3-INV-04
Toda métrica temporal es un snapshot. Las mediciones anteriores son inmutables.

P3-INV-05
Toda conclusión cuantitativa conserva numerador, denominador, procedencia y cobertura.

P3-INV-06
Visualizar series históricas no ejecuta providers externos ni IA semántica.

P3-INV-07
Adquisición automática y carga manual pueden alimentar el mismo corpus preservando procedencia y deduplicación conservadora.
```

### 31.3 Cobertura de plataformas

DATOS no promete "todas las redes sociales".

Definición comercial/técnica correcta:

> **Fuentes y plataformas públicas observables por DATOS.**

Cada provider declara capacidades, por ejemplo:

``` text
BUSCAR_PUBLICACIONES
OBTENER_METRICAS
OBTENER_COMENTARIOS
OBTENER_VISTAS
BUSCAR_POR_FECHA
```

Los conectores deben ser independientes (`MetaProvider`,
`YouTubeProvider`, etc.) y ajustarse a una interfaz común
`ObservacionDigitalProvider`.

Meta puede permanecer `NO_CONFIGURADO` hasta disponer de
credenciales/API. La falta de API no debe contaminar el dominio con
lógica específica de Facebook/Instagram.

### 31.4 Identidad de búsqueda

Decisión de producto:

``` text
núcleo verificado automático
+
términos relacionados sugeridos por DATOS
+
activación/desactivación humana antes de ejecutar
```

No hardcodear identidades del piloto.

Los identificadores pueden representar nombre, variante, cuenta,
hashtag, cargo, organización, término contextual u otros identificadores
verificables, conservando origen, confianza, verificación y estado
activo.

`activo=true` significa que el identificador puede utilizarse en la
búsqueda. No significa que constituya evidencia verdadera por sí mismo.

### 31.5 Apariciones

Tipos iniciales previstos:

``` text
PUBLICACION_PROPIA
MENCION_TEXTUAL
ETIQUETA
REFERENCIA_CONTEXTUAL_VERIFICADA
OTRA
```

El reconocimiento visual automático de personas reales no forma parte de
P3 v1.

### 31.6 Adquisición automática y manual

P3 admite dos caminos:

``` text
A. AUTOMÁTICA → providers / APIs / fuentes públicas observables
B. MANUAL     → archivos aportados por el usuario
```

Caso obligatorio: si una publicación informa comentarios pero el
provider no permite recuperarlos, la UI debe distinguir:

``` text
comentarios informados
comentarios recuperados
comentarios analizables
```

y ofrecer incorporación manual de comentarios.

Un PDF de comentarios se asocia a una publicación existente, se conserva
como procedencia auditable y sus contenidos se transforman en evidencias
individuales cuando sea posible.

Cobertura:

``` text
cobertura_recuperacion = comentarios_recuperados / comentarios_informados
cobertura_analisis     = comentarios_analizables / comentarios_informados
```

Si el total informado es desconocido, la cobertura es `NO_DETERMINABLE`;
nunca se supone 100 %.

Orígenes previstos:

``` text
API
WEB_PUBLICA
ARCHIVO_USUARIO
```

Si posteriormente una API recupera evidencia ya incorporada manualmente,
reconciliar por ID externo cuando exista y, en su ausencia, utilizar
deduplicación conservadora. Preservar siempre la procedencia original.

### 31.7 Sentimiento

El sentimiento se calcula sobre evidencia textual analizable, no sobre
likes u otras métricas de interacción.

Categorías previstas:

``` text
POSITIVO
NEUTRO
NEGATIVO
INDETERMINADO / NO_CLASIFICABLE
```

No forzar sarcasmo, emoji ambiguo o texto insuficiente dentro de las
tres clases principales.

Separar:

-   tono/sentimiento de la publicación original;
-   sentimiento de la reacción pública observada.

Nombre de producto recomendado:

> **Sentimiento de la conversación pública observada**

El denominador es el corpus textual observable y analizable, no la
población ni el total de seguidores.

Regla de arquitectura:

``` text
IA interpreta o clasifica.
DATOS cuenta.
El gráfico consulta resultados persistidos.
```

Por lo tanto, abrir la curva de sentimiento tampoco dispara IA.

## 32. P3 --- modelo persistente implementado

Arquitectura persistente actual:

``` text
Proyecto
  └─ Observación Digital
       ├─ Marco de Observación
       ├─ Identificadores / términos
       └─ Ejecuciones O1 / O2 / O3...
            ├─ marco_snapshot
            ├─ identidad_snapshot
            ├─ Fuentes / cobertura
            ├─ Publicaciones
            ├─ Métricas históricas
            └─ Evidencias
```

### P3.1 --- Observación Digital --- CERRADO

Modelo:

``` text
ObservacionDigitalProyecto
```

Tabla:

``` text
observaciones_digitales_proyecto
```

Campos centrales:

``` text
proyecto_id
nombre
descripcion
marco_observacion   NOT NULL
estado              default BORRADOR
creado_en
actualizado_en
```

Relación agregada en `Proyecto`:

``` text
Proyecto.observaciones_digitales
```

Migración aplicada:

``` text
41749c412d91
```

### P3.2 --- Identificadores --- CERRADO

Modelo:

``` text
IdentificadorObservacionDigital
```

Tabla:

``` text
identificadores_observacion_digital
```

Campos centrales:

``` text
observacion_digital_id
tipo
valor
plataforma
origen
confianza
verificado
activo
creado_en
```

Migración aplicada:

``` text
dd008c87c537
```

### P3.3 --- Ejecuciones / cortes O1...On --- CERRADO

Modelo:

``` text
EjecucionObservacionDigital
```

Tabla:

``` text
ejecuciones_observacion_digital
```

Campos centrales:

``` text
observacion_digital_id
numero_corte
fecha_desde
fecha_hasta
estado
marco_snapshot
identidad_snapshot
iniciada_en
finalizada_en
creado_en
```

`numero_corte` persiste 1, 2, 3...; la etiqueta O1/O2/O3 pertenece a
presentación.

Los snapshots son obligatorios para preservar exactamente la
configuración histórica de cada ejecución.

Migración aplicada:

``` text
f2510bc14ad5
```

### P3.4 --- Fuentes y cobertura --- CERRADO

Modelo:

``` text
FuenteObservacionDigital
```

Tabla:

``` text
fuentes_observacion_digital
```

Estados previstos:

``` text
OBSERVADA
PARCIAL
NO_CONFIGURADA
NO_DISPONIBLE
ERROR
```

Campos como `capacidades`, `detalle_cobertura` y `mensaje_estado`
permiten representar disponibilidad sin confundir falta de acceso con
cero.

Migración aplicada:

``` text
7010e5e598e8
```

### P3.5 --- Publicaciones y snapshots de métricas --- CERRADO

Modelos:

``` text
PublicacionDigitalObservada
MetricaPublicacionDigital
```

Tablas:

``` text
publicaciones_digitales_observadas
metricas_publicacion_digital
```

La publicación es persistente. Las métricas pertenecen a una ejecución
concreta y son snapshots históricos.

Regla de nulabilidad:

``` text
NULL = no observable / no disponible / desconocido
0    = cero efectivamente observado
```

Restricciones actuales:

``` text
UNIQUE(plataforma, external_id)
UNIQUE(publicacion_id, ejecucion_id)
```

Migración aplicada:

``` text
00a0be099ac7
```

Deuda consciente: si en el futuro una misma publicación debe pertenecer
a dos Observaciones Digitales diferentes, revisar el alcance de
`UNIQUE(plataforma, external_id)` antes de implementar esa ingestión.

### P3.6 --- Evidencias Digitales --- CERRADO

Modelo:

``` text
EvidenciaDigital
```

Tabla:

``` text
evidencias_digitales
```

Campos centrales:

``` text
publicacion_id
ejecucion_id
tipo
contenido
autor_publico
external_id
origen_adquisicion
archivo_origen
contenido_en
incorporado_en
```

Tipos previstos:

``` text
PUBLICACION
COMENTARIO
RESPUESTA
MENCION
```

La evidencia original permanece separada de su interpretación semántica.

No se agregó restricción única prematura porque los archivos manuales
pueden no contener IDs externos y la reconciliación futura debe ser
conservadora.

Migración aplicada:

``` text
2c165778edf1
```

Alembic head validado al cierre de P3.6:

``` text
2c165778edf1
```

## 33. P3.7 / P3.8 --- camino vertical

Después de cerrar el esqueleto persistente se decidió **no agregar más
tablas por anticipación**.

El objetivo del camino vertical es probar primero la arquitectura de
dominio:

``` text
POST Observación Digital
        ↓
Proyecto existente
        ↓
Marco de Observación obligatorio
        ↓
Observación BORRADOR persistida
        ↓
GET Observación / Proyecto
```

y luego:

``` text
Identificadores activos
        ↓
Crear O1
        ↓
Service congela marco_snapshot
        ↓
Service congela identidad_snapshot
```

Regla de arquitectura cerrada:

> **El router no construye snapshots.**

La construcción de `marco_snapshot` e `identidad_snapshot` pertenece al
Service de dominio. Así, frontend, scheduler u otro proceso futuro
quedan sometidos a la misma regla.

La implementación debe seguir el patrón real ya existente de Contexto
Inicial:

``` text
Schema
→ Repository
→ Service
→ app/api/routes
→ registro explícito de router en la aplicación
```

No existe `app/routers`; las rutas reales viven en:

``` text
app/api/routes/
```

### Estado al checkpoint

P3.1 a P3.6 están cerrados y migrados.

P3.7/P3.8 constituyen el camino vertical en curso/cierre de integración.
Antes de continuar con providers, adquisición externa o sentimiento,
verificar el flujo persistente completo de Observación → Identificadores
→ O1 y sus snapshots.

No ejecutar búsquedas externas ni IA para esta validación.

## 34. Deudas conscientes P3 --- no resolver prematuramente

-   Los modelos P3 nuevos utilizan `JSON` en algunos
    snapshots/metadatos, mientras partes del contexto usan `JSONB`. No
    modificar sin necesidad concreta.
-   `ObservacionDigitalProyecto.creado_en` utiliza actualmente
    `datetime.now`; no abrir migración sólo por uniformidad.
-   Revisar la unicidad global `(plataforma, external_id)` únicamente
    cuando aparezca el caso real de una misma publicación asociada a
    observaciones diferentes.
-   `comentarios_recuperados` y `comentarios_analizables` todavía no
    requieren columnas propias; pueden derivarse/persistirse en la capa
    que corresponda cuando se implemente cobertura real.
-   Sentimiento y demás resultados analíticos todavía no necesitan
    nuevas tablas hasta validar el camino vertical y definir
    reutilización del motor semántico.
-   Providers externos todavía no se implementan. No conectar
    Meta/YouTube ni otra API antes de cerrar el contrato vertical.
-   El PDF manual requiere una publicación existente a la cual asociar
    sus evidencias; esto coincide con el contrato acordado.

## 35. Estado operativo actualizado · 07/10/2026

``` text
Backend v1 base                                         CERRADO / CONGELADO salvo bugs
T0 / Contexto Inicial                                   IMPLEMENTADO
Cronología Proyecto                                     CERRADA
P2 lectura/evolución                                    CERRADA
P2.5 acumulación determinística                         CERRADA / VALIDADA
Gráfico Proyecto → Evolución                            IMPLEMENTADO
IA al abrir/calcular gráfico                            PROHIBIDA
P3 dominio Observación Digital                          DEFINIDO
P3.1 Observación Digital                                CERRADO
P3.2 Identificadores                                    CERRADO
P3.3 Ejecuciones O1...On                                CERRADO
P3.4 Fuentes/cobertura                                  CERRADO
P3.5 Publicaciones/métricas                             CERRADO
P3.6 Evidencias                                         CERRADO
Alembic head P3 persistente                             2c165778edf1
P3 camino vertical API/Service                          EN INTEGRACIÓN
Providers externos                                      PENDIENTE
Carga manual PDF/comentarios                            PENDIENTE
Resultados de sentimiento                              PENDIENTE
Curvas de presencia/interacción/sentimiento             PENDIENTE
```

## 36. Próximo punto exacto para retomar

No volver a P2.5 ni repetir pruebas ya superadas.

Retomar exclusivamente desde el camino vertical de P3:

``` text
P3.7 / P3.8
→ verificar Observación Digital persistida por API
→ verificar listado/GET por Proyecto
→ verificar identificadores activos
→ crear O1 desde Service
→ comprobar marco_snapshot
→ comprobar identidad_snapshot
→ confirmar que el router NO construye snapshots
```

Una vez cerrado ese circuito:

``` text
P3.9
→ contrato ObservacionDigitalProvider
→ capabilities por provider
→ primer provider controlado / estado NO_CONFIGURADO cuando corresponda
→ sin acoplar dominio a Meta
→ sin ejecutar IA para visualización
```

Después:

``` text
adquisición automática/manual
→ publicaciones
→ métricas snapshot
→ comentarios/evidencias
→ cobertura
→ análisis semántico persistido
→ sentimiento
→ curvas determinísticas desde resultados persistidos
```

### Checkpoint operativo

**Primer paso del próximo hilo:** cerrar/verificar P3.7--P3.8 vertical
antes de implementar providers.

**Principios que no deben perderse:**

``` text
EL MARCO MANDA.

NO OBSERVADO ≠ CERO.

IA INTERPRETA; DATOS CUENTA.

ABRIR UN GRÁFICO NUNCA DEBE CONSUMIR IA.

O1/O2/O3 SON CORTES DE OBSERVACIÓN DIGITAL;
T1/T2/T3 SON CORTES DE EVIDENCIA/ESCUCHA.
NO MEZCLARLOS MATEMÁTICAMENTE.
```

---

# CHECKPOINT 9.3 — 2026-10-07 — P4.8, adquisición digital real (ACTUALIZACIÓN VIGENTE)

> Esta sección prevalece sobre cualquier indicación de «próximo paso» anterior del MASTER. Se conserva íntegro el histórico de 9.2, sin reabrir etapas cerradas.

## Estado consolidado

- P2.5, gráfico evolutivo T0/T1/T2/T3: cerrado y validado. Curvas determinísticas desde resultados semánticos persistidos, sin IA para abrir o calcular gráficos.
- P3.7/P3.8/P3.9: cerrados funcionalmente. Persistencia base de Observación Digital existente; Alembic head `2c165778edf1`.
- P4.1–P4.6: cerrados funcionalmente (observación, Marco, identificadores, cortes y UI).
- P4.7: infraestructura de inicio/reversión y botón «Ejecutar observación» disponible, pero **no equivale a adquisición real**. O1, O2 y O3 deben permanecer PENDIENTE hasta conectar circuito real.
- P4.8: **EN CURSO**. Descubrimiento, recuperación, extracción de fecha, pertinencia y evaluación temporal probados por separado. **Persistencia transaccional y orquestación todavía pendientes.**

## Invariantes

**EL MARCO MANDA.** `identidad_snapshot` define quién; `marco_snapshot` define contexto, ámbito, temas y límites; `fecha_desde`/`fecha_hasta` definen cuándo. No incorporar términos arbitrarios desde T0, conocimiento externo o supuestos. El Marco general del proyecto no se modifica para cubrir Observación Digital.

**NO OBSERVADO ≠ CERO.** Un resultado de búsqueda vacío/transitorio no significa ausencia de presencia. Hallar una URL de red social no implica acceso a comentarios, métricas, API ni cobertura completa. `publicado_en=None` significa fecha no determinable, no dentro ni fuera.

**IA INTERPRETA; DATOS CUENTA.** Gemini estructura el Marco y evalúa pertinencia documental; no inventa identidades ni evidencia. Fechas y control temporal se procesan determinísticamente. Gráficos históricos no invocan IA.

**No adivinar código local.** Verificar archivo, firmas, rutas, campos e imports antes de parches. Dar modificaciones mínimas y prueba mínima; no repetir validaciones superadas. Sin Docker ni builds innecesarios.

**Reutilización responsable.** Antes de poner una función en un servicio concreto, evaluar si su responsabilidad es transversal. Centralizar extractores/utilidades realmente reutilizables en módulos específicos; no duplicar ni crear carpetas-cajón.

## Archivos y avances de P4.8

- `app/services/buscador_contexto_web.py`: buscador DuckDuckGo HTML y recuperación pública; proveedor existente reutilizado sin cambiar comportamiento por ceros transitorios.
- `app/services/buscador_contexto_provider.py`: contratos `ResultadoBusquedaContexto` y `DocumentoRecuperadoContexto`.
- `app/services/adquisicion_web_publica_service.py`: `AdquisicionWebPublicaService.descubrir(plan)`, consultas y deduplicación por URL; sin persistencia ni interpretación. Constructor de consultas desde plan: identidad entre comillas, contexto/dimensión sin comillas; no usar constructor antiguo desde ejecución.
- `app/services/plan_adquisicion_observacion_digital.py`: dataclass inmutable `PlanAdquisicionObservacionDigital(identidades, contextos, dimensiones)`.
- `app/schemas/planificador_adquisicion_observacion_digital.py`: entrada Marco + identidades congeladas, propuesta de contextos/dimensiones.
- `app/services/plan_adquisicion_obs_digital_service.py`: `PlanificadorAdquisicionObservacionDigitalService`, Gemini con salida estructurada, sin enriquecer Marco ni identidades.
- `app/schemas/pertinencia_obs_digital.py`: `PertinenciaObsDigitalInput`, `ResultadoPertinenciaObsDigital`; apariciones `PUBLICACION_PROPIA`, `MENCION_TEXTUAL`, `ETIQUETA`, `REFERENCIA_CONTEXTUAL_VERIFICADA`, `OTRA`.
- `app/services/pertinencia_obs_digital_service.py`: Gemini para pertinencia conservadora del documento recuperado contra Marco e identidades congeladas. No persiste.
- `app/services/web/__init__.py` y `app/services/web/extractor_metadatos.py`: componente transversal `ExtractorMetadatosWeb`, extracción determinística de fechas HTML (metadatos estructurados y fechas visibles delimitadas). `BuscadorContextoWeb.recuperar()` lo invoca y rellena `publicado_en`; se eliminó llamada antigua `self._extraer_fecha_publicacion(...)` que provocaba `AttributeError`.
- `app/services/ejecucion_observacion_digital_service.py`: método estático `evaluar_cobertura_temporal(ejecucion, publicado_en)` incorporado antes de `iniciar()`. Retornos: `DENTRO_PERIODO`, `FUERA_PERIODO`, `NO_DETERMINABLE`. No consulta ni modifica BD.
- `app/repositories/publicacion_digital_repository.py`: búsqueda por URL canónica dentro de observación y creación con `flush`, sin commit.
- `app/repositories/evidencia_digital_repository.py`: creación con `flush`, sin commit.
- `app/repositories/fuente_observacion_digital_repository.py`: `listar_por_ejecucion` y `crear`. **ATENCIÓN**: archivo verificado inicialmente tenía `db.commit()` en `crear`. Búsqueda de consumidores (`Get-ChildItem app -Recurse -Filter *.py | Select-String "fuente_repository\.crear|FuenteObservacionDigitalRepository"`) devolvió sólo la definición del repository, por lo que no había consumidores detectados. **Última instrucción dada al usuario:** sustituir `db.commit()` por `db.flush()` en `crear`; **el usuario aún no confirmó haber aplicado ese cambio**. Verificarlo antes de avanzar.

## Caso real O3

- Proyecto `f7975528-7872-430e-bbb1-d2fbc589b345`.
- Observación `8fd32b52-d668-48ef-9146-678c382a12aa`.
- Identificador Rita Soria `d4f8d2cf-252a-448d-84ae-2f3cc73fbcfd`.
- O3 ejecución `ea5e1d45-dfce-4ae0-bab2-abbf63d2597b`, corte 3, **PENDIENTE**, fechas `2026-01-01T00:00:00-03:00` a `2026-10-06T00:00:00-03:00`. O1/O2 también PENDIENTE, con Marco anterior.
- Marco O3: presencia pública digital de Rita Soria vinculada a Villa Cura Brochero, San Pedro y Traslasierra (Córdoba); publicaciones propias, menciones, etiquetas y referencias contextuales; actividad pública/institucional/turística/empresarial/política; diferenciar presencia, interacción y conversación, sin inferir apoyo electoral ni representatividad.
- Planificador O3 validado: identidad `Rita Soria`; contextos `Villa Cura Brochero`, `San Pedro`, `Traslasierra`, `Córdoba`; dimensiones `actividad pública`, `institucional`, `turística`, `empresarial`, `política`. Diez consultas integradas.
- Documento recuperado: `https://radioverdadvd.com.ar/articulo/rita-soria-san-pedro-se-viene-posicionando-mucho-y-hablo-del-escenario-politico-de-traslasierra.php`
- Recuperación real: título «Rita Soria: "San Pedro se viene posicionando mucho" y habló del escenario político de Traslasierra - RadioVerdad Villa Dolores», 6286 caracteres.
- Pertinencia real: `pertinente=True`, identidad `Rita Soria`, `tipo_aparicion=MENCION_TEXTUAL`, fundamento ligado a entrevista, turismo de San Pedro y Traslasierra. **No** es publicación propia.
- Extracción de metadatos **validada** tras corregir llamada antigua: `PUBLICADO_EN: 2026-09-30 00:00:00+00:00`, título correcto, 6286 caracteres. La hora 00:00 es una representación de fecha sin hora original verificada; no presentarla como hora real de publicación.
- Control temporal **validado** con O3: `CORTE: 3`, `DESDE: 2026-01-01 00:00:00-03:00`, `HASTA: 2026-10-06 00:00:00-03:00`, `PUBLICADO: 2026-09-30 00:00:00+00:00`, `COBERTURA: DENTRO_PERIODO`, `SIN_FECHA: NO_DETERMINABLE`, `ESTADO: PENDIENTE`.
- No se ha persistido este artículo como publicación/evidencia ni ejecutado O3. No repetir Gemini, recuperación ni prueba temporal salvo cambio relevante.

## Último archivo inspeccionado

`app/repositories/fuente_observacion_digital_repository.py`:
- `listar_por_ejecucion(db, ejecucion_id)` devuelve fuentes ordenadas por `creado_en`.
- `crear(db, fuente)` inicialmente hacía `db.add(fuente); db.commit(); db.refresh(fuente); return fuente`.
- Se comprobó que no tenía consumidores en `app` con la búsqueda anterior.
- Cambio propuesto: `db.commit()` → `db.flush()`; confirmación de aplicación pendiente.

`app/services/ejecucion_observacion_digital_service.py`:
- `crear()` congela Marco, identidades y período; estado inicial PENDIENTE.
- `iniciar()` pasa a EN_PROCESO y **hace commit**; `cancelar_inicio()` revierte y **hace commit**. Para adquisición atómica, no llamar ciegamente a `iniciar()` dentro de una transacción que pretende ser única: revisar diseño de transición y commit antes de coordinar.

## PRIMER PASO DEL PRÓXIMO HILO — EXACTO

1. Confirmar si el usuario aplicó `db.commit()` → `db.flush()` en `FuenteObservacionDigitalRepository.crear`; si no, hacerlo. No repetir búsqueda de consumidores.
2. Inspeccionar **`app/models/fuente_observacion_digital.py`**, como quedó solicitado en el último intercambio, para verificar campos reales, valores y cobertura. Si hacen falta firmas adicionales para el coordinador, pedir sólo los archivos imprescindibles.
3. Diseñar/implementar coordinador de adquisición de O3, conservando una sola frontera transaccional para fuente, publicación y evidencia, y tratando explícitamente el `commit()` actual de `EjecucionObservacionDigitalService.iniciar()`.
4. Circuito objetivo: ejecución PENDIENTE → comienzo real de adquisición → fuente WEB_PUBLICA → descubrimiento/recuperación → extracción documental → control temporal → pertinencia → deduplicación publicación por observación+URL → evidencia ligada al corte → commit/rollback controlado. Manejar errores y cobertura parcial de modo veraz; no asumir que toda URL descubierta es evidencia.
5. No insertar artículo manualmente por script, no activar botón antes de que el circuito esté conectado. Mantener O3 PENDIENTE hasta ejecución real.
6. Antes de declarar «terminada» la adquisición, validar el circuito completo con una prueba mínima; distinguir fuente/autor/editor del medio de la plataforma de adquisición y evitar métricas inventadas.

## Próximo hito

**P4.8: primera persistencia real, trazable y transaccional de publicación + evidencia desde una ejecución de Observación Digital.** Después: cobertura, errores parciales, cierre de ejecución, integración API/UI, y sólo luego ampliar fuentes y análisis. No modificar T0/T1/T2/T3 ni gráfico ya cerrado.


---

# CHECKPOINT 9.4 — 08/10/2026 — P4.8 ADQUISICIÓN REAL, FECHAS HTML Y REORIENTACIÓN ANALÍTICA DEL OBSERVATORIO DIGITAL

> **SECCIÓN VIGENTE Y PRIORITARIA.** Este checkpoint actualiza el estado operativo posterior al 9.3. Todo el texto previo se conserva íntegro por trazabilidad histórica; las instrucciones anteriores sobre «próximo paso», «O3 pendiente» o «persistencia/orquestación por implementar» reflejan el estado *anterior* y **NO deben ejecutarse como tareas actuales**. Continuar desde aquí. Fecha del checkpoint: 08/10/2026.

## A. Propósito del producto — PRIORIDAD ABSOLUTA

**El Observatorio Digital NO es un buscador de menciones, ni una colección de enlaces, ni un tablero de cantidad de URLs.** Su objetivo principal es **evaluar el posicionamiento público digital de una identidad definida por el Marco**, con análisis de presencia, sentimiento y grado/distribución de expresiones positivas, negativas, neutras y, cuando sea justificable, mixtas; analizar temas, atributos, argumentos, conversación y evolución entre observaciones.

Preguntas de producto:
1. **Presencia:** ¿dónde y en qué contextos aparece la identidad, con qué frecuencia *observable* y con qué cobertura?
2. **Sentimiento:** ¿qué proporción de las **unidades efectivamente clasificadas** expresa valoración positiva, negativa, neutra o mixta?
3. **Posicionamiento:** ¿con qué temas, atributos y valoraciones se vincula a la identidad, según el Marco?
4. **Conversación:** ¿qué dicen los actores, qué argumentos, tensiones y contrapuntos se documentan?
5. **Evolución:** ¿qué aparece, persiste, cambia o desaparece entre O1/O2/O3/O4/O... y con qué comparabilidad real?

**Diferencias epistemológicas obligatorias:**
- Presencia ≠ interacción ≠ conversación ≠ sentimiento ≠ apoyo ≠ preferencia electoral ≠ representatividad poblacional.
- Mención periodística ≠ opinión pública expresada.
- Tono favorable de una noticia ≠ valoración favorable de lectores o comentarios.
- Interacción observable (reacciones, compartidos, vistas) ≠ aprobación.
- URL de red social encontrada ≠ comentarios recuperados ni métricas accesibles.
- Documento pertinente al Marco ≠ necesariamente dentro del período.
- `NO_OBSERVADO`/sin acceso ≠ cero; `publicado_en=None` ≠ dentro de período.
- No inferir sentimiento de una publicación cuando no existe evidencia textual evaluable; mostrar **NO_EVALUABLE**, sin inventar porcentajes.
- Si se muestran porcentajes, definir **unidad de análisis, universo elegible, denominador, exclusiones, cobertura, origen y fecha**. DATOS cuenta, valida y calcula; la IA interpreta/clasifica contra el Marco, con evidencias trazables.
- La distribución de sentimiento del corpus accesible **no representa automáticamente** a la población, electorado ni totalidad de Internet.
- No promediar indiscriminadamente publicaciones, comentarios, notas y declaraciones: sus unidades y significados son diferentes.
- El Marco congelado gobierna identidad, ámbito, dimensiones y límites; no añadir temas externos arbitrarios.
- La visualización de resultados persistidos no debe invocar IA.
- Observaciones digitales **O1/O2/O3/O4** son cortes de observación; **T0/T1/T2/T3** corresponden a conocimiento/escuchas. No confundir ni mezclar sus series matemáticamente.

**Decisión del usuario del 08/10:** La primera UI de sólo conteos (19 URLs, 11 recuperadas, 6 evidencias) **NO satisface el producto**. Esos indicadores pertenecen a una sección de cobertura/auditoría, secundaria. Prioridad siguiente: conectar las evidencias de Observación Digital con el análisis semántico y de sentimiento existente, y mostrar un **panel de posicionamiento** sustentado en resultados analíticos persistidos. No inventar valores ni reutilizar resultados de Escucha sin revisar su contrato y aplicabilidad.

## B. Estado real de P4.8 posterior a checkpoint 9.3

P4.8 progresó desde los prototipos aislados del 9.3 hasta una **adquisición real integrada** con coordinador, persistencia, API y pruebas sobre la observación O4. No repetir tareas del 9.3 sobre conexión transaccional sin inspeccionar el código actual.

Etapas funcionales realizadas en sesiones recientes:
- P4.8.5.9: manejo de errores de planificación Gemini 429/503 con fallback controlado de identidad; **no** aplicar fallback indiscriminado ante 404.
- P4.8.5.10: estadísticas diagnósticas de adquisición.
- P4.8.5.11: modelo Gemini configurable mediante `GEMINI_MODEL`.
- P4.8.5.12: respuesta JSON de Gemini validada localmente por Pydantic, sin imponer `response_schema` remoto.
- P4.8.5.13: estados de evaluación de pertinencia explícitos.
- P4.8.5.14: evitar falsa finalización exitosa cuando todas las evaluaciones de pertinencia fallan.
- P4.8.6.2: extractor HTML de fechas de publicación mejorado; **5 pruebas sintéticas validadas**.
- P4.8.6.3: prueba de extracción con **3 URLs reales**, fechas recuperadas correctamente; **VALIDADO**.
- P4.8.6.4: propuesta de revalidación temporal auditable de evidencias históricas **POSTERGADA EXPRESAMENTE POR EL USUARIO**, por baja prioridad. **No implementarla, no pedir archivos para ella ni reabrirla sin necesidad.**

**No se ha implementado ni validado aún** un pipeline nuevo de análisis semántico/sentimiento de Observación Digital. Tampoco existe una medición defendible de sentimiento de O4 en la información confirmada hasta este checkpoint.

## C. Observación O4 — identidad, corte y Marco congelado

- Proyecto piloto: `Rita Soria`.
- Observación: `Presencia digital de Rita Soria`.
- Observación ID: `8fd32b52-d668-48ef-9146-678c382a12aa`.
- Ejecución O4 ID: `bd07b74c-1c4a-4d74-b116-0f4bb4293f10`.
- Identidad congelada: `Rita Soria`, verificada activa.
- `fecha_desde`: `2026-01-01T00:00:00-03:00`.
- `fecha_hasta`: `2026-10-07T00:00:00-03:00`.
- Estado final observado: **PARCIAL**.
- **1 fuente** WEB_PUBLICA, **6 evidencias persistidas**.
- No modificar retrospectivamente O4 ni reejecutarla como prueba de los cambios en el extractor.

**Marco congelado literal:**

> Observar la presencia pública digital de Rita Soria vinculada con Villa Cura Brochero, San Pedro y Traslasierra, Córdoba, en las fuentes y plataformas públicas accesibles para DATOS, identificando publicaciones propias, menciones, etiquetas y referencias contextuales verificables. Considerar su actividad pública, institucional, turística, empresarial y política cuando resulte pertinente al objeto observado. Registrar la interacción observable asociada a cada aparición y, cuando exista evidencia textual recuperable, analizar qué expresa la conversación pública observada. Diferenciar presencia, interacción y contenido de la conversación. No interpretar reacciones, comentarios, compartidos o visualizaciones como apoyo, aprobación, preferencia electoral ni representatividad poblacional. Toda ausencia de datos deberá distinguir entre ausencia observada y falta de cobertura o acceso a la fuente.

## D. Historia de ejecuciones O4 — no confundir intentos

- Intento inicial: `EN_PROCESO` → `FALLIDA`, error Gemini 503 en planificación, sin fuentes/evidencias.
- Primer reintento real (08/10/2026 15:42:26 -03:00): nuevamente `FALLIDA` por Gemini 503.
- Segundo reintento real autenticado por Swagger: `POST /ejecuciones-observacion-digital/{ejecucion_id}/reintentar`, HTTP 200 `EN_PROCESO`; culminó en `PARCIAL`, con fuente y seis evidencias.
- **No volver a reintentar O4**: ya hay resultados persistidos; no duplicar ni alterar histórico por pruebas.
- GET autenticado de ejecución y evidencias disponible vía Swagger. En PowerShell sin autenticación, GET devolvió 401. `GET /fuentes/cliente/{ejecucion_id}` devolvió 403 porque un ID de ejecución no es un ID de cliente.
- Estado `PARCIAL` significa cobertura parcial, **no fracaso total ni ausencia de presencia**.

Diagnóstico exacto de la fuente O4:

```json
{
  "modo_planificacion": "GEMINI",
  "contextos_planificados": 4,
  "dimensiones_planificadas": 5,
  "consultas_ejecutadas": 10,
  "urls_candidatas": 19,
  "documentos_procesados": 19,
  "documentos_recuperados": 11,
  "documentos_no_recuperables": 8,
  "fuera_periodo": 2,
  "fecha_no_determinable": 8,
  "sin_fecha_pertinentes": 5,
  "sin_fecha_no_pertinentes": 3,
  "no_pertinentes": 3,
  "errores_pertinencia": 0,
  "evaluaciones_realizadas": 9,
  "pertinentes_admitidos": 6,
  "evidencias_incorporadas": 6,
  "candidatos_no_procesados": 0,
  "alcance": "WEB_PUBLICA",
  "cobertura_parcial": true,
  "pertinencia_no_evaluable": false,
  "estado_evaluacion_pertinencia": "EVALUADA"
}
```

Estos conteos son **del diagnóstico original persistido**, no una nueva medición tras corregir extractor. No presentarlos como sentimiento ni como cantidad representativa de opinión.

## E. Seis evidencias admitidas originalmente en O4

Clasificación temporal original de O4 (con extractor anterior):

1. Facebook Canal4EnLaNoticia: `https://www.facebook.com/Canal4EnLaNoticia/videos/rita-soria-dir-promoci%C3%B3n-tur%C3%ADstica-vcb/481053147512645/` → `NO_DETERMINABLE`.
2. Radio Verdad Villa Dolores: `https://radioverdadvd.com.ar/articulo/rita-soria-san-pedro-se-viene-posicionando-mucho-y-hablo-del-escenario-politico-de-traslasierra.php` → `DENTRO_PERIODO`.
3. Cadena 3, ocupación valles: `https://www.cadena3.com/noticia/tiempo-compartido/la-ocupacion-en-los-valles-de-cordoba-promedio-el-80_288067` → `NO_DETERMINABLE`.
4. Facebook Traslasierra Noticias, FIT 2026: `https://www.facebook.com/traslasierranoticias/videos/san-pedro-fit-2026-desde-la-rural-de-palermo-rita-soria-secretaria-de-turismo-no/1797433567961994/` → `NO_DETERMINABLE`.
5. Facebook SilvinaCabezasIntendente, FIT 2026: `https://www.facebook.com/SilvinaCabezasIntendente/videos/-as%C3%AD-es-nuestra-participaci%C3%B3n-en-la-fit-2026la-secretaria-de-turismo-rita-soria-/1067758712924993/` → `NO_DETERMINABLE`.
6. Cadena 3, festival de cultivos aromáticos: `https://www.cadena3.com/noticia/edicion-2024/san-pedro-se-prepara-para-el-festival-de-los-cultivos-aromaticos_379749` → `NO_DETERMINABLE`.

**Hallazgo nuevo, sin modificar el histórico:** con el extractor corregido, en recuperación aislada y sin DB ni Gemini, se obtuvo:

| Documento | `publicado_en` extraído | Resultado respecto al período O4 |
|---|---|---|
| Cadena 3, festival cultivos aromáticos | `2024-01-31 14:25:00+00:00` | `FUERA_PERIODO` |
| Cadena 3, ocupación en los valles | `2021-04-04 12:30:00+00:00` | `FUERA_PERIODO` |
| Radio Verdad, entrevista Rita Soria | `2026-09-30 00:00:00+00:00` | `DENTRO_PERIODO` |

Las dos noticias Cadena 3 son pertinentes potencialmente al objeto, pero **anteriores al período congelado**. O4 quedó históricamente `PARCIAL` con seis evidencias, sin rectificación automática. La propuesta de revalidación retroactiva se pospuso por decisión del usuario.

**Precaución para análisis próximo:** No utilizar automáticamente los seis registros de O4 como denominador de sentimiento o posicionamiento *del período* sin evaluar su elegibilidad temporal, calidad textual, duplicados y tipo de unidad. Esto **no obliga a modificar la persistencia histórica**: puede manejarse como criterio de elegibilidad del nuevo análisis, siempre sujeto a revisión del contrato existente.

## F. Extractor de fechas — código validado y responsabilidades

Archivo modificado en entorno local del usuario:
`app/services/web/extractor_metadatos.py`.

Clase `ExtractorMetadatosWeb`, dataclass `MetadatosWeb(publicado_en)`. Nuevo parser `_parsear_fecha`, `_fecha_json_ld`, `_extraer_fecha_publicacion`, `SELECTORES_FECHA`.

Capacidades verificadas:
- metadatos `article:published_time`, `datePublished`, `pubdate`, `dc.date.issued`, etc.;
- JSON-LD tipado Article/NewsArticle/BlogPosting/etc.;
- `<span class="post-date">5 de octubre de 2026</span>`;
- formatos ISO 8601, fechas numéricas DD/MM/AAAA y texto castellano con/sin «de»;
- `<time datetime>` contextual; evitar atribuir indiscriminadamente fechas de comentarios;
- preservar `None` si no hay fecha acreditada.

Pruebas sintéticas: casos 1–5 OK; caso 2 inicialmente falló por archivo local no actualizado, corregido al guardar, y después dio `2026-10-05 00:00:00+00:00`; casos 3/4/5 OK. Diagnóstico de ruta cargada:
`C:\Users\Jose\Downloads\Datos_Intelligence_v2\app\services\web\extractor_metadatos.py`.

Prueba real P4.8.6.3 con `BuscadorContextoWeb().recuperar(url)` en tres URLs: fechas anteriores confirmadas, sin persistencia, sin Gemini y sin nueva adquisición. **No repetir estas pruebas salvo regresión concreta.**

Limitaciones potenciales aún no tratadas: selectores amplios `.date`/`.published` pueden capturar fechas no correspondientes al artículo; algunos `<time>` anidados pueden ser de comentarios; fecha sin zona explícita se interpreta UTC; no hay campo persistido de procedencia/precisión de la fecha. **No ampliar por iniciativa propia sin caso real que lo justifique.**

## G. Archivos y arquitectura existentes — no adivinar implementaciones

Backend conocido:
- `app/services/plan_adquisicion_obs_digital_service.py`: planificación desde snapshots, Gemini + validación JSON local.
- `app/services/adquisicion_obs_digital_service.py`: coordinador real de adquisición. Usa `self.web.buscador.recuperar(url)` y `_evaluar_periodo(ejecucion, documento.publicado_en)` con `DENTRO_PERIODO`, `FUERA_PERIODO`, `NO_DETERMINABLE`; integra pertinencia y persistencia.
- `app/services/adquisicion_web_publica_service.py`: construye consultas y descubre/deduplica URLs, sin persistencia.
- `app/services/buscador_contexto_web.py`: HTTP `httpx`, `BeautifulSoup`, recuperación de documentos, invoca `self.extractor_metadatos.extraer(soup)` **antes** de retirar scripts, y devuelve `DocumentoRecuperadoContexto(..., publicado_en=...)`.
- `app/services/web/extractor_metadatos.py`: extractor actualizado P4.8.6.2.
- `app/services/pertinencia_obs_digital_service.py`: pertinencia documental contra Marco, no responsable de fechas.
- `app/services/persistencia_adquisicion_obs_digital_service.py`: persistencia (nombre real; NO confundir con nombre supuesto `persistencia_evidencia_digital_service.py`).
- `app/services/buscador_contexto_provider.py`: contratos de resultado/documento.
- Frontend: existen archivos históricos `ObservacionDigitalDetallePage.tsx` y `observacionesDigitales.ts` en el proyecto, pero **no se confirmó todavía cuál es la versión local vigente ni la conexión de API a análisis**. Inspeccionar rutas y componentes actuales antes de parches.

No se dispone todavía, en el contexto confirmado, de un contrato revisado para convertir evidencia documental de Observación Digital en unidades semánticas clasificables. **No suponer** que el motor de Escucha se puede invocar sin adaptador o que sus categorías/denominadores aplican sin cambios.

## H. Diseño de UI: visión objetivo, no implementación existente

Pantalla principal propuesta:
- encabezado de Observación, identidad y Marco congelados, período, estado de cobertura;
- **síntesis de posicionamiento** fundamentada, con incertidumbres y fuentes;
- **sentimiento** positivo/negativo/neutro/mixto, sólo si hay unidades elegibles y análisis persistido, con denominador explícito;
- **dimensiones temáticas** derivadas del Marco (para O4: actividad institucional, turística, empresarial, política), sin asignar valores no medidos;
- **conversación**: argumentos, tensiones, actores/temas, evidencias textuales, diferenciando voz periodística de opinión pública;
- **evolución** entre observaciones O... cuando exista comparabilidad y resultados persistidos;
- sección secundaria de **cobertura, evidencias y auditoría** (fuentes, URLs, recuperadas, no recuperadas, temporalidad, limitaciones);
- estados honestos: `PENDIENTE_ANALISIS`, `NO_EVALUABLE`, `COBERTURA_PARCIAL` cuando corresponda; nombres definitivos a confirmar con contratos actuales.

**No hay porcentajes reales de sentimiento de O4 todavía.** Cualquier esquema de UI mostrado en conversación fue conceptual, no captura de la aplicación ni salida del motor.

## I. Próximo paso exacto — P4.8.7 (ENFOQUE ACTUAL)

**Meta:** avanzar hacia un Observatorio Digital que muestre posicionamiento, sentimiento y conversación, no únicamente resultados de adquisición.

Orden de trabajo recomendado:
1. **Inspeccionar capacidades ya implementadas de análisis semántico/sentimiento de Escuchas**: archivos concretos, entradas/salidas, unidades, criterios, persistencia, control de clasificación, tipos de evidencia y condiciones de reutilización.
2. **Inspeccionar modelos y esquemas de Evidencia/Publicación/Observación Digital**, y API de lectura, para saber qué texto real, procedencia y granularidad hay disponible.
3. Definir **contrato/adaptador mínimo** entre evidencia digital y análisis, separando publicación, comentario, declaración, noticia y texto de terceros. Priorizar reutilización sin acoplar indebidamente dominios.
4. Asegurar **elegibilidad** temporal/documental, deduplicación, unidad de análisis, categorías exhaustivas/disjuntas y denominador. Mantener sin fecha/no recuperable/no evaluable diferenciados. IA clasifica e interpreta; Python verifica y cuenta.
5. Persistir resultado analítico para que **abrir dashboard no llame Gemini**; no generar una nueva observación ni repetir O4 para probar UI.
6. Conectar frontend a resultados reales persistidos. Primero pantalla de posicionamiento + sentimiento con estados vacíos veraces y trazabilidad; después evolución y visualizaciones según datos.
7. Prueba mínima focalizada por cambio. No ejecutar `npm run build` tras cada parche; usar builds al integrar o cuando sean necesarios. Mantener flujo incremental en VSCode con ruta exacta, bloque exacto a modificar y explicación breve. Sin Docker.

**Primera interacción sugerida al retomar:** pedir únicamente los archivos necesarios para identificar el servicio actual de análisis semántico/sentimiento y su contrato, o comenzar con una búsqueda localizada de nombres de archivos del backend si el usuario no conoce las rutas. No pedir por ahora `persistencia_adquisicion_obs_digital_service.py` para revalidación temporal: esa propuesta fue expresamente postergada.

## J. Decisiones expresas que no deben perderse

- El usuario pidió **«no te olvides que la idea del Observatorio Digital es evaluar el posicionamiento de la identidad que genera el marco, evaluar el sentimiento y el grado de positivos, negativos, neutros, etc.»**. Esta es la **prioridad del producto**.
- El usuario dijo **«necesitamos ver algo en la Observación Digital»**: procurar un resultado visual y funcional tangible, pero sin sacrificar el sentido analítico por un tablero superficial de URLs.
- La revalidación temporal retrospectiva P4.8.6.4 **queda pendiente por ahora; no es relevante como próximo desarrollo**.
- El MASTER se actualiza **antes** de continuar programación, sin perder contenido histórico.
- No dar la razón automáticamente: revisar críticamente contratos, inferencias, denominadores y sesgos; proponer soluciones correctas para el producto.
- No repetir pruebas validadas ni rehacer módulos existentes.
- No usar T0/T1/T2/T3 como si fueran O1/O2/O3/O4.
- No alterar el Marco congelado ni O4 históricamente.
- No invocar IA por mostrar gráficos ni confundir fuente web con cobertura completa de redes sociales.

## K. Estado resumido al cierre del checkpoint 9.4

| Elemento | Estado |
|---|---|
| Checkpoint base 9.3 | Conservado íntegro |
| Coordinación y persistencia real de adquisición P4.8 | Implementadas y probadas en O4 |
| O4 | `PARCIAL`, 1 fuente, 6 evidencias persistidas |
| Extracción de fechas HTML P4.8.6.2 | VALIDADA, 5 casos |
| Extracción de fechas en páginas reales P4.8.6.3 | VALIDADA, 3 documentos |
| Revalidación retroactiva P4.8.6.4 | POSTERGADA POR EL USUARIO |
| Motor de posicionamiento/sentimiento para Observación Digital | NO VALIDADO / PRÓXIMA PRIORIDAD |
| Pantalla analítica real de Observación Digital | PENDIENTE |
| Evolución analítica O1...On | POSTERIOR A RESULTADOS ANALÍTICOS PERSISTIDOS |
| Próximo desarrollo | P4.8.7 — revisar motor semántico existente y conectar análisis con evidencias digitales |

**CHECKPOINT PARA RETOMAR:** P4.8.7 — **ANÁLISIS DE POSICIONAMIENTO Y SENTIMIENTO DE OBSERVACIÓN DIGITAL**. El objetivo no es contar URLs: es explicar qué se dice de la identidad, con qué valoración, sobre qué dimensiones del Marco, con qué evidencia, cobertura y límites.

---

## CHECKPOINT 9.5 — 2026-10-09 — Auditoría de adquisición O4 y persistencia (P4.8)

**Tipo:** auditoría de solo lectura; NO es implementación ni prueba de nueva adquisición. **Base:** checkpoint 9.4 y diagnóstico persistido de ejecución O4, más código aportado por el usuario.

### Hechos verificados
- O4 (corte 4) `PARCIAL`, período congelado 2026-01-01 a 2026-10-07, 1 fuente `WEB_PUBLICA` / `BuscadorContextoWeb`; 10 consultas, 19 URLs candidatas, 11 documentos recuperados, 8 no recuperables, 6 admitidos e incorporados. De las URLs candidatas: Facebook 4 (3 admitidas, 1 no pertinente); Instagram 4 (4 no recuperables); YouTube 2 (2 no recuperables); web convencional 9 (3 admitidas, 2 no recuperables, 2 fuera de período, 2 no pertinentes). No se acreditó cobertura de X. La clasificación de URLs por dominio NO equivale a fuente social especializada.
- `buscador_contexto_web.py`: descubrimiento vía DuckDuckGo HTML, recuperación `httpx` solo de HTML, extracción de texto `BeautifulSoup`, sin ejecución de JavaScript, transcripción audiovisual ni adquisición de comentarios. La causa técnica específica de cada URL no recuperable no quedó persistida en el diagnóstico del coordinador. Riesgo a revisar: validación de destinos y redirecciones HTTP antes de ampliar recuperación.
- `plan_adquisicion_observacion_digital.py`: contrato con `identidades`, `contextos`, `dimensiones`. `plan_adquisicion_obs_digital_service.py`: Gemini compila exclusivamente términos explícitos del Marco; no inventa plataformas ni tipos de evidencia. `adquisicion_web_publica_service.py`: construye consultas identidad+contexto/dimensión y consulta general; máximo 10 resultados por consulta; deduplicación por cadena URL. `busqueda_contexto_service.py` reutiliza el buscador en T0, circuito separado de O4.
- `adquisicion_obs_digital_service.py`: coordinador de O4, evalúa temporalidad de la publicación contra período congelado, pertinencia, admisión y persistencia; no muestra una fase explícita de reinspección de URLs históricas. `MAX_DOCUMENTOS=30`; O4 procesó las 19 candidatas. `NO_DETERMINABLE` no es fecha cero.
- `persistencia_adquisicion_obs_digital_service.py`: `incorporar()` localiza publicación por observación+URL, crea publicación si falta, evita evidencia duplicada del mismo `publicacion_id`+`ejecucion_id`+`tipo` y crea evidencia con contenido por corte; en publicaciones ya existentes actualiza `ultima_observacion_en`. No compara contenido, no emite eventos de cambio, no individualiza comentarios ni los fecha. **Posibilidad estructural**, aún no prueba end-to-end, de preservar textos por ejecución. `PublicacionDigitalObservada` tiene campos `autor`, `cuenta`, `external_id`, fechas primera/última observación; `EvidenciaDigital` contiene `contenido`, `contenido_en`, `incorporado_en`, `external_id`, `autor_publico`.

### Interpretación y límites
- Principal cuello de botella para conversación y sentimiento público: cobertura y profundidad de adquisición, no un fallo demostrado del clasificador semántico.
- No interpretar menciones institucionales o declaraciones de la identidad como valoraciones de terceros hacia ella. No usar URLs como denominador de opiniones.
- Distinguir fecha de publicación original, fecha de evento/comentario/modificación (si se conoce) y fecha de observación/detección. El inicio histórico observado es el mínimo **acreditado** y puede retroceder con nuevos hallazgos; no es la primera publicación existente ni reescribe períodos congelados.
- Próximos cortes: objetivo de combinar descubrimiento incremental/retrospectivo con reinspección de publicaciones conocidas, preservar snapshots y detectar cambios; sujeto a acceso real, presupuesto, cobertura y contratos. **Diseño pendiente, no implementado.**
- Mantener postergada P4.8.6.4: no revalidar retroactivamente O4. El seguimiento histórico futuro de O5…On es una capacidad nueva a diseñar, no autorización para reabrir ese trabajo.

### Pendientes verificables
1. Auditar `PublicacionDigitalRepository.obtener_por_url`, restricciones reales de base y API/modelos de lectura antes de definir comparación y snapshots; verificar si otros servicios ya implementan revisión histórica.
2. Definir estrategia de búsqueda social independiente de la interpretación del Marco; recuperación por capacidades y mecanismos permitidos; diagnósticos explícitos de fallos.
3. Evaluar granularidad de comentarios, procedencia, fechas y snapshots, sin crear tablas prematuramente.
4. Diseñar plan de seguimiento histórico de publicaciones conocidas, separándolo de descubrimiento; priorización y cobertura auditable.
5. Retomar integración de análisis semántico y UI basada en resultados persistidos una vez que la cobertura y elegibilidad estén claramente delimitadas.

**Archivos auditados:** `buscador_contexto_web.py`, `busqueda_contexto_service.py`, `adquisicion_web_publica_service.py`, `plan_adquisicion_observacion_digital.py`, `plan_adquisicion_obs_digital_service.py`, `adquisicion_obs_digital_service.py`, `persistencia_adquisicion_obs_digital_service.py`, modelos de publicación/evidencia aportados previamente. **No se modificó código de aplicación ni base de datos.**


---

# Checkpoint 9.6 — 2026-10-13 — integración social y decisión de unificación

**Origen:** continuidad documentada tras checkpoint 9.5, con pruebas y capturas relatadas en el proyecto. No representa una nueva auditoría de código fuente ni de la base de datos.

- Flujo de captura social ampliado de Facebook a Instagram MHTML, usando adquisición y adaptación multifuente, análisis semántico común y cierre de informe histórico.
- Prueba real Instagram: publicación 2025-01-22, estado `INFORME_DISPONIBLE`, 10 comentarios clasificados como positivos en UI. **Pendiente** verificar si están dirigidos a la identidad; no inferir 100 % de apoyo o posicionamiento.
- Facebook histórico 2023 continúa visible con informes y contadores de interacción recuperados. Instagram: métricas de interacción no integradas; ausencia no es cero.
- Curva actual une puntos de publicaciones/plataformas/años diferentes. Se identificó riesgo de interpretación de avance no demostrado; corrección de presentación pendiente.
- O1 2026 permanece separado de evidencia histórica 2023/2025. No consta persistencia de análisis históricos en O1/BD.
- Acuerdo de producto: un Observatorio Digital multifuente, valoración dirigida y recursos expresivos (sarcasmo/ironía) contabilizados como dimensiones complementarias; filtros y evidencias a demanda; experiencia APB.
- Prioridad inmediata: revisar contratos y código existente, ensamblar sin reescribir ni duplicar. **P4.8.9 ABIERTO**.
- Se trabajó en respaldo PowerShell del proyecto. No consta aquí verificación independiente de los ZIP, restauración ni exportación PostgreSQL; confirmar antes de declarar backup completo.
- No se reabre P4.8.6.4.


## Checkpoint 9.7 — 2026-10-13 — Proyecto Mina Clavero y fallo de fecha
**Alcance:** continuidad documental posterior al 9.6; **sin cambios de código ni base de datos**.

- Se creó proyecto independiente «Mina Clavero — Observatorio Turístico Digital» y observación «Mina Clavero — Destino turístico», con Marco específico orientado a reputación territorial, destinatarios, temas emergentes y expresividad.
- Se registró identificador `NOMBRE: Mina Clavero` (manual, activo, no verificado).
- Corte 01 PENDIENTE, 01/01/2024 12:00:00 a 31/05/2027 11:59:00, 1 identificador congelado; no consta auditoría DB del snapshot.
- Se incorporó `FacebookMinaClavero(1).mhtml`; UI mostró interacciones recuperadas y análisis en curso. Log posterior: `ValueError: La publicación no tiene fecha verificable. No se puede asignar temporalmente.` La etapa semántica no produjo informe. **Prueba NO SUPERADA.**
- Principios ratificados: EMM; Escuchas separado de Observatorio; dashboard adaptable y explicativo, filtros con evidencias bajo demanda; sin certeza injustificada.
- Pendiente prioritario: revisar extractor Facebook y análisis de fecha, proponer tratamiento de fecha indeterminada sin falsificar cortes; reintentar idempotentemente; luego validar análisis real. **P4.8.9 ABIERTO.**
- No se altera ni reemplaza el checkpoint 9.6; P4.8.6.4 continúa postergado.


---

## Checkpoint 9.8 — 2026-10-14 — V2 vinculada al informe React


**P4.8.9 ABIERTO**. Informe piloto React Mina Clavero: conexión de métricas V2 **validada visualmente** en PDF de 5 páginas `frontend(5).pdf` (14/10/2026 21:11). El informe sigue identificado como **piloto exploratorio no persistido**; no afirmar que el corte O1 esté ejecutado ni consolidado. O1 permanece PENDIENTE según último estado conocido; no se comprobó nuevamente en BD.

## Captura real y trazabilidad
- Captura registrada: `capturas/observaciones_sociales/2d8e5971-1396-4ac7-97ca-35d32eb73461/6afb127c0a4fc3ffe436a91deb023d7b8ac6a48c04eca121030bec6efe8d7f92/`.
- Archivos previos observados en terminal: `captura.mhtml` (8739033 bytes), `estado.json` (889 bytes), `metricas_interaccion.json` (1149 bytes). Se creó por separado `metricas_interaccion_v2.json` mediante `enriquecer_captura`; salida confirmada `V2 guardada correctamente`, sin sobrescribir histórico.
- Intervenciones recuperadas 320: comentarios 163, respuestas 157; 303 analizables, 17 sin texto interpretable. Facebook informa 337 comentarios; diferencia 17 **no explicada** (no equiparar automáticamente con los 17 multimedia).
- Publicación: 149 reacciones, 337 comentarios según Facebook, 29 compartidos. Contadores de intervención: comentarios 83 con contador/80 sin contador, 503 reacciones; respuestas 53 con contador/104 sin contador, 107 reacciones. Total 136 con contador/184 sin contador, 610 reacciones observadas. Sin contador ≠ cero; reacciones ≠ personas ni apoyo al destino.
- PDF página 1 confirma visualización de todas las cifras; muestra `Fecha de captura registrada: No disponible`. Investigar metadata/procedencia, sin inventar fecha.

## Análisis semántico del piloto (no persistido)
- 19 destinatarios textuales exactos «Mina Clavero»: 14 NEGATIVO, 2 MIXTO, 2 POSITIVO, 1 INDETERMINABLE. Otros 284 registros con otros destinatarios o expresiones diferentes: **no clasificarlos automáticamente como valoración del destino**.
- Tono general de 303: 213 NEGATIVO, 52 NEUTRO, 32 POSITIVO, 6 MIXTO. No confundir tono global con posicionamiento de Mina Clavero.
- Temas con referencias limitadas, no frecuencias globales: ocupación turística (4), policía caminera (3), economía nacional (3), precios alojamientos/gastronomía (3), entretenimiento nocturno (2).
- Sin curva temporal validada; una publicación no es muestra representativa.

## Problemas/puntos pendientes para siguiente sesión
1. PDF de cinco páginas: páginas 4 y 5 casi vacías; página 4 solo título «Explorador de evidencias · 303 resultados». Revisar CSS de impresión, renderizado/exportación y comportamiento de explorador, sin asumir que el explorador interactivo falla por el PDF. Confirmar que botones «Ver evidencias» despliegan comentarios reales trazables.
2. Revisar etiqueta `Fecha de captura registrada: No disponible` frente a `estado.json`; diferenciar captura, publicación y carga.
3. Resolver persistencia auditable del análisis e informe real de O1, con fecha de publicación no acreditada; no asignar tiempo ficticio ni ejecutar corte sin contrato temporal claro.
4. Evaluar integridad de destinatarios más frecuentes: en PDF los rótulos no se aprecian, solo cifras (19,15,10,8,7...). Revisar visualización y procedencia.
5. Conservar alcance P4.8.9 ABIERTO; P4.8.6.4 POSTERGADO. No reingestar captura, no repetir extracción V2, no volver a llamar Gemini ni correr builds innecesarios.

## Próximo paso mínimo
Abrir en React el informe Mina Clavero y probar **Ver evidencias** y **Explorador de evidencias**; después inspeccionar únicamente los estilos/componente de impresión que provocan páginas vacías. Trabajar desde código vigente de VSCode, no sustituirlo por versiones antiguas de ZIP.


## Checkpoint 9.9 (provisional) — 16/10/2026 — P4.8.9 dashboard transversal
- Usuario ratifica cuatro pasos: (1) incorporación de 3 capturas [validado], (2) dashboard contextual [en curso], (3) filtros/evidencias, (4) análisis integral del corte. No nuevas capturas hasta finalizar.
- Rectificación del reel: 07/10/2026 declarada por operador; 2 snapshots de 15/10; 372 clasificaciones únicas. Publicación Traslasierra Noticias 12/10, captura 13/10, incorporada documentalmente, sin análisis semántico propio.
- D-024, D-052 y `PlanInformeContextual` V1 confirman que el Marco y evidencia gobiernan informe; regex turísticas en React son desvío.
- Paquete preparado, no validado en VSCode: React sin regex de negocio, backend reutiliza planificador con estructura OTRA y advertencia; no se afirma que exista todavía agrupación semántica contextual.
- Pendiente prioritario: conectar contexto interpretado persistido y categorías/temas/destinatarios trazables al informe de Observatorio; no crear planificador paralelo.


## Checkpoint P4.8.9 — 2026-10-17 — PAUSA PARA RESPALDO GITHUB

**Validado en UI:** O1 Mina Clavero PARCIAL; dos publicaciones con análisis atribuido, tres capturas, 675 intervenciones clasificadas. Incorporación de segundo análisis confirmada. Vista técnica intacta; vista cliente «Ver informe» conectada; evidencias conservadas. Informe cliente muestra secciones 1–6 e impresión/PDF.

**No validado/no cerrado:** parche posterior de gráfico circular de destinatario explícito y desglose de valoración de Mina Clavero; pertinencia real al Marco; equivalencia Policía Caminera/Caminera; revisión final de informe cliente e impresión.

**Retomar exactamente en:** verificar si el parche de pertinencia/destinatario propuesto se aplicó; antes de nuevas modificaciones confirmar la fuente de pertinencia semántica en el análisis guardado. Mantener vista técnica y evitar reejecutar Gemini.

**Resguardo:** GitHub debe registrar código y docs, no `.env`, secretos, capturas privadas ni base de datos. PostgreSQL requiere backup separado. Confirmar `git status`, exclusiones y commit/push exitoso antes de marcar GitHub completado.

