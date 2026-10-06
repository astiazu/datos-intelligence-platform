// frontend\src\api\ingestas.ts
import { API_URL } from "./config";
import type { Ingesta } from "../types";


export type ResultadoImportacionPdf = {
  ingesta_id: string;
  registros_recibidos: number;
  actores_creados: number;
  actores_reutilizados: number;
  contenidos_creados: number;
  contenidos_omitidos: number;
  advertencias: unknown[];
  errores: unknown[];
  metadata: Record<string, unknown> | null;
};

export type IngestaCreate = {
  contexto_id: string;
  metodo: string;
  fecha_captura: string;

  archivo_nombre?: string | null;
  archivo_hash?: string | null;
  archivo_referencia?: string | null;

  parser?: string | null;
  parser_version?: string | null;

  estado?: string;

  extraccion_archivo?: string | null;
  completitud_fuente?: string | null;

  cantidad_registros?: number | null;

  metadata_ingesta?: Record<string, unknown> | null;
};

export type IngestaUpdate = {
  metodo?: string | null;
  fecha_captura?: string | null;

  archivo_nombre?: string | null;
  archivo_hash?: string | null;
  archivo_referencia?: string | null;

  parser?: string | null;
  parser_version?: string | null;

  estado?: string | null;

  extraccion_archivo?: string | null;
  completitud_fuente?: string | null;

  cantidad_registros?: number | null;

  metadata_ingesta?: Record<string, unknown> | null;
};

export async function obtenerIngestasPorContexto(
  contextoId: string,
  token: string
): Promise<Ingesta[]> {
  const response = await fetch(
    `${API_URL}/ingestas/contexto/${contextoId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("INGESTAS_CONTEXTO_ERROR");
  }

  return response.json();
}

export async function obtenerIngesta(
  ingestaId: string,
  token: string
): Promise<Ingesta> {
  const response = await fetch(
    `${API_URL}/ingestas/${ingestaId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("INGESTA_ERROR");
  }

  return response.json();
}

export async function crearIngesta(
  data: IngestaCreate,
  token: string
): Promise<Ingesta> {
  const response = await fetch(
    `${API_URL}/ingestas`,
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
    throw new Error("INGESTA_CREATE_ERROR");
  }

  return response.json();
}

export async function actualizarIngesta(
  ingestaId: string,
  data: IngestaUpdate,
  token: string
): Promise<Ingesta> {
  const response = await fetch(
    `${API_URL}/ingestas/${ingestaId}`,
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
    throw new Error("INGESTA_UPDATE_ERROR");
  }

  return response.json();
}

export async function eliminarIngesta(
  ingestaId: string,
  token: string
): Promise<void> {
  const response = await fetch(
    `${API_URL}/ingestas/${ingestaId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    let detalle = "No se pudo eliminar la ingesta.";

    try {
      const data = await response.json();

      if (typeof data?.detail === "string") {
        detalle = data.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }
}

export async function importarPdfEnContexto(
  contextoId: string,
  archivo: File,
  fechaCaptura: string,
  token: string
): Promise<ResultadoImportacionPdf> {
  const formData = new FormData();

  formData.append("archivo", archivo);
  formData.append("fecha_captura", fechaCaptura);

  const response = await fetch(
    `${API_URL}/ingestas/contexto/${contextoId}/importar-pdf`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    }
  );

  if (!response.ok) {
    let detalle = "No se pudo procesar el PDF.";

    try {
      const data = await response.json();

      if (typeof data?.detail === "string") {
        detalle = data.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detalle);
  }

  return response.json();
}