// .\frontend\src\api\escuchasContextos.ts

import { API_URL } from "./config";


export type EscuchaContexto = {
  escucha_id: string;
  contexto_id: string;
  notas: string | null;
  creado_en: string;
};


export type EscuchaContextoCreate = {
  escucha_id: string;
  contexto_id: string;
  notas?: string | null;
};


export type EscuchaContextoUpdate = {
  notas?: string | null;
};


async function obtenerDetalleError(
  response: Response,
  fallback: string
): Promise<string> {
  try {
    const data = await response.json();

    if (typeof data?.detail === "string") {
      return data.detail;
    }
  } catch {
    // El backend no devolvió JSON utilizable.
  }

  return fallback;
}


export async function obtenerContextosPorEscucha(
  escuchaId: string,
  token: string
): Promise<EscuchaContexto[]> {
  const response = await fetch(
    `${API_URL}/escuchas-contextos/escucha/${escuchaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudieron obtener las evidencias vinculadas."
      )
    );
  }

  return response.json();
}


export async function vincularContextoAEscucha(
  data: EscuchaContextoCreate,
  token: string
): Promise<EscuchaContexto> {
  const response = await fetch(
    `${API_URL}/escuchas-contextos`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo vincular la evidencia."
      )
    );
  }

  return response.json();
}


export async function actualizarVinculoEscuchaContexto(
  escuchaId: string,
  contextoId: string,
  data: EscuchaContextoUpdate,
  token: string
): Promise<EscuchaContexto> {
  const response = await fetch(
    `${API_URL}/escuchas-contextos/escucha/${escuchaId}/contexto/${contextoId}`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo actualizar el vínculo."
      )
    );
  }

  return response.json();
}


export async function desvincularContextoDeEscucha(
  escuchaId: string,
  contextoId: string,
  token: string
): Promise<void> {
  const response = await fetch(
    `${API_URL}/escuchas-contextos/escucha/${escuchaId}/contexto/${contextoId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      await obtenerDetalleError(
        response,
        "No se pudo desvincular la evidencia."
      )
    );
  }
}