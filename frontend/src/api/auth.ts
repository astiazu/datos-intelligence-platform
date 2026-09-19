import { API_URL } from "./config";

import type {
  LoginResponse,
  MeResponse,
} from "../types";


export async function login(
  username: string,
  password: string
): Promise<LoginResponse> {
  const formData = new URLSearchParams();

  formData.append("username", username);
  formData.append("password", password);

  const response = await fetch(
    `${API_URL}/auth/login`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: formData,
    }
  );

  if (!response.ok) {
    throw new Error("LOGIN_ERROR");
  }

  return response.json();
}


export async function obtenerUsuario(
  token: string
): Promise<MeResponse> {
  const response = await fetch(
    `${API_URL}/auth/me`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("ME_ERROR");
  }

  return response.json();
}