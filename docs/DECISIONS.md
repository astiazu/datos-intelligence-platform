# DECISIONS — Registro de decisiones

> Migración inicial desde MASTER checkpoint 9.4. `PENDIENTE_VERIFICAR` significa que la fuente no proporciona una fecha precisa o una decisión formal comprobable. El registro no inventa fechas.

## D-001 — Escucha depende de Cliente, no de Investigación
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** la escucha puede existir antes de que se defina una investigación y puede originarla posteriormente.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-002 — Fuente y Contexto son entidades distintas
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** una misma fuente genera múltiples publicaciones, conversaciones o situaciones a lo largo del tiempo.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-003 — ActorFuente separado de Contacto
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** una identidad observada en una red/canal no equivale a una identidad personal verificada dentro de la base DATOS.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-004 — Contenido original separado del análisis semántico
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** preservar evidencia, auditoría y capacidad de reprocesar con nuevos modelos/reglas.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-005 — Contexto e Investigación se relacionan N:M
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** una investigación puede usar varios contextos y un contexto puede reutilizarse sin duplicar sus contenidos.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-006 — Ingesta conserva trazabilidad independiente
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** el mismo contexto puede ser capturado más de una vez y mediante métodos diferentes (PDF, API, webhook, CSV, etc.).
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-007 — Completitud de archivo y completitud de fuente son diferentes
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** procesar todas las páginas de un PDF no demuestra que la plataforma de origen hubiera mostrado todos sus contenidos.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-008 — Cada captura de un Contexto genera una nueva Ingesta
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** las ingestas son evidencia temporal e inmutable de una captura. Una captura posterior del mismo Contexto no sobrescribe la anterior; permitirá comparar snapshots sin sobrescribir historia.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-009 — El método de adquisición es intercambiable respecto del modelo normalizado
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** PDF, API, webhook, CSV/XLSX, carga manual u otras integraciones son mecanismos de Ingesta. Una vez normalizado el contenido, alimentan el mismo modelo de Escucha. El acceso por URL/API dependerá de permisos y accesibilidad legítima, sin mecanismos de bypass.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-010 — Igualdad visible no equivale a identidad de observación
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** autor + texto + fecha visible pueden coincidir en observaciones distintas. DATOS no las colapsa automáticamente. Si la fuente no aporta un `id_externo` verificable, la Ingesta conserva identidad técnica de captura; el importador actual usa `metadata_original.registro_importacion`. Los IDs externos sólo se almacenan cuando provienen realmente de la fuente.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-011 — Un único dashboard final por Cliente con procedencia metodológica explícita
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** DATOS debe presentar una visión integrada de inteligencia para cada Cliente aunque la evidencia provenga de encuestas DATOS, Facebook, Instagram, WhatsApp u otras fuentes. La integración visual no elimina las diferencias metodológicas: cada indicador o resultado debe conservar fuente, contexto, instrumento/método, período, volumen y condición de representatividad. Un comentario social no se transforma en encuestado ni en medición poblacional.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-012 — El nombre del archivo es informativo; la evidencia se identifica por Ingesta, Contexto y hash
**Fecha:** PENDIENTE_VERIFICAR (no indicada junto a la decisión en el MASTER)
**Estado:** CERRADA
**Motivo:** cambiar el nombre de un archivo no crea evidencia nueva. El control de repetición usa `contexto_id + archivo_hash`. Una captura legítimamente nueva genera una nueva Ingesta y no sobrescribe evidencia histórica. El original se preserva en almacenamiento controlado asociado a Cliente → Contexto → Ingesta.
**Impacto:** Cambiar esta decisión requiere revisar las relaciones, trazabilidad o contratos afectados; detalle específico PENDIENTE_VERIFICAR.

