// frontend\src\api\registro.ts

import { API_URL } from "./config";
import type {
  MeResponse,
  Membresia,
  Cliente,
} from "../types";

export type RegistroCreate = {
  email: string;
  password: string;
  nombres: string;
  apellido?: string | null;
  cliente_nombre: string;
  cliente_descripcion?: string | null;
};

export type RegistroResponse = {
  usuario: MeResponse;
  cliente: Cliente;
  membresia: Membresia;
  access_token: string;
  token_type: string;
};

export async function registrar(
  data: RegistroCreate
): Promise<RegistroResponse> {
  const response = await fetch(
    `${API_URL}/auth/registro`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    let detalle = "No se pudo completar el registro.";

    try {
      const errorData = await response.json();

      if (typeof errorData?.detail === "string") {
        detalle = errorData.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}