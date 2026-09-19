import { API_URL } from "./config";
import type { Membresia } from "../types";

export async function obtenerMembresias(
  token: string
): Promise<Membresia[]> {
  const response = await fetch(
    `${API_URL}/membresias/me`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("MEMBRESIAS_ERROR");
  }

  return response.json();
}