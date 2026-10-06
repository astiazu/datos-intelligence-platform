// frontend\src\types\index.ts

export type LoginResponse = {
  access_token: string;
  token_type: string;
};

export type MeResponse = {
  id: string;
  email: string;
  tipo: string;
  activo: boolean;
};

export type Membresia = {
  id: string;
  usuario_id: string;
  cliente_id: string;
  rol: string;
  activo: boolean;
};

export type Cliente = {
  nombre: string;
  descripcion: string;
  id: string;
  activo: boolean;
  creado_en: string;
};

export type Proyecto = {
  id: string;
  cliente_id: string;
  nombre: string;
  descripcion: string | null;
  marco_analisis: string | null;  
  creado_en: string;
};

export type InvestigacionResumen = {
  id: string;
  proyecto_id: string;

  nombre: string;
  codigo: string | null;

  tipo: string;
  metodologia: string;
  estado: string;

  universo_estimado: number | null;
  tamano_muestra_objetivo: number | null;

  fecha_inicio_prevista: string | null;
  fecha_fin_prevista: string | null;

  version_diseno: number;
  activo: boolean;

  creado_en: string;
};

export type InvestigacionDetalle = {
  id: string;
  proyecto_id: string;

  nombre: string;
  descripcion: string | null;
  codigo: string | null;

  tipo: string;
  metodologia: string;
  estado: string;

  objetivo_general: string | null;
  objetivos_especificos: unknown[] | null;
  preguntas_investigacion: unknown[] | null;
  hipotesis: string | null;
  variables_clave: unknown[] | null;

  universo_descripcion: string | null;
  universo_estimado: number | null;
  unidad_analisis: string | null;
  criterios_inclusion: unknown[] | null;
  criterios_exclusion: unknown[] | null;
  fuente_universo: string | null;
  marco_muestral_descripcion: string | null;

  alcance_territorial:
    | Record<string, unknown>
    | unknown[]
    | null;

  variables_segmentacion: unknown[] | null;
  cuotas_objetivo:
    | Record<string, unknown>
    | unknown[]
    | null;

  usar_precision_muestral: boolean;
  tipo_muestreo: string | null;
  tamano_muestra_objetivo: number | null;
  margen_error_objetivo: string | number | null;
  nivel_confianza: string | number | null;
  supuesto_p: string | number | null;

  estratos: unknown[] | null;

  ponderacion_prevista: boolean;
  variables_ponderacion: unknown[] | null;

  fuente_contactos:
    | Record<string, unknown>
    | unknown[]
    | null;

  cobertura_variables:
    | Record<string, unknown>
    | null;

  fecha_inicio_prevista: string | null;
  fecha_fin_prevista: string | null;

  fecha_inicio_real: string | null;
  fecha_fin_real: string | null;

  version_diseno: number;

  notas_metodologicas: string | null;
  advertencias_metodologicas: unknown[] | null;

  activo: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type EncuestaResumen = {
  id: string;
  investigacion_id: string;
  nombre: string;
  version: number;
  estado: string;
  activo: boolean;
  congelada_en: string | null;
};

export type EncuestaDetalle = {
  id: string;
  investigacion_id: string;

  nombre: string;
  titulo_publico: string | null;
  descripcion: string | null;
  introduccion: string | null;
  texto_consentimiento: string | null;
  mensaje_final: string | null;

  configuracion: Record<string, unknown> | null;

  version: number;
  estado: string;
  congelada_en: string | null;
  activo: boolean;

  creado_en: string;
  actualizado_en: string;
};

export type EncuestaSeccion = {
  id: string;
  encuesta_id: string;
  titulo: string;
  descripcion: string | null;
  orden: number;
  activo: boolean;
  creado_en: string;
};

export type Pregunta = {
  id: string;
  encuesta_id: string;
  seccion_id: string | null;

  codigo: string | null;
  texto: string;
  tipo: string;
  orden: number;
  obligatoria: boolean;
  ayuda: string | null;

  aleatorizar_opciones: boolean;

  min_selecciones: number | null;
  max_selecciones: number | null;

  valor_min: number | null;
  valor_max: number | null;

  configuracion: Record<string, unknown> | null;

  activo: boolean;
  creado_en: string;
};

export type PreguntaOpcion = {
  id: string;
  pregunta_id: string;

  valor: string;
  texto: string;
  orden: number;

  es_otro: boolean;
  activo: boolean;

  creado_en: string;
};

export type CampanaResumen = {
  id: string;
  investigacion_id: string;
  muestra_id: string;
  encuesta_id: string;

  nombre: string;
  codigo: string | null;

  estado: string;
  canal: string;

  fecha_inicio_planificada: string | null;
  fecha_fin_planificada: string | null;

  activo: boolean;
};

export type CampanaDetalle = CampanaResumen & {
  descripcion: string | null;
  mensaje_invitacion: string | null;
  instrucciones_campo: string | null;

  configuracion: Record<string, unknown> | null;

  fecha_inicio_real: string | null;
  fecha_fin_real: string | null;

  creado_en: string;
  actualizado_en: string;
};

export type ParticipacionResumen = {
  id: string;
  campana_id: string;
  muestra_miembro_id: string;

  estado: string;
  intentos_contacto: number;

  fecha_primer_contacto: string | null;
  fecha_inicio: string | null;
  fecha_finalizacion: string | null;

  activo: boolean;
};

export type ParticipacionDetalle = ParticipacionResumen & {
  motivo_estado: string | null;
  referencia_externa: string | null;
  metadatos: Record<string, unknown> | null;

  creado_en: string;
  actualizado_en: string;
};

export type RespuestaOpcion = {
  id: string;
  opcion_id: string;
  creado_en: string;
};

export type Respuesta = {
  id: string;
  participacion_id: string;
  pregunta_id: string;

  valor_texto: string | null;
  valor_numerico: number | null;
  valor_booleano: boolean | null;

  opciones: RespuestaOpcion[];

  creado_en: string;
  actualizado_en: string;
};

// ======================================================
// ESCUCHA
// ======================================================

export type Fuente = {
  id: string;
  cliente_id: string;

  nombre: string;
  descripcion: string | null;

  tipo: string;
  canal: string;

  configuracion: Record<string, unknown> | null;

  activo: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type ContextoFuente = {
  id: string;
  fuente_id: string;

  tipo: string;

  titulo: string | null;
  descripcion: string | null;

  contenido_original: string | null;

  url_origen: string | null;
  id_externo: string | null;

  fecha_origen: string | null;

  metadata_original: Record<string, unknown> | null;

  activo: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type Ingesta = {
  id: string;
  contexto_id: string;

  metodo: string;
  fecha_captura: string;

  archivo_nombre: string | null;
  archivo_hash: string | null;
  archivo_referencia: string | null;

  parser: string | null;
  parser_version: string | null;

  estado: string;
  extraccion_archivo: string;
  completitud_fuente: string;

  cantidad_registros: number;

  metadata_ingesta: Record<string, unknown> | null;

  creado_en: string;
};

export type Contenido = {
  id: string;

  ingesta_id: string;
  contexto_id: string;

  actor_fuente_id: string | null;
  contenido_padre_id: string | null;

  id_externo: string | null;

  tipo: string;

  autor_visible_original: string | null;
  responde_a_visible: string | null;

  texto_original: string | null;

  fecha_origen: string | null;
  fecha_visible_original: string | null;

  interacciones: Record<string, unknown> | null;

  editado: boolean;
  truncado: boolean;

  confianza_extraccion: string;

  metadata_original: Record<string, unknown> | null;

  creado_en: string;
};

export type ActorFuente = {
  id: string;
  fuente_id: string;

  id_externo: string | null;

  nombre_visible: string | null;
  clave_normalizada: string | null;

  metadata_original: Record<string, unknown> | null;

  primera_aparicion: string | null;
  ultima_aparicion: string | null;

  activo: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type InvestigacionContexto = {
  investigacion_id: string;
  contexto_id: string;

  rol: string | null;
  notas: string | null;

  creado_en: string;
};

// ============================================================
// ESCUCHA - RESULTADOS DE INGESTA
// ============================================================

export type ResultadoIngestaInfo = {
  id: string;
  contexto_id: string;
  metodo: string;
  estado: string;
  archivo_nombre: string | null;
  fecha_captura: string;
  parser: string | null;
  parser_version: string | null;
  cantidad_registros_declarados: number;
};

export type ResultadoIngestaResumen = {
  total_contenidos: number;
  publicaciones: number;
  comentarios: number;
  respuestas: number;
  mensajes: number;
  otros: number;
  actores_unicos: number;
};

export type ResultadoIngestaCobertura = {
  con_interaccion_visible: number;
  sin_interaccion_visible: number;
  editados: number;
  truncados: number;
  no_truncados: number;
};

export type ResultadoIngestaCalidad = {
  con_texto: number;
  con_autor: number;
  con_actor: number;
  con_fecha_visible: number;
  con_fecha_normalizada: number;

  confianza_alta: number;
  confianza_media: number;
  confianza_baja: number;
  confianza_no_determinada: number;

  porcentaje_confianza_alta: number;
  porcentaje_texto_recuperado: number;
  porcentaje_autor_identificado: number;
};

export type ResultadoIngestaTipoContenido = {
  tipo: string;
  cantidad: number;
};

export type ResultadoIngestaActividadActor = {
  actor_fuente_id: string;
  autor: string;
  intervenciones: number;
};

export type ResultadoIngestaDistribucionActividad = {
  intervenciones: number;
  cantidad_actores: number;
};

export type ResultadoIngestaInteracciones = {
  registros_con_dato_visible: number;
  registros_numericos: number;
  registros_ambiguos: number;
  total_visible_normalizado: number;
};

export type ResultadosIngesta = {
  ingesta: ResultadoIngestaInfo;
  resumen: ResultadoIngestaResumen;
  cobertura: ResultadoIngestaCobertura;
  calidad: ResultadoIngestaCalidad;

  distribucion_tipos: ResultadoIngestaTipoContenido[];

  actividad_actores: ResultadoIngestaActividadActor[];

  distribucion_actividad_actores:
    ResultadoIngestaDistribucionActividad[];

  interacciones: ResultadoIngestaInteracciones;
};

export type Escucha = {
  id: string;
  cliente_id: string;
  proyecto_id: string | null;
  nombre: string;
  descripcion: string | null;
  marco_analisis: string | null;
  activo: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type EscuchaResumen = {
  id: string;
  cliente_id: string;
  proyecto_id: string | null;
  nombre: string;
  descripcion: string | null;
  marco_analisis: string | null;
  activo: boolean;
  creado_en: string;
};