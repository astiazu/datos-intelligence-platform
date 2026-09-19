// frontend\src\api\respuestas.ts

import { API_URL } from "./config";

import type {
  Respuesta,
} from "../types";

export async function obtenerRespuestasPorParticipacion(
  participacionId: string,
  token: string
): Promise<Respuesta[]> {
  const response = await fetch(
    `${API_URL}/respuestas/participacion/${participacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("RESPUESTAS_ERROR");
  }

  return response.json();
}