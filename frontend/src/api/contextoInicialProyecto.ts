// frontend\src\api\contextoInicialProyecto.ts

import { API_URL } from "./config";

export type DimensionContextoInicial = {
  nombre: string;
  estado_conocimiento: string;
  evidencias: string[];
  limites: string[];
};

export type InformeEstructuradoContextoInicial = {
  sintesis: string;
  dimensiones: DimensionContextoInicial[];
  tensiones_contradicciones: string[];
  vacios: string[];
  advertencias: string[];
};

export type ContextoInicialProyecto = {
  id: string;
  proyecto_id: string;
  estado: string;
  objeto_analisis: string;
  ambito: string | null;
  proposito: string | null;
  sintesis: string | null;
  informe_estructurado: InformeEstructuradoContextoInicial | null;
  creado_en: string;
  aprobado_en: string | null;
};

export type FuenteContextoProyecto = {
  id: string;
  contexto_id: string;
  url: string;
  titulo: string | null;
  tipo: string | null;
  publicado_en: string | null;
  consultado_en: string;
  metadatos: Record<string, unknown> | null;
};

export type HallazgoContextoProyecto = {
  id: string;
  contexto_id: string;
  contenido: string;
  categoria: string | null;
  incertidumbre: string | null;
  creado_en: string;
  fuente_ids: string[];
};

async function obtenerDetalleError(
  response: Response,
  mensajePredeterminado: string
): Promise<string> {
  try {
    const dataError = await response.json();

    if (typeof dataError?.detail === "string") {
      return dataError.detail;
    }
  } catch {
    // Conservamos el mensaje predeterminado.
  }

  return mensajePredeterminado;
}

export async function obtenerContextoInicialPorProyecto(
  proyectoId: string,
  token: string
): Promise<ContextoInicialProyecto> {
  const response = await fetch(
    `${API_URL}/contextos-iniciales-proyecto/proyecto/${proyectoId}`,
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
        "No se pudo cargar el contexto inicial del proyecto."
      )
    );
  }

  return response.json();
}

export async function obtenerFuentesContexto(
  contextoId: string,
  token: string
): Promise<FuenteContextoProyecto[]> {
  const response = await fetch(
    `${API_URL}/conocimiento-contexto-proyecto/${contextoId}/fuentes`,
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
        "No se pudieron cargar las fuentes del contexto inicial."
      )
    );
  }

  return response.json();
}

export async function obtenerHallazgosContexto(
  contextoId: string,
  token: string
): Promise<HallazgoContextoProyecto[]> {
  const response = await fetch(
    `${API_URL}/conocimiento-contexto-proyecto/${contextoId}/hallazgos`,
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
        "No se pudieron cargar los hallazgos del contexto inicial."
      )
    );
  }

  return response.json();
}

export async function generarInformeContextoInicial(
  contextoId: string,
  token: string
): Promise<InformeEstructuradoContextoInicial> {
  const response = await fetch(
    `${API_URL}/contextos-iniciales-proyecto/${contextoId}/generar-sintesis`,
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
        "No se pudo generar el informe del contexto inicial."
      )
    );
  }

  return response.json();
}

export async function aprobarContextoInicial(
  contextoId: string,
  token: string
): Promise<ContextoInicialProyecto> {
  const response = await fetch(
    `${API_URL}/contextos-iniciales-proyecto/${contextoId}/aprobar`,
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
        "No se pudo aprobar el contexto inicial."
      )
    );
  }

  return response.json();
}