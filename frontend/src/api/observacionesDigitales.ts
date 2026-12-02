// frontend\src\api\observacionesDigitales.ts

import { API_URL } from "./config";


export type ObservacionDigital = {
  id: string;
  proyecto_id: string;
  nombre: string;
  descripcion: string | null;
  marco_observacion: string;
  estado: string;
  creado_en: string;
  actualizado_en: string | null;
};


export type ObservacionDigitalCreate = {
  proyecto_id: string;
  nombre: string;
  descripcion?: string | null;
  marco_observacion: string;
};


export type ObservacionDigitalUpdate = {
  nombre?: string;
  descripcion?: string | null;
  marco_observacion?: string;
};


export type AdquisicionObservacionDigital = {
  id: string;
  observacion_digital_id: string;
  origen: string;
  fuente: string;
  identidad_operacion: string;
  inventario_externo_id: string | null;
  ejecucion_externa_id: string | null;
  periodo_documental_desde: string | null;
  periodo_documental_hasta: string | null;
  fecha_adquisicion: string | null;
  registrada_en: string;
  estado_origen: string | null;
  estado_incorporacion: string;
  referencia_documental: string | null;
  hashes_documentales: Record<string, string> | null;
  version_marco: string | null;
  marco_snapshot: Record<string, unknown> | null;
};


export type PublicacionDigitalObservada = {
  id: string;
  observacion_digital_id: string;
  plataforma: string;
  external_id: string | null;
  url_canonica: string | null;
  autor: string | null;
  cuenta: string | null;
  tipo_publicacion: string | null;
  tipo_aparicion: string;
  titulo: string | null;
  contenido: string | null;
  publicado_en: string | null;
  primera_observacion_en: string;
  ultima_observacion_en: string;
};


export type ReferenciaIndicadorHeredado = {
  snapshot_id: string;
  indicador: string;
};

export type IndicadorSnapshotMetrica = {
  valor: number | null;
  estado: "OBSERVADO" | "HEREDADO" | "AUSENTE" | "RECUPERACION_FALLIDA";
  fuente: string | null;
  fecha_observada: string | null;
  fecha_recuperada: string | null;
  procedencia: Record<string, unknown> | null;
  heredado_de: ReferenciaIndicadorHeredado | null;
  heredado_de_inmediato: ReferenciaIndicadorHeredado | null;
};


export type SnapshotMetricaPublicacionDigital = {
  id: string;
  observacion_digital_id: string;
  publicacion_id: string;
  adquisicion_id: string;
  identidad_lectura: string;
  huella_contenido: string;
  indicadores: Record<string, IndicadorSnapshotMetrica>;
  fecha_observada: string | null;
  fecha_recuperada: string | null;
  registrada_en: string;
  fuente: string | null;
  procedencia: Record<string, unknown> | null;
  referencias_documentales: Array<Record<string, unknown>> | null;
};


export type IdentificadorObservacionDigital = {
  id: string;
  observacion_digital_id: string;
  tipo: string;
  valor: string;
  plataforma: string | null;
  origen: string;
  confianza: number | null;
  verificado: boolean;
  activo: boolean;
  creado_en: string;
};


export type IdentificadorObservacionDigitalCreate = {
  observacion_digital_id: string;
  tipo: string;
  valor: string;
  plataforma?: string | null;
  origen?: string;
  confianza?: number | null;
  verificado?: boolean;
  activo?: boolean;
};


export type IdentificadorObservacionDigitalUpdate = {
  tipo?: string;
  valor?: string;
  plataforma?: string | null;
  origen?: string;
  confianza?: number | null;
  verificado?: boolean;
  activo?: boolean;
};

export interface SugerenciaIdentidadDigital {
  tipo: string;
  valor: string;
  plataforma: string | null;
  origen: string;
  motivo: string;
}

export type EjecucionObservacionDigital = {
  id: string;
  observacion_digital_id: string;
  numero_corte: number;
  fecha_desde: string;
  fecha_hasta: string;
  estado: string;
  marco_snapshot: {
    marco_observacion: string;
  };
  identidad_snapshot: IdentificadorObservacionDigital[];
  iniciada_en: string | null;
  finalizada_en: string | null;
  creado_en: string;
};