## D-013 — Persistencia de ResultadoSemantico
**Fecha:** 2026-09-24
**Estado:** CERRADA
**Motivo:** El criterio experimental de 8.1 de no agregar tablas fue superado por la persistencia 1 Ingesta → 0..N ResultadoSemantico documentada en 8.2.
**Impacto:** Sustituye la restricción de no crear tablas para resultados semánticos; no modifica evidencia original.

## D-014 — Separación de series O y T
**Fecha:** 2026-10-07
**Estado:** CERRADA
**Motivo:** Las observaciones digitales y los cortes de Escucha responden a procesos y unidades distintos.
**Impacto:** Impide mezclar O1…On con T0…Tn.

## D-015 — Panel de posicionamiento prioritario
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** Los conteos de URLs no responden al objetivo de evaluar posicionamiento y sentimiento según el Marco.
**Impacto:** P4.8.7 antecede a la UI analítica y a la evolución O1…On.

## D-016 — Postergar revalidación histórica P4.8.6.4
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** La revalidación temporal retroactiva no es prioritaria para el siguiente desarrollo.
**Impacto:** Permanece en backlog, sin implementar ni solicitar archivos por ahora.

## D-017 — Análisis digital sin porcentajes inventados
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** O4 carece de un resultado analítico de sentimiento validado y los documentos no son unidades equivalentes.
**Impacto:** Obliga a persistir análisis elegible y denominadores verificables antes de graficar sentimiento.

## D-018 — Router sin decisiones de dominio
**Fecha:** 2026-10-07
**Estado:** CERRADA
**Motivo:** La construcción de snapshots corresponde a servicios, no a rutas HTTP.
**Impacto:** Mantiene los routers delgados y el contrato de dominio centralizado.

## D-019 — Utilidades transversales reutilizables
**Fecha:** 2026-10-07
**Estado:** CERRADA
**Motivo:** Evitar duplicación de extractores y funciones reutilizables en servicios particulares.
**Impacto:** Evaluar responsabilidad transversal antes de crear utilidades locales.


## D-020 — Restricción experimental de no persistir resultados semánticos
**Fecha:** 2026-09-24
**Estado:** REVERTED (por D-013)
**Motivo:** Checkpoint 8.1 estableció no agregar tablas mientras se validaba el backend experimental.
**Impacto:** La decisión D-013 de checkpoint 8.2 reemplazó expresamente esta restricción; no debe aplicarse al sistema actual.

## D-021 — Errores del proveedor semántico no invalidan la ingesta
**Fecha:** 2026-09-24
**Estado:** CERRADA
**Motivo:** Checkpoint 8.1 aprobó degradación elegante ante 429, 503 y fallos de configuración o validación.
**Impacto:** La evidencia permanece preservada; la UI informa análisis pendiente/fallido sin exponer claves ni errores internos.

## D-022 — Cortes temporales calculados desde evidencia persistida
**Fecha:** 2026-09-24
**Estado:** CERRADA
**Motivo:** Checkpoint 8.1 define etiquetas t1…tn ordenadas por fecha de captura, sin identidad de base de datos propia.
**Impacto:** Evita agregar columnas o tablas de tiempos por cada captura; la comparación debe respetar tamaño y comparabilidad de corpus.

## D-023 — Motor semántico transversal y hallazgos trazables
**Fecha:** 2026-09-23
**Estado:** CERRADA
**Motivo:** Checkpoint 8.0 fijó el contrato del Motor Semántico v1 en identidad, hallazgos universales, contextuales y evidencia respaldatoria.
**Impacto:** Cambios deben preservar contratos versionados y referencias comprobables a contenido_id.

## D-024 — El informe depende del Marco particular y de la evidencia
**Fecha:** 2026-09-23
**Estado:** CERRADA
**Motivo:** Checkpoints 8.0–8.8 establecen lectura contextual sin imponer una taxonomía universal rígida.
**Impacto:** El motor debe adaptar hallazgos e informe al instrumento y al Marco; no forzar porcentajes sin denominador válido.

