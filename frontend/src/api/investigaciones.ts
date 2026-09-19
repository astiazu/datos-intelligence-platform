// frontend\src\api\investigaciones.ts
import { API_URL } from "./config";
import type { InvestigacionResumen, InvestigacionDetalle } from "../types";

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
    throw new Error("INVESTIGACIONES_ERROR");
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
    throw new Error("INVESTIGACION_ERROR");
  }

  return response.json();
}