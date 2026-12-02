
import type {
  MetricasDigitales,
  RespuestaBusquedaDigital,
} from "../../api/busquedaDigital";

export type LecturaFlash = {
  item: RespuestaItem;
  m: MetricasDigitales;
};

type RespuestaItem = RespuestaBusquedaDigital["resultados"][number];

export type ConteoMetrica = {
  total: number;
  cantidad: number;
};

export type CampoMetrica =
  | "me_gusta"
  | "comentarios"
  | "compartidos"
  | "visualizaciones";

export function contarMetrica(
  lecturas: LecturaFlash[],
  campo: CampoMetrica,
): ConteoMetrica {
  const disponibles = lecturas
    .map(({ m }) => m[campo])
    .filter(
      (valor): valor is number =>
        typeof valor === "number" && Number.isFinite(valor),
    );

  return {
    total: disponibles.reduce((suma, valor) => suma + valor, 0),
    cantidad: disponibles.length,
  };
}

export function obtenerLecturasFlash(
  candidatos: RespuestaBusquedaDigital["resultados"],
  metricasRanking: Record<string, MetricasDigitales>,
): LecturaFlash[] {
  return candidatos.flatMap((item) => {
    const metrica = metricasRanking[item.url];
    return metrica ? [{ item, m: metrica }] : [];
  });
}
