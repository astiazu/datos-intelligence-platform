// frontend/src/api/actoresFuente.ts
import { API_URL } from "./config";
import type { ActorFuente } from "../types";

export async function obtenerActoresPorFuente(
  fuenteId: string,
  token: string
): Promise<ActorFuente[]> {
  const response = await fetch(
    `${API_URL}/actores-fuente/fuente/${fuenteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("ACTORES_FUENTE_ERROR");
  }

  return response.json();
}

export async function obtenerActorFuente(
  actorId: string,
  token: string
): Promise<ActorFuente> {
  const response = await fetch(
    `${API_URL}/actores-fuente/${actorId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("ACTOR_FUENTE_ERROR");
  }

  return response.json();
}