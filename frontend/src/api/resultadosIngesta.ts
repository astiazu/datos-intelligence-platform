// frontend/src/api/resultadosIngesta.ts

import { API_URL } from "./config";
import type { ResultadosIngesta } from "../types";


export type EvidenciaSemantica = {
  contenido_id: string;
  relacion: string;
  confianza: number | null;
};


export type HallazgoSemanticoConsolidado = {
  etiqueta: string;
  descripcion?: string | null;

  cantidad_evidencias: number;
  proporcion: number;
  confianza: number | null;

  variantes?: string[];
  descripciones?: string[];
  lotes?: number[];

  evidencias: EvidenciaSemantica[];
};


export type HallazgosSemanticosConsolidados = {
  temas: HallazgoSemanticoConsolidado[];
  entidades: HallazgoSemanticoConsolidado[];
  posturas_expresadas: HallazgoSemanticoConsolidado[];
  tonos_sentimientos: HallazgoSemanticoConsolidado[];
  intenciones_comunicativas: HallazgoSemanticoConsolidado[];
  problemas_necesidades_demandas: HallazgoSemanticoConsolidado[];
  patrones_emergentes: HallazgoSemanticoConsolidado[];
};


export type ResultadoSemanticoConsolidado = {
  ingesta_id: string;
  fecha_captura: string | null;
  total_contenidos: number;
  total_lotes: number;
  metodo_consolidacion: string;
  hallazgos: HallazgosSemanticosConsolidados;
};


export type ResultadoSemanticoPersistido = {
  id: string;
  ingesta_id: string;

  contrato_version: string;

  backend_nombre: string;
  backend_version: string | null;
  modelo: string | null;

  estado: "ANALIZADO" | "PARCIAL" | "FALLIDO" | string;

  total_contenidos: number;
  total_lotes: number;

  metodo_consolidacion: string | null;

  resultado: ResultadoSemanticoConsolidado | null;

  metadata_analisis: Record<string, unknown> | null;

  error: string | null;

  creado_en: string;
  actualizado_en?: string | null;
};


