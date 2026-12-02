import { useEffect, useState } from "react";
import {
  consultarNubePalabras,
  type DatosNubePalabras,
  type InformeFlashIndiceExterno,
} from "../../api/busquedaDigital";
import { NubePalabrasFlash } from "./NubePalabrasFlash";

import { InventarioFlash } from "./InventarioFlash";

import { InterpretacionFlashAI } from "./InterpretacionFlashAI";

/** Presentación y cálculos del índice externo. No modifica ni persiste evidencias. */
type Props = {
  informe: InformeFlashIndiceExterno;
  token: string;
  revisionMetricas?: number;
  ejecucionId?: string | null;
};

export function InformeIndiceExterno({
  informe,
  token,
  revisionMetricas = 0,
  ejecucionId = null,
}: Props) {


  const [datosNube, setDatosNube] = useState<DatosNubePalabras | null>(null);
  const [cargandoNube, setCargandoNube] = useState(false);
  const [errorNube, setErrorNube] = useState<string | null>(null);

  type PestanaDashboard =
  | "resumen"
  | "interacciones"
  | "menciones"
  | "sentimiento"
  | "temas"
  | "datos_ai";

const [pestanaActiva, setPestanaActiva] =
  useState<PestanaDashboard>("resumen");

const pestanasDashboard: {
  id: PestanaDashboard;
  etiqueta: string;
}[] = [
  { id: "resumen", etiqueta: "Resumen general" },
  { id: "interacciones", etiqueta: "Interacciones" },
  { id: "menciones", etiqueta: "Menciones" },
  { id: "sentimiento", etiqueta: "Sentimiento" },
  { id: "temas", etiqueta: "Temas y conversación" },
  { id: "datos_ai", etiqueta: "DATOS AI" },
];

  useEffect(() => {
    let vigente = true;
    setDatosNube(null);
    setErrorNube(null);

    if (!informe.inventario_id || !ejecucionId) {
      setCargandoNube(false);
      return;
    }

    setCargandoNube(true);
    void consultarNubePalabras(informe.inventario_id, ejecucionId, token)
      .then((datos) => {
        if (vigente) setDatosNube(datos);
      })
      .catch((error: unknown) => {
        if (vigente) {
          setErrorNube(
            error instanceof Error
              ? error.message
              : "No se pudo cargar la nube de palabras.",
          );
        }
      })
      .finally(() => {
        if (vigente) setCargandoNube(false);
      });

    return () => {
      vigente = false;
    };
  }, [informe.inventario_id, ejecucionId, token]);

  // Corpus estadístico: índice Meta AI + complementarios YouTube seleccionados
  // por la misma regla documental V3 utilizada en InventarioFlash.
  // Se conserva el índice original y se evita duplicar URLs.
  const videosYoutubeSeleccionados =
    (informe?.evidencias_youtube_complementarias ?? []).filter(
      (video) =>
        video.estado_acreditacion_flash === "ACREDITADO_CONTEXTUAL" ||
        video.estado_acreditacion_flash === "ADMITIDO_CONTEXTUAL" ||
        (video.clasificacion_documental === "CANDIDATO_DOCUMENTAL" &&
          video.estado_temporal === "DENTRO_PERIODO"),
    );

  const evidenciasEstadisticas = [
    ...(informe?.evidencias ?? []),
    ...videosYoutubeSeleccionados.map((video) => ({
      ...video,
      plataforma: "YOUTUBE",
    })),
  ].filter((evidencia, indice, todas) =>
    !evidencia.url || todas.findIndex((otra) => otra.url === evidencia.url) === indice,
  );

  const distribucionIndiceExterno = Object.entries(
    evidenciasEstadisticas.reduce<Record<string, number>>((conteos, evidencia) => {
      const etiqueta = (evidencia.plataforma || "SIN CLASIFICAR").trim().toUpperCase() || "SIN CLASIFICAR";
      conteos[etiqueta] = (conteos[etiqueta] ?? 0) + 1;
      return conteos;
    }, {}),
  ).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));

  const totalDistribucionIndiceExterno = evidenciasEstadisticas.length;
  const esReconstruccionOffline =
    informe.consolidacion?.tipo === "RECONSTRUCCION_OFFLINE";
  const conteosOrigen = evidenciasEstadisticas.reduce<Record<string, number>>(
    (conteos, evidencia) => {
      const origen = evidencia.origen_evidencia || "ORIGEN_NO_REGISTRADO";
      conteos[origen] = (conteos[origen] ?? 0) + 1;
      return conteos;
    },
    {},
  );
  const etiquetaOrigen = (origen: string) => ({
    INDICE_META_AI: "Índice Meta AI",
    DESCUBRIMIENTO_DATOS: "Descubrimiento DATOS",
    DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO: "Descubrimiento YouTube complementario",
    DESCUBRIMIENTO_COMPLEMENTARIO: "Descubrimiento complementario",
    ORIGEN_NO_REGISTRADO: "Origen no registrado",
  }[origen] ?? origen);

  type ClaveMetricaIndice = "me_gusta" | "comentarios" | "compartidos" | "visualizaciones";
  type ResumenMetricaIndice = { suma: number; registros: number };
  type ResumenPlataformaIndice = {
    plataforma: string;
    publicaciones: number;
    publicacionesConMetricas: number;
    metricas: Record<ClaveMetricaIndice, ResumenMetricaIndice>;
  };

  const clavesMetricasIndice: ClaveMetricaIndice[] = [
    "me_gusta", "comentarios", "compartidos", "visualizaciones",
  ];

  const resumenMetricasIndice = Object.values(
    evidenciasEstadisticas.reduce<Record<string, ResumenPlataformaIndice>>(
      (acumulado, evidencia) => {
        const plataforma = (evidencia.plataforma || "SIN CLASIFICAR").trim().toUpperCase() || "SIN CLASIFICAR";
        if (!acumulado[plataforma]) {
          acumulado[plataforma] = {
            plataforma,
            publicaciones: 0,
            publicacionesConMetricas: 0,
            metricas: {
              me_gusta: { suma: 0, registros: 0 },
              comentarios: { suma: 0, registros: 0 },
              compartidos: { suma: 0, registros: 0 },
              visualizaciones: { suma: 0, registros: 0 },
            },
          };
        }
        const resumen = acumulado[plataforma];
        resumen.publicaciones++;
        const datos = evidencia.datos;
        if (!datos) return acumulado;

        // REG-04.F.1.C.1 — Conciliación individual Facebook.
        if (import.meta.env.DEV && plataforma === "FACEBOOK") {
          const reacciones =
            (datos as typeof datos & {
              reacciones?: number | null;
            }).reacciones ?? null;

          const meGusta = datos.me_gusta ?? null;
          const seleccionado = reacciones ?? meGusta;

          const valorValido = (valor: unknown): number =>
            typeof valor === "number" &&
            Number.isFinite(valor) &&
            valor >= 0
              ? valor
              : 0;

          console.log(
            "REG-04.F.1.C.1",
            JSON.stringify({
              url: evidencia.url,
              reacciones,
              me_gusta: meGusta,
              seleccionado,
              comentarios: datos.comentarios ?? null,
              compartidos: datos.compartidos ?? null,
              visualizaciones: datos.visualizaciones ?? null,
              interacciones_informe:
                valorValido(seleccionado) +
                valorValido(datos.comentarios) +
                valorValido(datos.compartidos),
              interacciones_alternativas:
                valorValido(meGusta) +
                valorValido(datos.comentarios) +
                valorValido(datos.compartidos),
              recuperado_en: datos.recuperado_en ?? null,
            }),
          );
        }       
        let tieneMetricas = false;
        for (const clave of clavesMetricasIndice) {
          const valor = plataforma === "FACEBOOK" && clave === "me_gusta"
            ? ((datos as typeof datos & { reacciones?: number | null }).reacciones ?? datos.me_gusta)
            : datos[clave];
          if (typeof valor === "number" && Number.isFinite(valor) && valor >= 0) {
            resumen.metricas[clave].suma += valor;
            resumen.metricas[clave].registros++;
            tieneMetricas = true;
          }
        }
        if (tieneMetricas) resumen.publicacionesConMetricas++;
        return acumulado;
      }, {},
    ),
  ).sort((a, b) => b.publicaciones - a.publicaciones || a.plataforma.localeCompare(b.plataforma));

  const formatoMetricaIndice = (valor: number) =>
    valor.toLocaleString("es-AR");

  const totalMetrica = (clave: ClaveMetricaIndice): number | null => {
    const grupos = resumenMetricasIndice.filter(
      (grupo) => grupo.metricas[clave].registros > 0,
    );

    if (grupos.length === 0) return null;

    return grupos.reduce(
      (total, grupo) => total + grupo.metricas[clave].suma,
      0,
    );
  };

  const indicadoresFlash = {
    titulo: informe.marco.consulta,
    periodo: `${informe.marco.periodo.desde} al ${informe.marco.periodo.hasta}`,
    publicaciones: totalDistribucionIndiceExterno,
    publicacionesConMetricas: resumenMetricasIndice.reduce(
      (total, grupo) => total + grupo.publicacionesConMetricas,
      0,
    ),
    reacciones: totalMetrica("me_gusta"),
    comentarios: totalMetrica("comentarios"),
    compartidos: totalMetrica("compartidos"),
    visualizaciones: totalMetrica("visualizaciones"),
  };  

  return (
    <>
      {informe && (
        <section className="dashboard-section">
          <h2>Escucha Digital — Informe Flash</h2>

          <h3 style={{ marginBottom: 8 }}>
            {informe.marco.consulta.split(";")[0].trim()}
          </h3>

          <p style={{ color: "#64748b", fontSize: 13 }}>
            Período original: {informe.marco.periodo.desde}
            {" al "}
            {informe.marco.periodo.hasta}
          </p>

          <div
            style={{
              display: "grid",
              gridTemplateColumns:
                "repeat(auto-fit, minmax(150px, 1fr))",
              gap: 12,
              margin: "20px 0",
            }}
          >
            {[
              {
                etiqueta: "Publicaciones",
                valor: indicadoresFlash.publicaciones,
              },
              {
                etiqueta: "Me gusta / reacciones",
                valor: indicadoresFlash.reacciones,
              },
              {
                etiqueta: "Comentarios registrados",
                valor: indicadoresFlash.comentarios,
              },
              {
                etiqueta: "Compartidos",
                valor: indicadoresFlash.compartidos,
              },
              {
                etiqueta: "Visualizaciones",
                valor: indicadoresFlash.visualizaciones,
              },
              {
                etiqueta: "Publicaciones con métricas",
                valor: indicadoresFlash.publicacionesConMetricas,
              },
            ].map(({ etiqueta, valor }) => (
              <div
                key={etiqueta}
                style={{
                  border: "1px solid #cbd5e1",
                  borderRadius: 10,
                  padding: 16,
                  minWidth: 0,
                }}
              >
                <div
                  style={{
                    fontSize: 12,
                    color: "#64748b",
                    marginBottom: 8,
                  }}
                >
                  {etiqueta}
                </div>

                <strong
                  style={{
                    fontSize: 26,
                    fontWeight: 700,
                  }}
                >
                  {valor === null
                    ? "N/D"
                    : formatoMetricaIndice(valor)}
                </strong>
              </div>
            ))}
          </div>

          <p style={{ fontSize: 12, color: "#64748b" }}>
            Indicadores disponibles del corpus actual.
            Pueden incluir lecturas históricas conservadas.
            No representan audiencia única.
          </p>

          <nav
            aria-label="Secciones del Informe Flash"
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 6,
              borderBottom: "1px solid #cbd5e1",
              margin: "24px 0",
              paddingBottom: 8,
            }}
          >
            {pestanasDashboard.map((pestana) => (
              <button
                key={pestana.id}
                type="button"
                aria-pressed={pestanaActiva === pestana.id}
                onClick={() => setPestanaActiva(pestana.id)}
                style={{
                  padding: "10px 16px",
                  border: "none",
                  borderRadius: 6,
                  cursor: "pointer",
                  fontSize: 13,
                  fontWeight: 600,
                  background:
                    pestanaActiva === pestana.id
                      ? "#2563eb"
                      : "#f1f5f9",
                  color:
                    pestanaActiva === pestana.id
                      ? "#ffffff"
                      : "#334155",
                }}
              >
                {pestana.etiqueta}
              </button>
            ))}
          </nav>
          <div
              hidden={pestanaActiva !== "resumen"}
              style={{ margin: "20px 0 28px" }}
            >
            <h3>Origen de las publicaciones</h3>
            <p>{totalDistribucionIndiceExterno} publicaciones admitidas; desglose por origen de descubrimiento:</p>
            <ul>{Object.entries(conteosOrigen).map(([origen, cantidad]) => (
              <li key={origen}>{etiquetaOrigen(origen)}: {cantidad}</li>
            ))}</ul>
            <h3>Distribución de publicaciones por plataforma</h3>
            <div style={{ display: "grid", gap: 12, maxWidth: 680, marginTop: 18 }}>
              {distribucionIndiceExterno.map(([plataforma, cantidad]) => {
                const porcentaje = totalDistribucionIndiceExterno > 0
                  ? (cantidad / totalDistribucionIndiceExterno) * 100
                  : 0;
                return (
                  <div key={plataforma}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 12, marginBottom: 5 }}>
                      <strong>{plataforma}</strong>
                      <span>{cantidad} registros ({porcentaje.toFixed(1)}%)</span>
                    </div>
                    <div style={{ height: 18, background: "#e5e7eb", borderRadius: 5, overflow: "hidden" }}>
                      <div style={{ width: `${porcentaje}%`, height: "100%", background: "#2563eb", borderRadius: 5 }} />
                    </div>
                  </div>
                );
              })}
            </div>
            <p style={{ marginTop: 12, fontSize: 12, color: "#64748b" }}>
              {esReconstruccionOffline
                ? "La fecha de descubrimiento se conserva separada de la fecha de publicación; una fecha de publicación ausente no se completa por inferencia."
                : "La plataforma identifica dónde se publicó cada evidencia; el origen indica cómo se incorporó al inventario."}
            </p>
          </div>

          <div
            hidden={pestanaActiva !== "interacciones"}
            style={{ margin: "24px 0 30px" }}
          >
            <h3>Métricas recuperadas por plataforma</h3>

            <p>
              {esReconstruccionOffline
                ? "Valores conservados en las evidencias admitidas. Las métricas ausentes permanecen sin valor."
                : "Valores disponibles en las evidencias incorporadas al Informe Flash."}
              Se indican las sumas parciales y la cantidad de
              registros que aportan cada métrica.
            </p>

            <div style={{ overflowX: "auto", marginTop: 16 }}>
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  fontSize: 13,
                }}
              >
                <thead>
                  <tr>
                    <th style={{ textAlign: "left", padding: 10 }}>
                      Métrica
                    </th>
                    {resumenMetricasIndice.map((grupo) => (
                      <th
                        key={grupo.plataforma}
                        style={{ textAlign: "right", padding: 10 }}
                      >
                        {grupo.plataforma}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  <tr>
                    <td style={{ padding: 10 }}>
                      Publicaciones
                    </td>
                    {resumenMetricasIndice.map((grupo) => (
                      <td
                        key={grupo.plataforma}
                        style={{ textAlign: "right", padding: 10 }}
                      >
                        {grupo.publicaciones}
                      </td>
                    ))}
                  </tr>

                  <tr>
                    <td style={{ padding: 10 }}>
                      Publicaciones con métricas disponibles
                    </td>
                    {resumenMetricasIndice.map((grupo) => (
                      <td
                        key={grupo.plataforma}
                        style={{ textAlign: "right", padding: 10 }}
                      >
                        {grupo.publicacionesConMetricas}
                      </td>
                    ))}
                  </tr>

                  {(
                    [
                      ["me_gusta", "Me gusta / reacciones"],
                      ["comentarios", "Comentarios"],
                      ["compartidos", "Compartidos"],
                      ["visualizaciones", "Visualizaciones"],
                    ] as const
                  ).map(([clave, etiqueta]) => (
                    <tr key={clave}>
                      <td
                        style={{
                          padding: 10,
                          borderTop: "1px solid #e5e7eb",
                        }}
                      >
                        {etiqueta}
                      </td>

                      {resumenMetricasIndice.map((grupo) => {
                        const metrica = grupo.metricas[clave];

                        return (
                          <td
                            key={grupo.plataforma}
                            style={{
                              textAlign: "right",
                              padding: 10,
                              borderTop: "1px solid #e5e7eb",
                            }}
                          >
                            {metrica.registros > 0 ? (
                              <>
                                <strong>
                                  {formatoMetricaIndice(
                                    metrica.suma,
                                  )}
                                </strong>
                                <small
                                  style={{
                                    display: "block",
                                    color: "#64748b",
                                  }}
                                >
                                  {metrica.registros} registros
                                </small>
                              </>
                            ) : (
                              "N/D"
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p
              style={{
                fontSize: 12,
                color: "#64748b",
                marginTop: 12,
              }}
            >
              Fuente: datos técnicos recuperados o guardados
              por el coordinador. Las sumas son parciales;
              no representan alcance total ni audiencia única.
              La atribución y trazabilidad se conservan para auditoría.
              Los contadores históricos conservados por fallos de recuperación
              no equivalen a lecturas verificadas en esta ejecución.
            </p>
          </div>

          <div
            hidden={pestanaActiva !== "temas"}
            style={{ margin: "28px 0" }}
          >
            {cargandoNube && (
              <p role="status">Preparando nube de palabras...</p>
            )}
            {errorNube && (
              <p role="alert" style={{ color: "#b42318" }}>
                {errorNube}
              </p>
            )}
            {!ejecucionId && (
              <p>
                La nube de palabras estará disponible al abrir esta
                investigación desde el historial.
              </p>
            )}
            {datosNube && <NubePalabrasFlash datos={datosNube} />}
          </div>
          
          <div hidden={pestanaActiva !== "resumen"}>
          <p>
            <strong>Marco:</strong>{" "}
            {informe.marco.consulta}
          </p>

          <p>
            <strong>Período original del Marco:</strong>{" "}
            {informe.marco.periodo.desde}
            {" al "}
            {informe.marco.periodo.hasta}
          </p>

          {informe.metadata_busqueda?.ventana_efectiva_descubrimiento && (
            <p>
              <strong>Última ventana de búsqueda:</strong>{" "}
              {informe.metadata_busqueda.ventana_efectiva_descubrimiento.desde ?? "No informada"}
              {" al "}
              {informe.metadata_busqueda.ventana_efectiva_descubrimiento.hasta ?? "No informada"}
            </p>
          )}
          </div>
          <div hidden={pestanaActiva !== "menciones"}>
          <InventarioFlash
            inventarioId={informe.inventario_id}
            evidencias={informe.evidencias}
            evidenciasYoutubeComplementarias={
              informe.evidencias_youtube_complementarias ?? []
            }
            token={token}
            revisionMetricas={revisionMetricas}
          />
          </div>
          <div hidden={pestanaActiva !== "sentimiento"}>
            <h3>Análisis de sentimiento</h3>

            <p>
              El análisis de sentimiento estará disponible
              cuando se complete la clasificación de las
              publicaciones y comentarios recuperados.
            </p>

            <p style={{ color: "#64748b", fontSize: 13 }}>
              Todavía no existen resultados de sentimiento
              calculados para mostrar en esta sección.
            </p>
          </div>    
          <div hidden={pestanaActiva !== "datos_ai"}>
          <InterpretacionFlashAI
            inventarioId={informe.inventario_id}
            ejecucionId={ejecucionId}
            token={token}
            indicadores={indicadoresFlash}
            interpretacionDesactualizada={Boolean(
              informe.consolidacion?.interpretacion_datos_ai_reutilizada_sin_actualizar,
            )}
          />
          </div>      
        </section>
      )}
    </>
  );
}