## D-025 — El Proyecto es la unidad operativa central
**Fecha:** 2026-10-02
**Estado:** CERRADA
**Motivo:** Checkpoint 8.9 acordó integrar Contexto Inicial, Escuchas, Encuestas, evolución e informes alrededor del Proyecto.
**Impacto:** Los informes individuales conservan autonomía; el Proyecto los integra sin concatenarlos ni sustituir sus Marcos.

## D-026 — T0 requiere revisión y aprobación humana
**Fecha:** 2026-10-02
**Estado:** CERRADA
**Motivo:** Checkpoint 8.9 separó generación de Contexto Inicial y aprobación que lo convierte funcionalmente en T0.
**Impacto:** Un borrador no equivale a T0 aprobado; la evidencia nueva no reescribe retroactivamente T0.

## D-027 — T1…Tn son cortes analíticos, no cada ingesta
**Fecha:** 2026-10-03
**Estado:** CERRADA
**Motivo:** Checkpoint 9.0 precisa que una reingesta idéntica no produce automáticamente un nuevo corte analítico.
**Impacto:** La captura técnica y el corte de interpretación evolucionan por procesos diferentes.

## D-028 — Primero evidencia documental, después síntesis IA
**Fecha:** 2026-10-03
**Estado:** CERRADA
**Motivo:** Checkpoint 9.0 fija el orden de búsqueda, recuperación, preservación, análisis, revisión humana y aprobación.
**Impacto:** Prohíbe biografías o hallazgos generados desde conocimiento implícito del modelo sin respaldo documental.

## D-029 — Investigador construye corpus desde evidencia controlada
**Fecha:** 2026-10-03
**Estado:** CERRADA
**Motivo:** Checkpoint 9.0, secciones 10–12, rechaza pasar documentos sueltos o snippets como evidencia canónica.
**Impacto:** El orquestador reutiliza el motor físico y valida que cada URL citada exista en el corpus recuperado.

## D-030 — Trazabilidad provisional sin nuevas FK
**Fecha:** 2026-10-03
**Estado:** CERRADA
**Motivo:** Checkpoint 9.0, sección 13, admite metadatos de procedencia para la primera prueba del investigador.
**Impacto:** No agregar una migración exclusivamente por esas relaciones antes de validar el circuito real; reevaluar con evidencia.

## D-031 — Marco documental y T0 analítico son capas separadas
**Fecha:** 2026-10-03
**Estado:** CERRADA
**Motivo:** Checkpoint 9.0, sección 21, distingue contexto documental, Marco de análisis y estado de conocimiento inicial.
**Impacto:** El Marco orienta relevancia, no modifica hechos ni convierte hipótesis en evidencia.

## D-032 — Observación Digital es dominio separado de Escuchas
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31, define presencia, interacción observable y sentimiento como dimensiones diferentes.
**Impacto:** Requiere Marco de Observación explícito y resultados de Observación diferenciados de las series de Escucha.

## D-033 — Cobertura de plataformas declarada por capacidades
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.3, evita prometer cobertura universal de redes sociales.
**Impacto:** Cada proveedor declara operaciones disponibles; NO_CONFIGURADO o sin acceso no implica ausencia de actividad.

## D-034 — Identidad de búsqueda con verificación y control humano
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.4, fija núcleo verificado y términos sugeridos activables antes de ejecutar.
**Impacto:** No hardcodear identidades del piloto; un identificador activo no constituye evidencia verdadera.

## D-035 — Adquisición manual y automática con procedencia
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.6, admite providers y archivos del usuario como vías complementarias.
**Impacto:** Conciliar por identificadores externos y deduplicación conservadora; distinguir comentarios informados, recuperados y analizables.

## D-036 — Sentimiento sólo sobre texto evaluable
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.7, separa sentimiento de publicación y conversación pública observada.
**Impacto:** No inferir sentimiento de likes; admitir indeterminado/no clasificable y explicitar corpus y denominador.

