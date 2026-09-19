import { API_URL } from "./config";
import type { Proyecto } from "../types";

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
    throw new Error("PROYECTOS_ERROR");
  }

  return response.json();
}