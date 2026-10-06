// frontend\src\api\proyectos.ts
 
import { API_URL } from "./config";
import type { Proyecto } from "../types";

export type ProyectoCreate = {
  cliente_id: string;
  nombre: string;
  descripcion?: string | null;
};

export type ProyectoUpdate = {
  nombre?: string | null;
  descripcion?: string | null;
  marco_analisis?: string | null;  
};

export async function obtenerProyectosPorCliente(
  clienteId: string,
  token: string
): Promise<Proyecto[]> {
  const response = await fetch(
    `${API_URL}/proyectos/cliente/${clienteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      "No se pudieron cargar los proyectos."
    );
  }

  return response.json();
}

export async function obtenerProyecto(
  proyectoId: string,
  token: string
): Promise<Proyecto> {
  const response = await fetch(
    `${API_URL}/proyectos/${proyectoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      "No se pudo cargar el proyecto."
    );
  }

  return response.json();
}

export async function crearProyecto(
  data: ProyectoCreate,
  token: string
): Promise<Proyecto> {
  const response = await fetch(
    `${API_URL}/proyectos`,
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
      "No se pudo crear el proyecto.";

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

export async function actualizarProyecto(
  proyectoId: string,
  data: ProyectoUpdate,
  token: string
): Promise<Proyecto> {
  const response = await fetch(
    `${API_URL}/proyectos/${proyectoId}`,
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
      "No se pudo actualizar el proyecto.";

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