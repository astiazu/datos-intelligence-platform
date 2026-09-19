// frontend\src\api\campanas.ts

import { API_URL } from "./config";

import type {
  CampanaResumen,
  CampanaDetalle,
} from "../types";

export async function obtenerCampanasPorInvestigacion(
  investigacionId: string,
  token: string
): Promise<CampanaResumen[]> {
  const response = await fetch(
    `${API_URL}/campanas/investigacion/${investigacionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CAMPANAS_ERROR");
  }

  return response.json();
}

export async function obtenerCampana(
  campanaId: string,
  token: string
): Promise<CampanaDetalle> {
  const response = await fetch(
    `${API_URL}/campanas/${campanaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CAMPANA_ERROR");
  }

  return response.json();
}