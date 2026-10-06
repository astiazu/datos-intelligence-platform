// frontend\src\components\graficos\GraficoEvolucionProyecto.tsx

import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  obtenerSerieEvolutivaProyecto,
  type SerieEvolutiva,
  type SerieEvolutivaProyecto,
} from "../../api/serieEvolutivaProyecto";

type Props = {
  proyectoId: string;
};

const NOMBRES_CATEGORIAS: Record<string, string> = {
  entidades: "Entidades",
  posturas_expresadas: "Posturas",
  temas: "Temas",
  intenciones_comunicativas: "Intenciones",
  tonos_sentimientos: "Tonos y sentimientos",
  problemas_necesidades_demandas:
    "Problemas, necesidades y demandas",
  patrones_emergentes: "Patrones emergentes",
};

const COLORES = [
  "#2563eb",
  "#dc2626",
  "#16a34a",
  "#9333ea",
  "#ea580c",
  "#0891b2",
  "#be123c",
  "#4f46e5",
  "#65a30d",
  "#a16207",
];

function esSerieRelevante(
  serie: SerieEvolutiva
): boolean {
  const puntosObservados = serie.puntos.filter(
    (punto) =>
      punto.valor_corte !== null &&
      punto.cantidad_evidencias !== null
  );

  if (puntosObservados.length < 2) {
    return false;
  }

  const maxPorcentaje = Math.max(
    ...puntosObservados.map(
      (punto) => punto.valor_corte ?? 0
    )
  );

  const maxCantidad = Math.max(
    ...puntosObservados.map(
      (punto) => punto.cantidad_evidencias ?? 0
    )
  );

  return maxPorcentaje >= 1 || maxCantidad >= 5;
}

function construirDatosGrafico(
  datos: SerieEvolutivaProyecto,
  series: SerieEvolutiva[]
) {
  const filas = datos.cortes.map((corte) => {
    const fila: Record<
      string,
      string | number | null
    > = {
      corte: corte.etiqueta,
    };

    for (const serie of series) {
      const punto = serie.puntos.find(
        (item) =>
          item.etiqueta === corte.etiqueta
      );

      fila[serie.clave] =
        punto?.valor ?? null;
    }

    return fila;
  });

  /*
   * Estado actual no es un nuevo corte T.
   *
   * Es una proyección visual del último estado
   * acumulado disponible del Proyecto.
   */
  const filaEstadoActual: Record<
    string,
    string | number | null
  > = {
    corte: "Actual",
  };

  for (const serie of series) {
    const ultimoPuntoConValor = [
      ...serie.puntos,
    ]
      .reverse()
      .find(
        (punto) =>
          punto.valor !== null
      );

    filaEstadoActual[serie.clave] =
      ultimoPuntoConValor?.valor ?? null;
  }

  filas.push(filaEstadoActual);

  return filas;
}

function formatearFechaActual(): string {
  return new Intl.DateTimeFormat(
    "es-AR",
    {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    }
  ).format(new Date());
}

