// frontend\src\api\encuestas.ts
import { API_URL } from "./config";

import type {
  EncuestaResumen,
  EncuestaDetalle,
  EncuestaSeccion,
} from "../types";

export async function obtenerEncuestasPorInvestigacion(
  investigacionId: string,
  token: string
): Promise<EncuestaResumen[]> {
  const response = await fetch(
    `${API_URL}/encuestas/investigacion/${investigacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("ENCUESTAS_ERROR");
  }

  return response.json();
}

export async function obtenerEncuesta(
  encuestaId: string,
  token: string
): Promise<EncuestaDetalle> {
  const response = await fetch(
    `${API_URL}/encuestas/${encuestaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("ENCUESTA_ERROR");
  }

  return response.json();
}

export async function obtenerSeccionesEncuesta(
  encuestaId: string,
  token: string
): Promise<EncuestaSeccion[]> {
  const response = await fetch(
    `${API_URL}/encuestas/${encuestaId}/secciones`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("SECCIONES_ENCUESTA_ERROR");
  }

  return response.json();
}

// == CREAR SECCIÓN DE ENCUESTA ==

export type CrearSeccionEncuestaData = {
  titulo: string;
  descripcion?: string | null;
  orden: number;
};

export async function crearSeccionEncuesta(
  encuestaId: string,
  data: CrearSeccionEncuestaData,
  token: string
): Promise<EncuestaSeccion> {
  const response = await fetch(
    `${API_URL}/encuestas/${encuestaId}/secciones`,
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
    throw new Error("CREAR_SECCION_ENCUESTA_ERROR");
  }

  return response.json();
}

// == EDITAR SECCIÓN DE ENCUESTA ==

export type EditarSeccionEncuestaData = {
  titulo?: string;
  descripcion?: string | null;
  orden?: number;
  activo?: boolean;
};

export async function editarSeccionEncuesta(
  encuestaId: string,
  seccionId: string,
  data: EditarSeccionEncuestaData,
  token: string
): Promise<EncuestaSeccion> {
  const response = await fetch(
    `${API_URL}/encuestas/${encuestaId}/secciones/${seccionId}`,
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
    throw new Error("EDITAR_SECCION_ENCUESTA_ERROR");
  }

  return response.json();
}