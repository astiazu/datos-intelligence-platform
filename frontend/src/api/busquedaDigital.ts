// frontend/src/api/busquedaDigital.ts
import { API_URL } from "./config";

export type ResultadoBusquedaDigital = {
  url: string;
  titulo: string | null;
  descripcion: string | null;
  encontrado_ahora?: boolean;
  admitido_analisis?: boolean | null;
  plataforma?: string;
  contenido?: string;
  procedencia_documental?: string;
  publicado_en?: string | null;
  admision_contextual?: { motivo?: string | null; relacion?: string | null };
  auditoria_guardada?: {
    motivo_admision?: string | null;
    conflicto_admision?: boolean;
    motivo_auditoria?: string | null;
    documentacion_complementaria?: {
      origen: string;
      titulo?: string;
      descripcion?: string;
      contenido?: string;
      procedencia_documental?: string;
      publicado_en?: string;
    }[];
    identificador_tecnico_url?: string | null;
    evaluacion_registrada?: {
      estado_nuevo?: string | null;
      entidad?: string | null;
      motivo?: string | null;
      relacion?: string | null;
      territorio?: string | null;
      registrado_en?: string | null;
    } | null;
    acreditacion_documental?: {
      estado: string;
      motivo?: string | null;
      relacion?: string | null;
      territorio?: string | null;
      evaluado_en?: string | null;
      documento_acreditacion?: {
        titulo?: string;
        descripcion?: string;
        contenido?: string;
        procedencia?: string;
      };
    } | null;
    incluida_flash?: boolean | null;
  };
  consulta_origen?: string;
  eje_origen?: string;
  pregunta_origen?: string;
  consultas_origen?: string;
  descubierto_en?: string;
  metodo_descubrimiento?: string;
  fuente_hallazgo?: string;
  pertinencia_preliminar?: {
    estado: string;
    score: number;
    motivo: string;
    relaciones_matcheadas: string[];
    metodo: string;
  };
};

export type TemaCaliente = {
  termino: string;
  frecuencia: number;
};

export type DiagnosticoBusquedaWeb = {
  estado?: string;
  consultas_totales?: number;
  consultas_planificadas?: { consulta: string; eje?: string | null; pregunta?: string | null }[];
  consultas_primera_pagina_completadas?: string[];
  operaciones_pendientes?: { consulta: string; pagina: number }[];
  continuaciones_pendientes?: { consulta: string; pagina: number; estado: string }[];
  solicitudes_realizadas?: number;
};

export type RespuestaBusquedaDigital = {
  metadata_busqueda?: { periodo_original?: { desde: string; hasta: string } };
  diagnostico_web?: DiagnosticoBusquedaWeb;
  consulta: string;
  proveedor: string;
  estado: "CON_RESULTADOS" | "SIN_RESULTADOS";
  total: number;
  resultados: ResultadoBusquedaDigital[];
  temas_calientes?: TemaCaliente[]; // NUEVO
  coordinacion?: ResultadoCoordinacionDigital;
  cobertura_inventario?: { actuales: number; historicos: number; acumulados: number };
};


