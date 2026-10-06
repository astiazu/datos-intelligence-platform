// frontend\src\api\contextos.ts
import { API_URL } from "./config";
import type { ContextoFuente } from "../types";

export type ContextoFuenteCreate = {
  fuente_id: string;

  tipo: string;

  titulo?: string | null;
  descripcion?: string | null;

  contenido_original?: string | null;

  url_origen?: string | null;
  id_externo?: string | null;

  fecha_origen?: string | null;

  metadata_original?: Record<string, unknown> | null;
};

export type ContextoFuenteUpdate = {
  tipo?: string | null;

  titulo?: string | null;
  descripcion?: string | null;

  contenido_original?: string | null;

  url_origen?: string | null;
  id_externo?: string | null;

  fecha_origen?: string | null;

  metadata_original?: Record<string, unknown> | null;

  activo?: boolean | null;
};

export async function obtenerContextosPorFuente(
  fuenteId: string,
  token: string
): Promise<ContextoFuente[]> {
  const response = await fetch(
    `${API_URL}/contextos-fuente/fuente/${fuenteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CONTEXTOS_FUENTE_ERROR");
  }

  return response.json();
}

export async function obtenerContexto(
  contextoId: string,
  token: string
): Promise<ContextoFuente> {
  const response = await fetch(
    `${API_URL}/contextos-fuente/${contextoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CONTEXTO_FUENTE_ERROR");
  }

  return response.json();
}

export async function crearContexto(
  data: ContextoFuenteCreate,
  token: string
): Promise<ContextoFuente> {
  const response = await fetch(
    `${API_URL}/contextos-fuente`,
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
    throw new Error("CONTEXTO_FUENTE_CREATE_ERROR");
  }

  return response.json();
}

export async function actualizarContexto(
  contextoId: string,
  data: ContextoFuenteUpdate,
  token: string
): Promise<ContextoFuente> {
  const response = await fetch(
    `${API_URL}/contextos-fuente/${contextoId}`,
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
    throw new Error("CONTEXTO_FUENTE_UPDATE_ERROR");
  }

  return response.json();
}