## D-037 — Snapshots de métricas y evidencia inmutables
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, invariantes P3, exige conservar mediciones temporales anteriores.
**Impacto:** Nuevas observaciones no sobrescriben snapshots históricos y los gráficos consultan datos persistidos.

## D-038 — No introducir reconocimiento visual de personas en P3 v1
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.5, excluye reconocimiento visual automático de personas reales del alcance inicial.
**Impacto:** Las apariciones deben basarse en modalidades verificables dentro del alcance aprobado.

## D-039 — No ampliar proveedores sin necesidad validada
**Fecha:** 2026-09-24
**Estado:** CERRADA
**Motivo:** Checkpoint 8.1 pospuso reintentos automáticos y fallback multiproveedor hasta validar un backend real.
**Impacto:** La decisión era de alcance experimental; implementaciones posteriores deben leerse en su propio checkpoint, no como prohibición permanente.

## D-040 — P2.5 gráfico evolutivo desde resultados persistidos
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2 declara P2.5 cerrado y fija visualización sin nuevas llamadas de IA.
**Impacto:** No reabrir la evolución T0/T1…Tn sin defecto nuevo; conservar series deterministas y trazabilidad.

## D-041 — Marco de Observación no se reemplaza por Marco General
**Fecha:** 2026-10-06
**Estado:** CERRADA
**Motivo:** Checkpoint 9.2, sección 31.1, exige Marco de Observación propio y explícito.
**Impacto:** El Marco General es contexto transversal y no fallback silencioso.

## D-042 — Validación local de JSON y fallos de pertinencia
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** Checkpoint 9.4 documenta P4.8.5.12–14 con Pydantic local y estados explícitos.
**Impacto:** No depender de response_schema remoto ni declarar éxito cuando fallan todas las evaluaciones de pertinencia.

## D-043 — Fallback de planificación condicionado al error
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** Checkpoint 9.4 documenta recuperación controlada ante 429/503 y no ante 404 indiscriminado.
**Impacto:** Los errores de proveedor conservan clasificación precisa y no se ocultan con excepciones generales.

## D-044 — No recalcular análisis para mostrar resultados
**Fecha:** 2026-10-08
**Estado:** CERRADA
**Motivo:** Checkpoint 9.4 ratifica que el panel analítico debe consultar resultados persistidos.
**Impacto:** Abrir gráficos no repite adquisición, análisis IA ni modifica O4.

## Cierre de auditoría documental — 2026-10-08
La revisión cubre el MASTER 9.4 íntegro y registra las decisiones arquitectónicas, metodológicas y de alcance que no estaban explícitas en D-001 a D-019. D-020 documenta la regla transitoria de 8.1 y su reversión por D-013, sin modificar D-013. Las fechas D-001 a D-012 siguen como PENDIENTE_VERIFICAR: no hay fecha individual verificable en la fuente. Los estados de implementación deben consultarse exclusivamente en STATE.md. Las decisiones futuras se agregan al final sin reescribir registros cerrados.

## D-045 — Separar qué observar de dónde/cómo adquirir
**Fecha:** 2026-10-09
**Estado:** APROBADA COMO DIRECCIÓN DE DISEÑO; implementación pendiente
**Motivo:** Auditoría P4.8 confirma que el planificador de Gemini extrae contextos/dimensiones explícitos del Marco, mientras la búsqueda ejecuta consultas web genéricas.
**Impacto:** El Marco define el objeto y la interpretación; la estrategia operativa selecciona proveedores y modalidades de búsqueda según capacidades, sin inventar identidades, temas ni evidencia. Conservar reutilización del buscador compartido con T0; no añadir condiciones sociales ad hoc al recuperador HTML.

