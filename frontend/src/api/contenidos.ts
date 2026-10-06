// frontend\src\api\contenidos.ts
import { API_URL } from "./config";
import type { Contenido } from "../types";

export async function obtenerContenidosPorIngesta(
  ingestaId: string,
  token: string
): Promise<Contenido[]> {
  const response = await fetch(
    `${API_URL}/contenidos/ingesta/${ingestaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CONTENIDOS_INGESTA_ERROR");
  }

  return response.json();
}

export async function obtenerContenido(
  contenidoId: string,
  token: string
): Promise<Contenido> {
  const response = await fetch(
    `${API_URL}/contenidos/${contenidoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CONTENIDO_ERROR");
  }

  return response.json();
}