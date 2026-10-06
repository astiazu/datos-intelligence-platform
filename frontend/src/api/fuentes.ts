import { API_URL } from "./config";
import type { Fuente } from "../types";

export type FuenteCreate = {
  cliente_id: string;

  nombre: string;
  descripcion?: string | null;

  tipo: string;
  canal: string;

  configuracion?: Record<string, unknown> | null;
};

export type FuenteUpdate = {
  nombre?: string | null;
  descripcion?: string | null;

  tipo?: string | null;
  canal?: string | null;

  configuracion?: Record<string, unknown> | null;

  activo?: boolean | null;
};

export async function obtenerFuentesPorCliente(
  clienteId: string,
  token: string
): Promise<Fuente[]> {
  const response = await fetch(
    `${API_URL}/fuentes/cliente/${clienteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("FUENTES_ERROR");
  }

  return response.json();
}

export async function obtenerFuente(
  fuenteId: string,
  token: string
): Promise<Fuente> {
  const response = await fetch(
    `${API_URL}/fuentes/${fuenteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("FUENTE_ERROR");
  }

  return response.json();
}

export async function crearFuente(
  data: FuenteCreate,
  token: string
): Promise<Fuente> {
  const response = await fetch(
    `${API_URL}/fuentes`,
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
    throw new Error("FUENTE_CREATE_ERROR");
  }

  return response.json();
}

export async function actualizarFuente(
  fuenteId: string,
  data: FuenteUpdate,
  token: string
): Promise<Fuente> {
  const response = await fetch(
    `${API_URL}/fuentes/${fuenteId}`,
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
    throw new Error("FUENTE_UPDATE_ERROR");
  }

  return response.json();
}