## D-046 — Histórico observado acumulado y seguimiento en cortes futuros
**Fecha:** 2026-10-09
**Estado:** APROBADA COMO REQUISITO DE PRODUCTO; diseño e implementación pendientes
**Motivo:** Una publicación antigua puede recibir comentarios nuevos o modificar su contenido en cortes posteriores.
**Impacto:** Diferenciar descubrimiento nuevo/retrospectivo de reinspección de publicaciones conocidas. Preservar versiones por corte y distinguir fecha de publicación, evento/modificación y detección. La fecha inicial es la más antigua **acreditada** hasta el momento, revisable hacia atrás; no altera snapshots ni períodos congelados. Cada corte debe declarar alcance de reinspección y limitaciones; no prometer revisión exhaustiva de toda la web. No reactivar P4.8.6.4.

## D-047 — Mantener arquitectura y normalizar nombres en refactorización controlada
**Fecha:** 2026-10-09
**Estado:** CRITERIO DE MANTENIMIENTO; refactorización pendiente
**Motivo:** Archivos `plan_adquisicion_observacion_digital.py`, `plan_adquisicion_obs_digital_service.py`, `adquisicion_web_publica_service.py` y `adquisicion_obs_digital_service.py` tienen nombres fácilmente confundibles pero responsabilidades distintas.
**Impacto:** Documentar mapa de responsabilidades; no renombrar archivos ni romper imports durante auditoría. Revisar normalización de nombres únicamente en un cambio acotado con prueba focalizada.

## D-048 — Un Observatorio Digital multifuente; reutilizar Escuchas
**Fecha:** 2026-10-13
**Estado:** DECISIÓN DE PRODUCTO APROBADA; integración pendiente
**Motivo:** Las piezas de adquisición, normalización, clasificación e informe ya existen y no deben duplicarse.
**Impacto:** Integrar Facebook, Instagram y futuras fuentes en un mismo tablero y motor, preservando procedencia, Marco congelado, cobertura y resultados históricos. Evitar nuevos observatorios, clasificadores y gráficos redundantes.

## D-049 — Valoración y sarcasmo/ironía en dimensiones complementarias
**Fecha:** 2026-10-13
**Estado:** CRITERIO APROBADO; verificar contrato y resultados antes de implementar
**Motivo:** Un comentario negativo puede ser simultáneamente sarcástico; tratarlos como clases excluyentes distorsiona conteos.
**Impacto:** Contabilizar valoraciones y recursos expresivos por separado, sin duplicar comentarios; permitir filtros combinados y revisión de evidencias. No inferir sarcasmo o ironía sin clasificación sustentada.

## D-050 — Resumen APB con comentarios consultables a pedido
**Fecha:** 2026-10-13
**Estado:** CRITERIO UX APROBADO; implementación pendiente
**Motivo:** La pantalla debe mostrar resultados útiles sin saturarse con textos.
**Impacto:** Vista agregada, filtros por valoración/recurso/fuente/período según datos existentes y despliegue voluntario de comentarios, fundamentos y referencias auditables.

## D-051 — Preservar separación conceptual de métricas dentro de UI única
**Fecha:** 2026-10-13
**Estado:** CRITERIO APROBADO; implementación pendiente
**Motivo:** Integración visual no implica equivalencia estadística entre reacciones y opiniones.
**Impacto:** Mantener conteos de interacción disponibles junto a clasificación semántica; señalar ausencia de datos y evitar curvas de avance artificiales al conectar muestras heterogéneas.


## D-052 — EMM, dashboards adaptables y evidencia investigable
**Fecha:** 2026-10-13
**Estado:** PRINCIPIO DE PRODUCTO APROBADO; implementación y auditoría pendientes
**Motivo:** El Marco determina qué investigar e interpretar; las conversaciones contienen aspectos, destinatarios y temas emergentes no reducibles a un sentimiento global.
**Impacto:** En Observatorio Digital, seleccionar visualizaciones según Marco y evidencia real; acompañarlas con explicación, denominadores, cobertura y límites. Filtros por valoración, tema, destinatario, recurso expresivo, fecha y fuente, con evidencias bajo demanda. No atribuir sentimientos sobre otros actores a la entidad observada ni duplicar comentarios por aspectos múltiples.

