// frontend/src/api/historialIndicesExternos.ts
import { API_URL } from "./config";
import type { InformeFlashIndiceExterno, ResultadoCoordinacionDigital } from "./busquedaDigital";


export type EjecucionIndiceExterno = {
  inventario_id: string;
  ejecucion_id: string;
  guardado_en: string;
  marco: InformeFlashIndiceExterno["marco"];
  total_indice: number;
  total_youtube_complementarios: number;
  total_publicaciones_flash: number;
  consolidacion?: {
    tipo?: string;
    evidencias_originales_meta_ai?: number;
    evidencias_descubiertas_datos?: number;
    evidencias_admitidas_total?: number;
    evidencias_admitidas_historicas_recuperadas?: number;
  } | null;
};


export type InformeArchivadoIndice = {
  inventario_id: string;
  ejecucion_id: string;
  guardado_en: string;
  informe_flash_indice: InformeFlashIndiceExterno;
  coordinacion: ResultadoCoordinacionDigital;
};

async function respuestaAutenticada<T>(url: string, token: string): Promise<T> {
  const respuesta = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
  if (!respuesta.ok) throw new Error(`No se pudo consultar el historial (HTTP ${respuesta.status}).`);
  return respuesta.json() as Promise<T>;
}

export async function listarIndicesExternos(token: string): Promise<EjecucionIndiceExterno[]> {
  const datos = await respuestaAutenticada<{ ejecuciones: EjecucionIndiceExterno[] }>(
    `${API_URL}/busqueda-digital/inventarios-externos/historial`, token,
  );
  return datos.ejecuciones;
}

export function abrirIndiceExterno(
  token: string, inventarioId: string, ejecucionId: string,
): Promise<InformeArchivadoIndice> {
  return respuestaAutenticada<InformeArchivadoIndice>(
    `${API_URL}/busqueda-digital/inventarios-externos/${encodeURIComponent(inventarioId)}/ejecuciones/${encodeURIComponent(ejecucionId)}`,
    token,
  );
}


export async function actualizarIndiceExterno(
  token: string, inventarioId: string, ejecucionId: string,
): Promise<InformeArchivadoIndice> {
  const respuesta = await fetch(
    `${API_URL}/busqueda-digital/inventarios-externos/${encodeURIComponent(inventarioId)}/ejecuciones/${encodeURIComponent(ejecucionId)}/actualizar`,
    { method: "POST", headers: { Authorization: `Bearer ${token}` } },
  );

  if (!respuesta.ok) {
    let detalle = `No se pudo actualizar el informe (HTTP ${respuesta.status}).`;
    try {
      const error = await respuesta.json() as { detail?: string };
      if (typeof error.detail === "string") detalle = error.detail;
    } catch {
      // Conservar el error HTTP.
    }
    throw new Error(detalle);
  }

  return respuesta.json() as Promise<InformeArchivadoIndice>;
}
