import { API_URL } from "./config";
import type { Cliente } from "../types";

export async function obtenerCliente(
  clienteId: string,
  token: string
): Promise<Cliente> {
  const response = await fetch(
    `${API_URL}/clientes/${clienteId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("CLIENTE_ERROR");
  }

  return response.json();
}