async function obtenerDetalleError(
  response: Response,
  mensajeGenerico: string
): Promise<string> {
  try {
    const dataError = await response.json();

    if (typeof dataError?.detail === "string") {
      return dataError.detail;
    }
  } catch {
    // Conservamos el mensaje genérico.
  }

  return mensajeGenerico;
}


export async function obtenerObservacionesPorProyecto(
  proyectoId: string,
  token: string
): Promise<ObservacionDigital[]> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto/proyecto/${proyectoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo cargar las observaciones digitales."
      )
    );
  }

  return response.json();
}


export async function obtenerAdquisicionesObservacion(
  observacionId: string,
  token: string
): Promise<AdquisicionObservacionDigital[]> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto/${observacionId}/adquisiciones`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  if (!response.ok) {
    throw new Error(await obtenerDetalleError(
      response,
      "No se pudieron cargar las adquisiciones de la observación."
    ));
  }
  return response.json();
}


export async function obtenerPublicacionesObservacion(
  observacionId: string,
  token: string
): Promise<PublicacionDigitalObservada[]> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto/${observacionId}/publicaciones`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  if (!response.ok) {
    throw new Error(await obtenerDetalleError(
      response,
      "No se pudieron cargar las publicaciones de la observación."
    ));
  }
  return response.json();
}


export async function obtenerSnapshotsMetricasPublicacion(
  observacionId: string,
  publicacionId: string,
  token: string
): Promise<SnapshotMetricaPublicacionDigital[]> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto/${observacionId}/publicaciones/${publicacionId}/snapshots-metricas`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  if (!response.ok) {
    throw new Error(await obtenerDetalleError(
      response,
      "No se pudieron cargar los snapshots de métricas."
    ));
  }
  return response.json();
}


export async function crearObservacionDigital(
  data: ObservacionDigitalCreate,
  token: string
): Promise<ObservacionDigital> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo crear la observación digital."
      )
    );
  }

  return response.json();
}


export async function actualizarObservacionDigital(
  observacionId: string,
  data: ObservacionDigitalUpdate,
  token: string
): Promise<ObservacionDigital> {
  const response = await fetch(
    `${API_URL}/observaciones-digitales-proyecto/${observacionId}`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo actualizar la observación digital."
      )
    );
  }

  return response.json();
}


export async function obtenerIdentificadoresObservacion(
  observacionId: string,
  token: string
): Promise<IdentificadorObservacionDigital[]> {
  const response = await fetch(
    `${API_URL}/identificadores-observacion-digital/observacion/${observacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo cargar la identidad de búsqueda."
      )
    );
  }

  return response.json();
}


export async function crearIdentificadorObservacion(
  data: IdentificadorObservacionDigitalCreate,
  token: string
): Promise<IdentificadorObservacionDigital> {
  const response = await fetch(
    `${API_URL}/identificadores-observacion-digital`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo agregar el identificador."
      )
    );
  }

  return response.json();
}


export async function actualizarIdentificadorObservacion(
  identificadorId: string,
  data: IdentificadorObservacionDigitalUpdate,
  token: string
): Promise<IdentificadorObservacionDigital> {
  const response = await fetch(
    `${API_URL}/identificadores-observacion-digital/${identificadorId}`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo actualizar el identificador."
      )
    );
  }

  return response.json();
}

