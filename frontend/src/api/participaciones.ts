// frontend\src\api\participaciones.ts
import { API_URL } from "./config";

import type {
  ParticipacionResumen,
  ParticipacionDetalle,
} from "../types";

export async function obtenerParticipacionesPorCampana(
  campanaId: string,
  token: string
): Promise<ParticipacionResumen[]> {
  const response = await fetch(
    `${API_URL}/participaciones/campana/${campanaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("PARTICIPACIONES_ERROR");
  }

  return response.json();
}

export async function obtenerParticipacion(
  participacionId: string,
  token: string
): Promise<ParticipacionDetalle> {
  const response = await fetch(
    `${API_URL}/participaciones/${participacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("PARTICIPACION_ERROR");
  }

  return response.json();
}