export async function buscarDigital(
  consulta: string,
  limite: number,
  token: string,
  modo: "consultar" | "continuar" | "actualizar" = "continuar",
  reiniciar = false,
  periodo?: { desde?: string; hasta?: string },
): Promise<RespuestaBusquedaDigital> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/buscar`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        consulta: consulta.trim(),
        limite,
        modo,
        reiniciar,
        ...(periodo ?? {}),
      }),
    },
  );

  if (!response.ok) {
    let detalle = "No se pudo realizar la búsqueda.";

    if (response.status === 503) {
      detalle = "El servicio de búsqueda no está disponible. Intentá nuevamente.";
    } else if (response.status === 401) {
      detalle = "Tu sesión no está autorizada. Volvé a iniciar sesión.";
    } else {
      try {
        const dataError = await response.json();
        if (typeof dataError?.detail === "string") {
          detalle = dataError.detail;
        }
      } catch {
        // Conservamos el mensaje general.
      }
    }

    throw new Error(detalle);
  }

  return response.json();
}


export type MetricasDigitales = {
  plataforma: string;
  autor: string | null;
  publicado_en: string | null;
  me_gusta: number | null;
  reacciones?: number | null;
  me_gusta_aproximado: boolean;
  visualizaciones?: number | null;
  comentarios: number | null;
  comentarios_aproximado?: boolean;
  compartidos?: number | null;
  compartidos_aproximado?: boolean;
  comentarios_visibles?: number;
  respuestas_visibles?: number;
  estado_cobertura?: string;
  recuperado_en: string | null;
  fuente: string;
  origen_datos?: "GUARDADOS" | "NUEVOS";
  guardado_en?: string | null;
};

export async function consultarMetricasDigitales(
  url: string,
  token: string,
  actualizar = false
): Promise<MetricasDigitales> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/metricas`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ url, actualizar }),
    }
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Tu sesión no está autorizada. Volvé a iniciar sesión.");
    }
    throw new Error("No se pudieron actualizar las métricas de la publicación.");
  }

  return response.json();
}

export type EvidenciaCoordinada = {
  url: string;
  plataforma: string;
  estado_recuperacion: string;
  origen_evidencia?: string | null;
  identidad: string;
  faceta: string;
  pertinencia: string;
  atribucion: string;
  datos: MetricasDigitales | null;
  guardado_en?: string | null;
  identificador_tecnico?: string;
  relacion_evaluada?: string;
  fundamento_relacion?: string;
  procedencia_recuperacion?: string;
  error_tipo?: string;
  evaluacion_contextual?: {
    estado: string;
    fundamento: string;
    terminos_objeto: string[];
    terminos_coincidentes: string[];
    ejes_contextuales: { eje_consulta: string; terminos_coincidentes: string[] }[];
    identidad_verificada: boolean;
    advertencia: string;
  };
  consulta_origen?: string;
  fuente_hallazgo?: string;
  titulo_inventario?: string;
  descripcion_inventario?: string;
  verificacion_marco?: { estado?: string; fundamento?: string; facetas?: string };
  admision_informe_flash?: { admitido_preliminarmente?: boolean; estado?: string; motivo?: string };
  estado_flash?: string;
  unidad_id?: string;
  id_registro_externo?: string;
  importacion_externa?: { original?: Record<string, unknown>; procedencia?: unknown; url_recuperable?: boolean };
  verificacion_url?: Record<string, unknown>;
  estado_acreditacion_flash?: string;
  fuentes_evidencia_flash?: Array<{ tipo: string; procedencia?: string; url?: string | null; verificado: boolean }>;
  clasificacion_documental?:
  | "CANDIDATO_DOCUMENTAL"
  | "REVISION";

  estado_temporal?: string | null;
  acreditacion_contextual?: Record<string, unknown> | null;
  descubierto_en?: string | null;
  evaluado_en?: string | null;
};

export type ResultadoCoordinacionDigital = {
  contrato: string;
  consulta: string;
  inventario_total: number;
  por_plataforma: Record<string, number>;
  por_estado: Record<string, number>;
  por_contexto?: Record<string, number>;
  identidades_verificadas?: number;
  metricas_atribuibles?: boolean;
  youtube: { cobertura: Record<string, number>; videos_unicos: number; enlaces_no_video: number; error_tecnico: string | null } | null;
  evidencias: EvidenciaCoordinada[];
  evidencias_informe_flash: EvidenciaCoordinada[];
  evidencias_indice_flash?: EvidenciaCoordinada[];
  evidencias_youtube_complementarias?: EvidenciaCoordinada[];
  metadata_busqueda?: {
    periodo_solicitado?: { desde?: string; hasta?: string };
    ventana_efectiva_descubrimiento?: { desde?: string; hasta?: string };
  };
  conteo_indice_flash?: number;
  evidencias_no_admitidas_flash: EvidenciaCoordinada[];
  conteo_informe_flash: number;  
  advertencia: string;
};