export async function obtenerSugerenciasIdentidad(
  observacionDigitalId: string,
  token: string,
): Promise<SugerenciaIdentidadDigital[]> {
  const response = await fetch(
    `${API_URL}/identificadores-observacion-digital/observacion/${observacionDigitalId}/sugerencias`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  if (!response.ok) {
    throw new Error(
    await obtenerDetalleError(
        response,
        "No se pudo obtener las sugerencias de identidad.",
    ),
    );
  }

  return response.json();
}

export async function obtenerEjecucionesObservacion(
  observacionId: string,
  token: string
): Promise<EjecucionObservacionDigital[]> {
  const response = await fetch(
    `${API_URL}/ejecuciones-observacion-digital/observacion/${observacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo cargar los cortes de observación."
      )
    );
  }

  return response.json();
}


export async function crearEjecucionObservacion(
  observacionId: string,
  data: {
    fecha_desde: string;
    fecha_hasta: string;
  },
  token: string
): Promise<EjecucionObservacionDigital> {
  const response = await fetch(
    `${API_URL}/ejecuciones-observacion-digital/observacion/${observacionId}`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo crear el corte de observación."
      )
    );
  }

  return response.json();
}

export async function iniciarEjecucionObservacion(
  ejecucionId: string,
  token: string
): Promise<EjecucionObservacionDigital> {
  const response = await fetch(
    `${API_URL}/ejecuciones-observacion-digital/${ejecucionId}/iniciar`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo iniciar la ejecución de la observación digital."
      )
    );
  }

  return response.json();
}

export type EvidenciaObservacionDigital = {
  evidencia_id: string;
  publicacion_id: string;
  url: string | null;
  titulo: string | null;
  contenido: string | null;
  tipo_aparicion: string | null;
  publicado_en: string | null;
  incorporado_en: string;
  temporalidad: string;
  apta_para_evolucion_temporal: boolean;
};

export type ResultadoEvidenciasObservacion = {
  ejecucion_id: string;
  total_evidencias: number;
  evidencias: EvidenciaObservacionDigital[];
};

export async function obtenerEvidenciasEjecucion(
  ejecucionId: string,
  token: string
): Promise<ResultadoEvidenciasObservacion> {
  const response = await fetch(
    `${API_URL}/ejecuciones-observacion-digital/${ejecucionId}/evidencias`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo consultar las evidencias del corte."
      )
    );
  }

  return response.json();
}


export type IndicadorInteraccionSocial = {
  valor?: number | null;
  estado?: string;
};

export type MetricasInteraccionSocial = {
  tipo?: string;
  plataforma?: string;
  fecha_publicacion?: string | null;
  metricas?: Record<string, IndicadorInteraccionSocial>;
};

export type InformeSocialGuardado = {
  archivo: string;
  informe: unknown;
  metricas_interaccion?: MetricasInteraccionSocial | null;
};

export async function obtenerInformesSociales(
  observacionId: string, token: string
): Promise<InformeSocialGuardado[]> {
  const response = await fetch(
    `${API_URL}/ejecuciones-observacion-digital/observacion/${observacionId}/informes-sociales`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  if (!response.ok) throw new Error(await obtenerDetalleError(response, "No se pudieron consultar los informes sociales."));
  const resultado: { informes: InformeSocialGuardado[] } = await response.json();
  return resultado.informes;
}

export type CapturaSocial = {
  captura_id: string;
  observacion_digital_id: string;
  plataforma?: PlataformaCapturaSocial;
  nombre_original: string;
  estado: string;
  recibida_en: string;

  fecha_publicacion?: string | null;

  extraccion_metricas?: string | null;
  analisis_semantico?: string | null;
  metricas_interaccion?: MetricasInteraccionSocial | null;

  error?: string | null;
  advertencia?: string | null;
  advertencia_metricas?: string | null;

  informe?: unknown;
};

export async function listarCapturasSociales(observacionId: string, token: string): Promise<CapturaSocial[]> {
  const response = await fetch(`${API_URL}/observaciones-digitales-sociales/observacion/${observacionId}/capturas`,
    { headers: { Authorization: `Bearer ${token}` } });
  if (!response.ok) throw new Error(await obtenerDetalleError(response, "No se pudieron consultar las capturas sociales."));
  const data: { capturas: CapturaSocial[] } = await response.json();
  return data.capturas;
}

export type PlataformaCapturaSocial = "FACEBOOK" | "INSTAGRAM";

export async function subirCapturaSocial(
  observacionId: string,
  archivo: File,
  token: string,
  plataforma: PlataformaCapturaSocial = "FACEBOOK"
): Promise<CapturaSocial> {
  const form = new FormData();

  form.append("archivo", archivo);
  form.append("plataforma", plataforma);

  const response = await fetch(
    `${API_URL}/observaciones-digitales-sociales/observacion/${observacionId}/capturas`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: form,
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo incorporar el archivo."
      )
    );
  }

  return response.json();
}


export async function reprocesarCapturaSocial(observacionId: string, capturaId: string, token: string): Promise<CapturaSocial> {
  const response = await fetch(`${API_URL}/observaciones-digitales-sociales/observacion/${observacionId}/capturas/${capturaId}/reprocesar`, {
    method: 'POST', headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error(await obtenerDetalleError(response, 'No se pudo reanudar el procesamiento.'));
  return response.json();
}
