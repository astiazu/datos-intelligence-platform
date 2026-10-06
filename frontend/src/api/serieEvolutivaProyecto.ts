// frontend\src\api\serieEvolutivaProyecto.ts

export type PuntoSerieEvolutiva = {
  etiqueta: string;

  // Evidencia observada exclusivamente en este corte.
  cantidad_evidencias: number | null;
  total_contenidos: number | null;
  valor_corte: number | null;

  // Estado acumulado del Proyecto hasta este corte.
  cantidad_acumulada: number | null;
  total_acumulado: number | null;

  // Métrica principal de evolución:
  // porcentaje acumulado hasta este corte.
  valor: number | null;
};

export type SerieEvolutiva = {
  clave: string;
  categoria: string;
  nombre: string;
  unidad: string;
  puntos: PuntoSerieEvolutiva[];
};

export type CorteSerieEvolutiva = {
  etiqueta: string;
  tipo: string;
  fecha_referencia: string;
  total_contenidos: number | null;
  es_baseline: boolean;
  medible: boolean;
  contexto: {
    estado?: string | null;
    titulo?: string | null;
    tipo_fuente?: string | null;
    contexto_fuente_id?: string | null;
    ingesta_id?: string | null;
    resultado_semantico_id?: string | null;
  };

};

export type SerieEvolutivaProyecto = {
  proyecto_id: string;
  proyecto_nombre: string;
  unidad: string;
  cortes: CorteSerieEvolutiva[];
  cantidad_series: number;
  series: SerieEvolutiva[];
};

const API_URL =
  import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function obtenerSerieEvolutivaProyecto(
  proyectoId: string,
  token: string
): Promise<SerieEvolutivaProyecto> {
  const response = await fetch(
    `${API_URL}/proyectos/${proyectoId}/serie-evolutiva`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      "No se pudo obtener la evolución del proyecto."
    );
  }

  return response.json();
}