export async function obtenerResultadosIngesta(
  ingestaId: string,
  token: string,
): Promise<ResultadosIngesta> {
  const response = await fetch(
    `${API_URL}/resultados-ingesta/${ingestaId}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  if (!response.ok) {
    let detail =
      "No se pudieron obtener los resultados de la ingesta.";

    try {
      const error = await response.json();

      if (typeof error?.detail === "string") {
        detail = error.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detail);
  }

  return response.json() as Promise<ResultadosIngesta>;
}


export async function obtenerResultadoSemantico(
  ingestaId: string,
  token: string,
): Promise<ResultadoSemanticoPersistido | null> {
  const response = await fetch(
    `${API_URL}/resultados-ingesta/${ingestaId}/semantico`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  /*
   * 404 no es un error de pantalla.
   *
   * Significa que la ingesta existe pero todavía
   * no posee un análisis semántico persistido.
   */
  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    let detail =
      "No se pudo obtener el análisis semántico.";

    try {
      const error = await response.json();

      if (typeof error?.detail === "string") {
        detail = error.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detail);
  }

  return response.json() as Promise<ResultadoSemanticoPersistido>;
}


export async function analizarResultadoSemantico(
  ingestaId: string,
  token: string,
): Promise<ResultadoSemanticoPersistido> {
  const response = await fetch(
    `${API_URL}/resultados-ingesta/${ingestaId}/semantico/analizar`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  if (!response.ok) {
    let detail =
      "No se pudo completar el análisis semántico.";

    try {
      const error = await response.json();

      if (typeof error?.detail === "string") {
        detail = error.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detail);
  }

  return response.json() as Promise<ResultadoSemanticoPersistido>;
}

// ============================================================
// PRESENTACIÓN CONTEXTUAL
// ============================================================

export type OpcionResultadoContextual = {
  etiqueta: string;
  cantidad: number;
  proporcion: number;
  contenido_ids: string[];
};

export type ResultadoContextualPresentacion = {
  estructura: string;
  foco: string | null;

  total_elegibles: number;
  total_clasificable: number;

  opciones: OpcionResultadoContextual[];

  responde_no_clasificable: string[];
  no_responde: string[];

  cantidad_responde_no_clasificable: number;
  cantidad_no_responde: number;

  cobertura_completa: boolean;
  cobertura_ids_completa: boolean;
  estados_disjuntos: boolean;
  procesamiento_lotes_completo: boolean;
};

// ============================================================
// PLAN DE INFORME CONTEXTUAL
// ============================================================

export type TipoInformeContextual =
  | "DISTRIBUCION_CATEGORICA"
  | "OPINION_ABIERTA"
  | "ESCALA_NUMERICA"
  | "EXPERIENCIA_ABIERTA"
  | "EXPLORATORIO"
  | "HIBRIDO";

export type ComponentePlanInforme = {
  tipo: string;
  prioridad: number;
};

export type MetricasPlanInforme = {
  mostrar_cantidades: boolean;
  mostrar_proporciones: boolean;
  proporciones_protagonistas: boolean;
  base_proporcion: string | null;
};

export type TrazabilidadPlanInforme = {
  mostrar_evidencias: boolean;
  mostrar_metodologia: boolean;
  mostrar_cobertura: boolean;
};

export type ReglasPlanInforme = {
  marco_orienta_interpretacion: boolean;
  v4_permanece_independiente: boolean;
  no_recalcular_resultado_contextual: boolean;
  no_inventar_categorias: boolean;
};

export type PlanInformeContextual = {
  version: string;

  tipo_principal: TipoInformeContextual;
  tipos_secundarios: TipoInformeContextual[];

  estructura_marco: string;

  componentes: ComponentePlanInforme[];

  metricas: MetricasPlanInforme;

  trazabilidad: TrazabilidadPlanInforme;

  reglas: ReglasPlanInforme;
};
// Fin

export type EvidenciaOriginalPresentacion = {
  contenido_id: string;
  autor: string;
  texto: string;
};

export type ConclusionInforme = {
  tema: string;
  conclusion: string;
  cantidad_evidencias: number;
  contenido_ids: string[];
};

export type PresentacionSemantica = {
  ingesta_id: string;
  marco_analisis: string | null;

  resultado_contextual: ResultadoContextualPresentacion;

  plan_informe: PlanInformeContextual;

  sintesis: string;

  conclusiones: ConclusionInforme[];
  lectura_analitica: LecturaAnalitica | null;

  evidencias_originales: Record<string, EvidenciaOriginalPresentacion>;
  temas_principales: unknown[];
  expresiones: unknown[];
  temas_atencion: unknown[];

  metadata?: Record<string, unknown>;
};

export interface ConclusionLecturaAnalitica {
  titulo: string;
  conclusion: string;
  contenido_ids: string[];
}

export interface ArgumentoLecturaAnalitica {
  tema: string;
  posicion: string;
  argumento: string;
  contenido_ids: string[];
}

export interface TensionLecturaAnalitica {
  titulo: string;
  descripcion: string;
  contenido_ids: string[];
}

export interface AdvertenciaLecturaAnalitica {
  titulo: string;
  descripcion: string;
  tipo: string;
  contenido_ids: string[];
}

export interface LecturaAnalitica {
  sintesis_general: string;
  conclusiones: ConclusionLecturaAnalitica[];
  argumentos: ArgumentoLecturaAnalitica[];
  tensiones: TensionLecturaAnalitica[];
  advertencias: AdvertenciaLecturaAnalitica[];
}

export async function obtenerPresentacionSemantica(
  ingestaId: string,
  escuchaId: string,
  token: string,
): Promise<PresentacionSemantica> {
  const response = await fetch(
    `${API_URL}/resultados-ingesta/${ingestaId}/semantico/presentacion?escucha_id=${encodeURIComponent(escuchaId)}`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );

  if (!response.ok) {
    let detail =
      "No se pudo generar la presentación semántica.";

    try {
      const error = await response.json();

      if (typeof error?.detail === "string") {
        detail = error.detail;
      }
    } catch {
      // Conservamos el mensaje genérico.
    }

    throw new Error(detail);
  }

  return response.json() as Promise<PresentacionSemantica>;
}