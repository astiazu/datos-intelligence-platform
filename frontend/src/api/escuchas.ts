// frontend/src/api/escuchas.ts

import { API_URL } from "./config";

import type {
  Escucha,
  EscuchaResumen,
} from "../types";


export type EscuchaCreate = {
  cliente_id: string;
  proyecto_id?: string | null;
  nombre: string;
  descripcion?: string | null;
  marco_analisis?: string | null;
};

export type EscuchaUpdate = {
  proyecto_id?: string | null;
  nombre?: string;
  descripcion?: string | null;
  marco_analisis?: string | null;
  activo?: boolean;
};

export async function obtenerEscuchasPorCliente(
  clienteId: string,
  token: string
): Promise<EscuchaResumen[]> {
  const response = await fetch(
    `${API_URL}/escuchas/cliente/${clienteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    let detalle =
      "No se pudieron cargar las escuchas del cliente.";

    try {
      const dataError = await response.json();

      if (
        typeof dataError?.detail === "string"
      ) {
        detalle = dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}

export async function obtenerEscuchasPorProyecto(
  proyectoId: string,
  token: string
): Promise<EscuchaResumen[]> {
  const response = await fetch(
    `${API_URL}/escuchas/proyecto/${proyectoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    let detalle =
      "No se pudieron cargar las escuchas.";

    try {
      const dataError = await response.json();

      if (
        typeof dataError?.detail === "string"
      ) {
        detalle = dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}


export async function obtenerEscucha(
  escuchaId: string,
  token: string
): Promise<Escucha> {
  const response = await fetch(
    `${API_URL}/escuchas/${escuchaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    let detalle =
      "No se pudo cargar la escucha.";

    try {
      const dataError = await response.json();

      if (
        typeof dataError?.detail === "string"
      ) {
        detalle = dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}


export async function crearEscucha(
  data: EscuchaCreate,
  token: string
): Promise<Escucha> {
  const response = await fetch(
    `${API_URL}/escuchas`,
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
    let detalle =
      "No se pudo crear la escucha.";

    try {
      const dataError = await response.json();

      if (
        typeof dataError?.detail === "string"
      ) {
        detalle = dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}


export async function actualizarEscucha(
  escuchaId: string,
  data: EscuchaUpdate,
  token: string
): Promise<Escucha> {
  const response = await fetch(
    `${API_URL}/escuchas/${escuchaId}`,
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
    let detalle =
      "No se pudo actualizar la escucha.";

    try {
      const dataError = await response.json();

      if (
        typeof dataError?.detail === "string"
      ) {
        detalle = dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}