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