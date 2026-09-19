// frontend/src/api/analytics.ts

import { API_URL } from "./config";

export type AnalyticsCampo = {
  investigacion_id: string;

  total_participaciones: number;

  pendientes: number;
  contactadas: number;
  iniciadas: number;
  completadas: number;
  rechazadas: number;
  no_responde: number;
  abandonadas: number;
  inhabilitadas: number;

  tasa_completitud: number;
  tasa_contacto: number;
};

export type AnalyticsOpcion = {
  opcion_id: string;
  valor: string;
  texto: string;
  orden: number;
  cantidad: number;
  porcentaje: number;
};

export type AnalyticsPreguntaOpcionUnica = {
  investigacion_id: string;
  pregunta_id: string;
  codigo: string;
  texto: string;
  tipo: string;
  total_respuestas: number;
  distribucion: AnalyticsOpcion[];
};

export type AnalyticsPreguntaNumerica = {
  investigacion_id: string;
  pregunta_id: string;
  codigo: string;
  texto: string;
  tipo: string;

  total_respuestas: number;

  promedio: number | null;
  minimo: number | null;
  maximo: number | null;
  mediana: number | null;

  valor_min_configurado: number | null;
  valor_max_configurado: number | null;
};

export type AnalyticsRespuestaTexto = {
  respuesta_id: string;
  texto: string;
};

export type AnalyticsPreguntaAbierta = {
  investigacion_id: string;
  pregunta_id: string;
  codigo: string;
  texto: string;
  tipo: string;
  total_respuestas: number;
  respuestas: AnalyticsRespuestaTexto[];
};

export type AnalyticsSiNoDetalle = {
  cantidad: number;
  porcentaje: number;
};

export type AnalyticsPreguntaSiNo = {
  investigacion_id: string;
  pregunta_id: string;
  codigo: string;
  texto: string;
  tipo: string;
  total_respuestas: number;
  si: AnalyticsSiNoDetalle;
  no: AnalyticsSiNoDetalle;
};

export type AnalyticsOpcionMultiple = {
  opcion_id: string;
  valor: string;
  texto: string;
  orden: number;
  cantidad: number;
  porcentaje_respondentes: number;
  porcentaje_selecciones: number;
};

export type AnalyticsPreguntaOpcionMultiple = {
  investigacion_id: string;
  pregunta_id: string;
  codigo: string;
  texto: string;
  tipo: string;
  total_respuestas: number;
  total_selecciones: number;
  opciones: AnalyticsOpcionMultiple[];
};

export type AnalyticsPrecisionMuestral = {
  precision_disponible: boolean;

  modo:
    | "DESACTIVADO"
    | "UNIVERSO_DESCONOCIDO"
    | "UNIVERSO_CONOCIDO";

  tamano_universo: number | null;
  nivel_confianza: number | null;

  proporcion_esperada: number | null;
  proporcion_asumida: boolean;

  advertencias: string[];

  margen_error_objetivo: number | null;
  n_requerido_objetivo: number | null;
  n_observado: number | null;

  margen_error_estimado: number | null;
  nivel_precision: string | null;

  avance_requerimiento_estadistico_porcentaje: number | null;

  cantidad_marco_contactos: number | null;
  cantidad_elegibles: number | null;

  muestra_objetivo_configurada: number | null;
  avance_muestra_planificada_porcentaje: number | null;
};

export type AnalyticsDiagnosticoAlerta = {
  codigo: string;
  severidad: "INFO" | "ADVERTENCIA" | "CRITICA";
  mensaje: string;
};

export type AnalyticsDiagnosticoMetodologico = {
  precision:
    | "NO_EVALUABLE"
    | "MUY_BAJA"
    | "BAJA"
    | "ADECUADA"
    | "ALTA"
    | "MUY_ALTA";

  cobertura_marco:
    | "NO_EVALUABLE"
    | "SIN_COBERTURA"
    | "INSUFICIENTE"
    | "SUFICIENTE";

  factibilidad:
    | "NO_EVALUABLE"
    | "NO_FACTIBLE"
    | "EN_RIESGO"
    | "FACTIBLE";

  representatividad: "NO_DETERMINADA";

  tamano_universo: number | null;
  cantidad_marco_contactos: number | null;
  cantidad_elegibles: number | null;

  n_requerido_objetivo: number | null;
  muestra_objetivo_configurada: number | null;
  n_observado: number | null;

  cobertura_marco_porcentaje: number | null;
  tasa_elegibilidad_porcentaje: number | null;

  alertas: AnalyticsDiagnosticoAlerta[];
};

async function obtenerAnalytics<T>(
  endpoint: string,
  token: string,
): Promise<T> {
  const response = await fetch(`${API_URL}${endpoint}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error("ANALYTICS_ERROR");
  }

  return response.json();
}

export function obtenerAnalyticsCampo(
  investigacionId: string,
  token: string,
): Promise<AnalyticsCampo> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/campo`,
    token,
  );
}

export function obtenerPrecisionMuestral(
  investigacionId: string,
  token: string,
): Promise<AnalyticsPrecisionMuestral> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/precision-muestral`,
    token,
  );
}

export function obtenerDiagnosticoMetodologico(
  investigacionId: string,
  token: string,
): Promise<AnalyticsDiagnosticoMetodologico> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/diagnostico-metodologico`,
    token,
  );
}

export function obtenerAnalyticsOpcionUnica(
  investigacionId: string,
  preguntaId: string,
  token: string,
): Promise<AnalyticsPreguntaOpcionUnica> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/preguntas/${preguntaId}`,
    token,
  );
}

export function obtenerAnalyticsNumerica(
  investigacionId: string,
  preguntaId: string,
  token: string,
): Promise<AnalyticsPreguntaNumerica> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/preguntas/${preguntaId}/numerica`,
    token,
  );
}

export function obtenerAnalyticsAbierta(
  investigacionId: string,
  preguntaId: string,
  token: string,
): Promise<AnalyticsPreguntaAbierta> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/preguntas/${preguntaId}/abierta`,
    token,
  );
}

export function obtenerAnalyticsSiNo(
  investigacionId: string,
  preguntaId: string,
  token: string,
): Promise<AnalyticsPreguntaSiNo> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/preguntas/${preguntaId}/si-no`,
    token,
  );
}

export function obtenerAnalyticsOpcionMultiple(
  investigacionId: string,
  preguntaId: string,
  token: string,
): Promise<AnalyticsPreguntaOpcionMultiple> {
  return obtenerAnalytics(
    `/analytics/investigaciones/${investigacionId}/preguntas/${preguntaId}/opcion-multiple`,
    token,
  );
}