## D-053 — Escuchas y Observatorio Digital son productos distintos
**Fecha:** 2026-10-13
**Estado:** APROBADA
**Motivo:** Las encuestas y consultas corresponden a Escuchas, no al Observatorio Digital.
**Impacto:** Compartir motor y componentes solo cuando sea técnicamente correcto, preservando flujos, contratos y experiencia de cada producto. No convertir el Observatorio en una interfaz de encuestas.

## D-054 — Prueba Mina Clavero y tratamiento de fechas sin acreditar
**Fecha:** 2026-10-13
**Estado:** DIAGNÓSTICO CONFIRMADO; solución técnica PENDIENTE
**Motivo:** Captura Facebook ingresada correctamente, pero `ejecutar_primer_analisis.py` detuvo procesamiento al faltar `fecha_publicacion` verificable. No hubo análisis semántico ni informe validado.
**Impacto:** Auditar extractor Facebook, referencias relativas y contrato de corte antes de cambiar código. Estudiar desacoplar clasificación de asignación temporal; sin fecha acreditada, no incluir en cortes/curvas como si estuviera fechada. Preservar idempotencia y evidencia ya registrada.


## D-055 — Métricas sociales observadas con cobertura explícita
**Fecha:** 2026-10-14
**Estado:** VALIDADO EN PILOTO REACT, no generalizado
**Motivo:** La captura de Mina Clavero conserva métricas históricas y ahora agrega V2 de reacciones a comentarios/respuestas sin sobrescritura.
**Impacto:** Separar contadores de publicación y reacciones de intervenciones; exponer con/sin contador; sin contador no es cero, no inferir personas únicas ni apoyo. No fabricar cobertura ni fecha de captura.

## D-056 — El informe exportado también es producto auditable
**Fecha:** 2026-10-14
**Estado:** PROBLEMA DETECTADO; corrección pendiente
**Motivo:** PDF `frontend(5).pdf` presenta páginas 4 y 5 casi vacías y sección de explorador sin filas visibles en impresión.
**Impacto:** Revisar impresión/exportación y evidencia consultable, diferenciando fallo de exportación de funcionamiento interactivo. P4.8.9 no se cierra por ver métricas.


## D-056 — Dashboard guiado por Marco, no por palabras clave en React (16/10/2026)
**Estado:** APROBADA; integración parcial, pendiente de validar en instalación real.
**Motivo:** El agrupador turístico de P4.8.9 permitió visualizar destinatarios pero introdujo taxonomía fija inaplicable a PYME, marcas personales u otras entidades. Reafirma D-024 y D-052.
**Impacto:** El frontend solo presenta resultados persistidos; el Marco y los contratos semánticos determinan dimensiones, agrupaciones y trazabilidad. Reutilizar `PlanInformeContextual` (V1 de Escuchas) sin crear un segundo planificador; Observatorio necesita adaptación contextual estructurada. No inventar categorías ni ejecutar IA al abrir el informe.


## 2026-10-17 — P4.8.9 — Informe cliente separado de análisis técnico

**Decisión:** conservar intactos «Consultar análisis del corte» y «Ver evidencias» y agregar «Ver informe» para el cliente. `InformeObservatorioCliente.tsx` interpreta y presenta resultados persistidos sin IA en tiempo de consulta. Se mantiene el principio EMM («El Marco Manda»): el objeto de Mina Clavero es el destino turístico, no automáticamente gobierno, policía, prestadores o cualquier mención geográfica.

**Decisión de métricas:** separar distribución general de intervenciones, destinatario explícito y pertinencia efectiva al Marco. No titular como «pertinentes al Marco» las coincidencias textuales de destinatario. No fusionar «Policía Caminera» y «Caminera» por similitud léxica: verificar relación validada y no duplicación.

**Decisión de continuidad:** congelar estado funcional para respaldo GitHub antes de nuevos parches. El parche sugerido en conversación para torta/destinatario no está confirmado como instalado.

