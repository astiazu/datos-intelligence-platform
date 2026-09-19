import { API_URL } from "./config";

import type {
  Pregunta,
  PreguntaOpcion,
} from "../types";

export async function obtenerPreguntasPorEncuesta(
  encuestaId: string,
  token: string
): Promise<Pregunta[]> {
  const response = await fetch(
    `${API_URL}/preguntas/encuesta/${encuestaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("PREGUNTAS_ERROR");
  }

  return response.json();
}

export async function obtenerOpcionesPregunta(
  preguntaId: string,
  token: string
): Promise<PreguntaOpcion[]> {
  const response = await fetch(
    `${API_URL}/preguntas/${preguntaId}/opciones`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("OPCIONES_PREGUNTA_ERROR");
  }

  return response.json();
}

// ============================================================
// CREAR PREGUNTA
// ============================================================

export type CrearPreguntaData = {
  seccion_id?: string | null;
  codigo?: string | null;
  texto: string;
  tipo: string;
  orden: number;
  obligatoria?: boolean;
  ayuda?: string | null;
  aleatorizar_opciones?: boolean;
  min_selecciones?: number | null;
  max_selecciones?: number | null;
  valor_min?: number | null;
  valor_max?: number | null;
  configuracion?: Record<string, unknown> | null;
};

export async function crearPregunta(
  encuestaId: string,
  data: CrearPreguntaData,
  token: string
): Promise<Pregunta> {
  const response = await fetch(
    `${API_URL}/preguntas/encuesta/${encuestaId}`,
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
    throw new Error("CREAR_PREGUNTA_ERROR");
  }

  return response.json();
}

// ============================================================
// EDITAR PREGUNTA
// ============================================================

export type EditarPreguntaData = {
  seccion_id?: string | null;
  codigo?: string | null;
  texto?: string;
  tipo?: string;
  orden?: number;
  obligatoria?: boolean;
  ayuda?: string | null;
  aleatorizar_opciones?: boolean;
  min_selecciones?: number | null;
  max_selecciones?: number | null;
  valor_min?: number | null;
  valor_max?: number | null;
  configuracion?: Record<string, unknown> | null;
  activo?: boolean;
};

export async function editarPregunta(
  preguntaId: string,
  data: EditarPreguntaData,
  token: string
): Promise<Pregunta> {
  const response = await fetch(
    `${API_URL}/preguntas/${preguntaId}`,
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
    throw new Error("EDITAR_PREGUNTA_ERROR");
  }

  return response.json();
}

// ============================================================
// CREAR OPCIÓN DE PREGUNTA
// ============================================================

export type CrearPreguntaOpcionData = {
  valor: string;
  texto: string;
  orden: number;
  es_otro?: boolean;
};

export async function crearOpcionPregunta(
  preguntaId: string,
  data: CrearPreguntaOpcionData,
  token: string
): Promise<PreguntaOpcion> {
  const response = await fetch(
    `${API_URL}/preguntas/${preguntaId}/opciones`,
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
      "CREAR_OPCION_PREGUNTA_ERROR"
    );
  }

  return response.json();
}