export function GraficoEvolucionProyecto({
  proyectoId,
}: Props) {
  const [datos, setDatos] =
    useState<SerieEvolutivaProyecto | null>(
      null
    );

  const [categoria, setCategoria] =
    useState("entidades");

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  useEffect(() => {
    const token =
      localStorage.getItem(
        "access_token"
      );

    if (!token) {
      setError(
        "No hay una sesión activa."
      );
      setCargando(false);
      return;
    }

    let activo = true;

    async function cargar() {
      try {
        setCargando(true);
        setError(null);

        const respuesta =
          await obtenerSerieEvolutivaProyecto(
            proyectoId,
            token as string
          );

        if (activo) {
          setDatos(respuesta);
        }
      } catch (err) {
        if (activo) {
          setError(
            err instanceof Error
              ? err.message
              : "No se pudo cargar la evolución."
          );
        }
      } finally {
        if (activo) {
          setCargando(false);
        }
      }
    }

    void cargar();

    return () => {
      activo = false;
    };
  }, [proyectoId]);

  const categoriasDisponibles =
    useMemo(() => {
      if (!datos) {
        return [];
      }

      return Array.from(
        new Set(
          datos.series.map(
            (serie) =>
              serie.categoria
          )
        )
      );
    }, [datos]);

  useEffect(() => {
    if (
      categoriasDisponibles.length >
        0 &&
      !categoriasDisponibles.includes(
        categoria
      )
    ) {
      setCategoria(
        categoriasDisponibles[0]
      );
    }
  }, [
    categoriasDisponibles,
    categoria,
  ]);

  const seriesVisibles =
    useMemo(() => {
      if (!datos) {
        return [];
      }

      return datos.series.filter(
        (serie) =>
          serie.categoria ===
            categoria &&
          esSerieRelevante(serie)
      );
    }, [datos, categoria]);

  const datosGrafico =
    useMemo(() => {
      if (!datos) {
        return [];
      }

      return construirDatosGrafico(
        datos,
        seriesVisibles
      );
    }, [
      datos,
      seriesVisibles,
    ]);

  const fechaActual =
    useMemo(
      () => formatearFechaActual(),
      []
    );

  if (cargando) {
    return (
      <p>
        Cargando evolución...
      </p>
    );
  }

  if (error) {
    return <p>{error}</p>;
  }

  if (
    !datos ||
    datos.cortes.length === 0
  ) {
    return (
      <p>
        Todavía no existen cortes
        comparables para mostrar
        evolución.
      </p>
    );
  }

  return (
    <div
      style={{
        marginTop: "20px",
      }}
    >
      <div
        style={{
          display: "flex",
          gap: "8px",
          flexWrap: "wrap",
          marginBottom: "20px",
        }}
      >
        {categoriasDisponibles.map(
          (item) => (
            <button
              key={item}
              type="button"
              onClick={() =>
                setCategoria(item)
              }
              style={{
                padding: "8px 12px",
                borderRadius: "8px",
                border:
                  item === categoria
                    ? "2px solid currentColor"
                    : "1px solid #ccc",
                fontWeight:
                  item === categoria
                    ? 700
                    : 400,
                cursor: "pointer",
              }}
            >
              {NOMBRES_CATEGORIAS[
                item
              ] ?? item}
            </button>
          )
        )}
      </div>

      {seriesVisibles.length ===
      0 ? (
        <p>
          No hay series con evidencia
          suficiente para mostrar una
          evolución relevante en esta
          categoría.
        </p>
      ) : (
        <>
          <div
            style={{
              width: "100%",
              height: "420px",
            }}
          >
            <ResponsiveContainer
              width="100%"
              height="100%"
            >
              <LineChart
                data={datosGrafico}
                margin={{
                  top: 20,
                  right: 30,
                  left: 10,
                  bottom: 10,
                }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                />

                <XAxis
                  dataKey="corte"
                />

                <YAxis
                  domain={[0, "auto"]}
                  tickFormatter={(
                    valor
                  ) =>
                    `${valor}%`
                  }
                />

                <Tooltip
                  formatter={(
                    valor,
                    nombre,
                    item
                  ) => {
                    const serie =
                      seriesVisibles.find(
                        (serieItem) =>
                          serieItem.clave ===
                          nombre
                      );

                    const etiqueta =
                      String(
                        item?.payload
                          ?.corte ?? ""
                      );

                    if (
                      valor === null ||
                      valor ===
                        undefined
                    ) {
                      return [
                        "No observado",
                        serie?.nombre ??
                          nombre,
                      ];
                    }

                    if (
                      etiqueta ===
                      "Actual"
                    ) {
                      const ultimoPunto =
                        [
                          ...(
                            serie
                              ?.puntos ??
                            []
                          ),
                        ]
                          .reverse()
                          .find(
                            (punto) =>
                              punto.valor !==
                              null
                          );

                      const cantidad =
                        ultimoPunto
                          ?.cantidad_acumulada;

                      const total =
                        ultimoPunto
                          ?.total_acumulado;

                      const detalle =
                        cantidad !==
                          null &&
                        cantidad !==
                          undefined &&
                        total !==
                          null &&
                        total !==
                          undefined
                          ? `${Number(
                              valor
                            ).toFixed(
                              2
                            )}% · ${cantidad}/${total} contenidos acumulados`
                          : `${Number(
                              valor
                            ).toFixed(
                              2
                            )}%`;

                      return [
                        detalle,
                        serie?.nombre ??
                          nombre,
                      ];
                    }

                    const punto =
                      serie?.puntos.find(
                        (puntoItem) =>
                          puntoItem.etiqueta ===
                          etiqueta
                      );

                    const acumulado =
                      punto
                        ?.cantidad_acumulada;

                    const totalAcumulado =
                      punto
                        ?.total_acumulado;

                    const valorCorte =
                      punto?.valor_corte;

                    const cantidadCorte =
                      punto
                        ?.cantidad_evidencias;

                    const totalCorte =
                      punto
                        ?.total_contenidos;

                    let detalle =
                      `Acumulado: ${Number(
                        valor
                      ).toFixed(2)}%`;

                    if (
                      acumulado !==
                        null &&
                      acumulado !==
                        undefined &&
                      totalAcumulado !==
                        null &&
                      totalAcumulado !==
                        undefined
                    ) {
                      detalle +=
                        ` · ${acumulado}/${totalAcumulado}`;
                    }

                    if (
                      valorCorte !==
                        null &&
                      valorCorte !==
                        undefined &&
                      cantidadCorte !==
                        null &&
                      cantidadCorte !==
                        undefined &&
                      totalCorte !==
                        null &&
                      totalCorte !==
                        undefined
                    ) {
                      detalle +=
                        ` | Corte: ${valorCorte.toFixed(
                          2
                        )}% · ${cantidadCorte}/${totalCorte}`;
                    } else {
                      detalle +=
                        " | Corte: sin evidencia observada";
                    }

                    return [
                      detalle,
                      serie?.nombre ??
                        nombre,
                    ];
                  }}
                  labelFormatter={(
                    etiqueta
                  ) =>
                    etiqueta ===
                    "Actual"
                      ? `Estado actual · ${fechaActual}`
                      : etiqueta ===
                        "T0"
                      ? "T0 · Contexto inicial"
                      : `Corte ${etiqueta}`
                  }
                />

                {seriesVisibles.map(
                  (
                    serie,
                    index
                  ) => (
                    <Line
                      key={
                        serie.clave
                      }
                      type="monotone"
                      dataKey={
                        serie.clave
                      }
                      name={
                        serie.clave
                      }
                      stroke={
                        COLORES[
                          index %
                            COLORES.length
                        ]
                      }
                      strokeWidth={
                        2.5
                      }
                      connectNulls={
                        false
                      }
                      dot={{ r: 4 }}
                      activeDot={{
                        r: 6,
                      }}
                    />
                  )
                )}
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "10px 18px",
              marginTop: "16px",
            }}
          >
            {seriesVisibles.map(
              (
                serie,
                index
              ) => (
                <div
                  key={
                    serie.clave
                  }
                  style={{
                    display:
                      "flex",
                    alignItems:
                      "center",
                    gap: "7px",
                    fontSize:
                      "0.85rem",
                  }}
                >
                  <span
                    style={{
                      display:
                        "inline-block",
                      width: "18px",
                      height: "3px",
                      backgroundColor:
                        COLORES[
                          index %
                            COLORES.length
                        ],
                    }}
                  />

                  {serie.nombre}
                </div>
              )
            )}
          </div>
        </>
      )}

      <p
        style={{
          marginTop: "20px",
          fontSize: "0.82rem",
          lineHeight: 1.5,
          opacity: 0.7,
        }}
      >
        La línea representa el estado
        acumulado de la evidencia disponible
        en el Proyecto hasta cada corte.
        Al pasar sobre un punto se distingue
        el valor acumulado del valor observado
        exclusivamente en ese corte. La
        ausencia de evidencia en un corte no
        equivale a 0 % ni elimina evidencia
        previa. “Estado actual” representa la
        última situación acumulada disponible
        a la fecha y no constituye un nuevo
        corte de evidencia. Estos valores
        expresan incidencia dentro de los
        contenidos analizados; no representan
        intención de voto, popularidad,
        aceptación ni tendencia poblacional.
      </p>
    </div>
  );
}