export async function coordinarInventarioDigital(
  consulta: string,
  token: string,
  actualizar = false,
): Promise<ResultadoCoordinacionDigital> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/recuperar-inventario`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        consulta,
        actualizar,
      }),
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Tu sesión no está autorizada. Volvé a iniciar sesión.",
      );
    }
    if (response.status === 404) {
      throw new Error(
        "No se encontró el inventario persistido para coordinar.",
      );
    }
    throw new Error(
      `No se pudo coordinar la recuperación (HTTP ${response.status}).`,
    );
  }

  return response.json();
}


export type ObservacionHistoricaMetricas = MetricasDigitales & {
  guardado_en: string;
};

export type HistorialMetricasDigitales = {
  url: string;
  total_observaciones: number;
  observaciones: ObservacionHistoricaMetricas[];
};

export async function consultarHistoricoMetricasDigitales(
  url: string,
  token: string,
): Promise<HistorialMetricasDigitales> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/metricas/historico`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ url }),
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Tu sesión no está autorizada. Volvé a iniciar sesión.",
      );
    }
    throw new Error(
      `No se pudo consultar el histórico de métricas (HTTP ${response.status}).`,
    );
  }

  return response.json();
}


export type DocumentoEvaluadoExterno = {
  url?: string;
  titulo?: string;
  descripcion?: string;
  contenido?: string;
  procedencias?: string[];
  estado?: string;
};

export type EvidenciaIndiceExterno = EvidenciaCoordinada & {
  documento_evaluado?: DocumentoEvaluadoExterno;
};

export type InformeFlashIndiceExterno = {
  tipo: string;
  inventario_id: string;
  marco: {
    consulta: string;
    periodo: {
      desde: string;
      hasta: string;
    };
  };
  total_indice: number;
  documentos_con_texto: number;
  estados_recuperacion: Record<string, number>;
  estados_cribado: Record<string, number>;
  incidencias: Record<string, unknown>[];
  evidencias: EvidenciaIndiceExterno[];
  evidencias_youtube_complementarias?: EvidenciaCoordinada[];
  diagnostico_youtube_complementario?: Record<string, unknown>;
  metadata_busqueda?: ResultadoCoordinacionDigital["metadata_busqueda"];
  nota: string;
  consolidacion?: {
    tipo?: string;
    evidencias_originales_meta_ai?: number;
    evidencias_descubiertas_datos?: number;
    evidencias_admitidas_total?: number;
    evidencias_admitidas_historicas_recuperadas?: number;
    respuesta_http_original_disponible?: boolean;
    interpretacion_datos_ai_reutilizada_sin_actualizar?: boolean;
  } | null;
};

export type RespuestaIndiceExterno = {
  consulta: string;
  inventario_id: string;
  coordinacion: ResultadoCoordinacionDigital;
  informe_flash_indice: InformeFlashIndiceExterno;
  informe_final?: Record<string, unknown>;
};

export async function importarIndiceExterno(
  archivos: {
    evidencias: File;
    incidencias: File;
    manifiesto: File;
  },
  consultaConfirmada: string,
  token: string,
  actualizar = false,
): Promise<RespuestaIndiceExterno> {
  const formulario = new FormData();

  formulario.append("evidencias", archivos.evidencias);
  formulario.append("incidencias", archivos.incidencias);
  formulario.append("manifiesto", archivos.manifiesto);
  formulario.append(
    "consulta_confirmada",
    consultaConfirmada.trim(),
  );
  formulario.append("actualizar", String(actualizar));

  const respuesta = await fetch(
    `${API_URL}/busqueda-digital/importar-indice-externo`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formulario,
    },
  );

  if (!respuesta.ok) {
    let detalle = `No se pudo procesar el índice externo (HTTP ${respuesta.status}).`;

    if (respuesta.status === 401) {
      detalle =
        "Tu sesión no está autorizada. Volvé a iniciar sesión.";
    } else {
      try {
        const error = await respuesta.json();
        if (typeof error?.detail === "string") {
          detalle = error.detail;
        }
      } catch {
        // Mantener mensaje general.
      }
    }

    throw new Error(detalle);
  }

  const datos: RespuestaIndiceExterno =
    await respuesta.json();

  if (
    !datos.informe_flash_indice ||
    !Array.isArray(datos.informe_flash_indice.evidencias)
  ) {
    throw new Error(
      "El servidor no devolvió el Informe Flash del índice.",
    );
  }

  if (
    datos.informe_flash_indice.evidencias.length !==
    datos.informe_flash_indice.total_indice
  ) {
    throw new Error(
      "El Informe Flash no conserva todas las fichas del índice.",
    );
  }

  return datos;
}

