// frontend/src/api/investigaciones.ts
import { API_URL } from "./config";

import type {
  InvestigacionResumen,
  InvestigacionDetalle,
} from "../types";

export type InvestigacionCreate = {
  proyecto_id: string;
  nombre: string;
  descripcion?: string | null;
  codigo?: string | null;
};

export async function obtenerInvestigacionesPorProyecto(
  proyectoId: string,
  token: string
): Promise<InvestigacionResumen[]> {
  const response = await fetch(
    `${API_URL}/investigaciones/proyecto/${proyectoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      "No se pudieron cargar las investigaciones."
    );
  }

  return response.json();
}

export async function obtenerInvestigacion(
  investigacionId: string,
  token: string
): Promise<InvestigacionDetalle> {
  const response = await fetch(
    `${API_URL}/investigaciones/${investigacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      "No se pudo cargar la investigación."
    );
  }

  return response.json();
}

export async function crearInvestigacion(
  data: InvestigacionCreate,
  token: string
): Promise<InvestigacionDetalle> {
  const response = await fetch(
    `${API_URL}/investigaciones`,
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
      "No se pudo crear la investigación.";

    try {
      const dataError =
        await response.json();

      if (
        typeof dataError?.detail ===
        "string"
      ) {
        detalle =
          dataError.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}