// L4.9 — Evolución longitudinal de métricas (consultas de solo lectura).
export type IndicadorEvolucion =
  | "me_gusta"
  | "comentarios"
  | "compartidos"
  | "visualizaciones";

export type PuntoEvolucion = {
  fecha: string;
  valor: number;
  aproximado: boolean;
  fuente?: string | null;
  guardado_en?: string | null;
  nivel?: string | null;
  cambio?: string | null;
  evidencia?: string | null;
};

export type ResumenIndicadorEvolucion = {
  mediciones: number;
  inicial: number | null;
  final: number | null;
  variacion_absoluta: number | null;
  variacion_porcentual: number | null;
};

export type SeriesEvolucion = Record<IndicadorEvolucion, PuntoEvolucion[]>;
export type ResumenEvolucion = Record<IndicadorEvolucion, ResumenIndicadorEvolucion>;

export type EvolucionMetricasDigitales = {
  url: string;
  plataforma: string;
  clave_cache: string;
  total_snapshots: number;
  series: SeriesEvolucion;
  series_tecnicas: SeriesEvolucion;
  resumen: ResumenEvolucion;
  resumen_tecnico: ResumenEvolucion;
  auditoria: unknown[];
};

export type ObservacionEvolucionInventario = {
  url: string;
  plataforma: string;
  indicador: IndicadorEvolucion;
  valor: number;
  fecha: string;
  tipo_fecha?: string;
  capturado_en?: string | null;
  recuperado_en?: string | null;
  guardado_en?: string | null;
  fuente?: string | null;
  literal?: string | null;
  identidad_metrica?: string | null;
  identidad_verificada?: boolean;
  metricas_atribuibles?: boolean;
  inventario_id?: string;
  ejecucion_id?: string;
  origen?: string;
};

export type EvolucionRedesRespuesta = {
  publicaciones: EvolucionMetricasDigitales[];
  total_publicaciones: number;
  errores: { url: string; motivo: string }[];
  evolucion_inventario?: {
    inventario_id: string;
    ejecuciones_validas: number;
    total_observaciones: number;
    observaciones: ObservacionEvolucionInventario[];
    auditoria: unknown[];
  };
};

export async function consultarEvolucionRedes(
  urls: string[],
  token: string,
  inventarioId?: string | null,
): Promise<EvolucionRedesRespuesta> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/metricas/evolucion-redes`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        urls: [...new Set(urls.map(url => url.trim()).filter(Boolean))],
        ...(inventarioId ? { inventario_id: inventarioId } : {}),
      }),
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Tu sesión no está autorizada. Volvé a iniciar sesión.");
    }
    throw new Error(
      `No se pudo consultar la evolución de redes (HTTP ${response.status}).`,
    );
  }

  return response.json() as Promise<EvolucionRedesRespuesta>;
}

export async function consultarEvolucionMetricasDigitales(
  url: string,
  token: string,
): Promise<EvolucionMetricasDigitales> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/metricas/evolucion`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ url }),
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Tu sesión no está autorizada. Volvé a iniciar sesión.");
    }
    throw new Error(
      `No se pudo consultar la evolución de la publicación (HTTP ${response.status}).`,
    );
  }

  return response.json() as Promise<EvolucionMetricasDigitales>;
}


export type OrigenTerminoNube = {
  frecuencia: number;
  documentos: number;
  urls: string[];
};

export type DatosNubePalabras = {
  entidad: string;
  terminos: Array<{
    termino: string;
    frecuencia: number;
    frecuencia_documental: number;
    publicaciones: OrigenTerminoNube;
    comentarios: OrigenTerminoNube;
  }>;
  cobertura: {
    fichas_consideradas: number;
    publicaciones_analizadas: number;
    publicaciones_sin_texto: number;
    comentarios_analizados: number;
    comentarios_sin_texto: number;
  };
  criterio_tamano: string;
  total_terminos_distintos: number;
};

export async function consultarNubePalabras(
  inventarioId: string,
  ejecucionId: string,
  token: string,
): Promise<DatosNubePalabras> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/nube-palabras`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        inventario_id: inventarioId,
        ejecucion_id: ejecucionId,
      }),
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Tu sesión no está autorizada. Volvé a iniciar sesión.",
      );
    }

    let detalle = `No se pudo consultar la nube de palabras (HTTP ${response.status}).`;

    try {
      const error = await response.json();
      if (typeof error?.detail === "string") {
        detalle = error.detail;
      }
    } catch {
      // Conservar el mensaje HTTP.
    }

    throw new Error(detalle);
  }

  return response.json() as Promise<DatosNubePalabras>;
}


/**
 * DATOS AI — Interpretación cualitativa del Informe Flash.
 * No incluye métricas ni series históricas.
 */

export type ReferenciasInterpretacionFlash = {
  ids_evidencia: string[];
  ids_comentario: string[];
};

export type TemaInterpretacionFlash =
  ReferenciasInterpretacionFlash & {
    tema: string;
    descripcion: string;
  };

export type AfirmacionInterpretacionFlash =
  ReferenciasInterpretacionFlash & {
    afirmacion: string;
  };

export type ContenidoInterpretacionFlash = {
  sintesis_ejecutiva: string;
  temas: TemaInterpretacionFlash[];
  narrativas: AfirmacionInterpretacionFlash[];
  hallazgos: AfirmacionInterpretacionFlash[];
  limitaciones: string[];
};

export type RespuestaInterpretacionFlash = {
  version_interpretacion: number;
  inventario_id: string;
  ejecucion_id: string;
  version_corpus: number;
  huella_corpus_sha256: string;
  proveedor: string;
  modelo: string;
  origen_datos: "GUARDADOS" | "NUEVOS";
  origen_interpretacion?: string;
  generado_en?: string;
  cobertura: Record<string, unknown>;
  interpretacion: ContenidoInterpretacionFlash;
  advertencias: string[];
};

export async function interpretarInformeFlash(
  inventarioId: string,
  ejecucionId: string,
  token: string,
): Promise<RespuestaInterpretacionFlash> {
  const response = await fetch(
    `${API_URL}/busqueda-digital/inventarios-externos/` +
      `${encodeURIComponent(inventarioId)}/ejecuciones/` +
      `${encodeURIComponent(ejecucionId)}/interpretar`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Tu sesión no está autorizada. Volvé a iniciar sesión.",
      );
    }

    let detalle =
      `No se pudo interpretar el Informe Flash (HTTP ${response.status}).`;

    try {
      const error = await response.json();

      if (typeof error?.detail === "string") {
        detalle = error.detail;
      }
    } catch {
      // Conservar el mensaje HTTP.
    }

    throw new Error(detalle);
  }

  const datos: RespuestaInterpretacionFlash =
    await response.json();

  if (
    datos.inventario_id !== inventarioId ||
    datos.ejecucion_id !== ejecucionId ||
    !datos.huella_corpus_sha256 ||
    !datos.interpretacion ||
    !Array.isArray(datos.interpretacion.temas) ||
    !Array.isArray(datos.interpretacion.narrativas) ||
    !Array.isArray(datos.interpretacion.hallazgos)
  ) {
    throw new Error(
      "El servidor devolvió una interpretación incompleta o inconsistente.",
    );
  }

  return datos;
}
