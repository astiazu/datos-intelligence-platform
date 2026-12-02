import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  ComposedChart,
  Line,
  Legend,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  obtenerAdquisicionesObservacion,
  obtenerPublicacionesObservacion,
  obtenerSnapshotsMetricasPublicacion,
  type AdquisicionObservacionDigital,
  type IndicadorSnapshotMetrica,
  type PublicacionDigitalObservada,
  type SnapshotMetricaPublicacionDigital,
} from "../api/observacionesDigitales";

type Props = {
  observacionId: string;
};

type LecturaIndicador = {
  snapshot: SnapshotMetricaPublicacionDigital;
  nombre: string;
  indicador: IndicadorSnapshotMetrica;
};

const ESTADOS: Record<IndicadorSnapshotMetrica["estado"], string> = {
  OBSERVADO: "Observado",
  HEREDADO: "Heredado",
  AUSENTE: "Ausente",
  RECUPERACION_FALLIDA: "Recuperación fallida",
};

const ESTILOS_ESTADO: Record<IndicadorSnapshotMetrica["estado"], React.CSSProperties> = {
  OBSERVADO: { color: "#166534", background: "#dcfce7" },
  HEREDADO: { color: "#92400e", background: "#fef3c7" },
  AUSENTE: { color: "#475569", background: "#e2e8f0" },
  RECUPERACION_FALLIDA: { color: "#991b1b", background: "#fee2e2" },
};

function fecha(valor: string | null | undefined): string {
  if (!valor) return "No disponible";
  const parsed = new Date(valor);
  return Number.isNaN(parsed.getTime()) ? "Fecha inválida" : parsed.toLocaleString("es-AR");
}

function json(valor: unknown): string {
  if (valor === null || valor === undefined) return "No disponible";
  return JSON.stringify(valor, null, 2);
}

function colorIndicador(nombre: string): string {
  let hash = 0;
  for (const caracter of nombre) hash = (hash * 31 + caracter.charCodeAt(0)) | 0;
  const tonos = ["#2563eb", "#7c3aed", "#0f766e", "#c2410c", "#be123c", "#4f46e5"];
  return tonos[Math.abs(hash) % tonos.length];
}

function Estado({ estado }: { estado: IndicadorSnapshotMetrica["estado"] }) {
  return (
    <span style={{ ...ESTILOS_ESTADO[estado], padding: "3px 8px", borderRadius: 999, fontSize: 12, whiteSpace: "nowrap" }}>
      {ESTADOS[estado]}
    </span>
  );
}

export function SeguimientoLongitudinalObservacion({ observacionId }: Props) {
  const [adquisiciones, setAdquisiciones] = useState<AdquisicionObservacionDigital[]>([]);
  const [publicaciones, setPublicaciones] = useState<PublicacionDigitalObservada[]>([]);
  const [publicacionId, setPublicacionId] = useState("");
  const [snapshots, setSnapshots] = useState<SnapshotMetricaPublicacionDigital[]>([]);
  const [cargandoBase, setCargandoBase] = useState(true);
  const [cargandoSnapshots, setCargandoSnapshots] = useState(false);
  const [errorAdquisiciones, setErrorAdquisiciones] = useState<string | null>(null);
  const [errorPublicaciones, setErrorPublicaciones] = useState<string | null>(null);
  const [errorSnapshots, setErrorSnapshots] = useState<string | null>(null);
  const [indicadorSeleccionado, setIndicadorSeleccionado] = useState("");

  useEffect(() => {
    let activo = true;
    const token = localStorage.getItem("access_token");
    if (!token) {
      setErrorAdquisiciones("No hay una sesión activa.");
      setErrorPublicaciones("No hay una sesión activa.");
      setCargandoBase(false);
      return () => { activo = false; };
    }

    setCargandoBase(true);
    setAdquisiciones([]);
    setPublicaciones([]);
    setPublicacionId("");
    setSnapshots([]);
    setErrorAdquisiciones(null);
    setErrorPublicaciones(null);
    void Promise.allSettled([
      obtenerAdquisicionesObservacion(observacionId, token),
      obtenerPublicacionesObservacion(observacionId, token),
    ]).then(([resultadoAdquisiciones, resultadoPublicaciones]) => {
      if (!activo) return;
      if (resultadoAdquisiciones.status === "fulfilled") {
        setAdquisiciones(resultadoAdquisiciones.value);
      } else {
        setAdquisiciones([]);
        setErrorAdquisiciones(resultadoAdquisiciones.reason instanceof Error
          ? resultadoAdquisiciones.reason.message : "No se pudieron cargar las adquisiciones.");
      }
      if (resultadoPublicaciones.status === "fulfilled") {
        setPublicaciones(resultadoPublicaciones.value);
        setPublicacionId((actual) =>
          resultadoPublicaciones.value.some((item) => item.id === actual)
            ? actual : resultadoPublicaciones.value[0]?.id ?? ""
        );
      } else {
        setPublicaciones([]);
        setPublicacionId("");
        setErrorPublicaciones(resultadoPublicaciones.reason instanceof Error
          ? resultadoPublicaciones.reason.message : "No se pudieron cargar las publicaciones.");
      }
    }).finally(() => {
      if (activo) setCargandoBase(false);
    });
    return () => { activo = false; };
  }, [observacionId]);

  useEffect(() => {
    let activo = true;
    if (!publicacionId) {
      setSnapshots([]);
      setIndicadorSeleccionado("");
      setErrorSnapshots(null);
      setCargandoSnapshots(false);
      return () => { activo = false; };
    }

    const token = localStorage.getItem("access_token");
    if (!token) {
      setErrorSnapshots("No hay una sesión activa.");
      setCargandoSnapshots(false);
      return () => { activo = false; };
    }

    setCargandoSnapshots(true);
    setErrorSnapshots(null);
    setSnapshots([]);
    void obtenerSnapshotsMetricasPublicacion(observacionId, publicacionId, token)
      .then((data) => {
        if (!activo) return;
        setSnapshots(data);
        const nombres = [...new Set(data.flatMap((snapshot) => Object.keys(snapshot.indicadores)))];
        setIndicadorSeleccionado((actual) => nombres.includes(actual) ? actual : nombres[0] ?? "");
      })
      .catch((error: unknown) => {
        if (!activo) return;
        setSnapshots([]);
        setErrorSnapshots(error instanceof Error ? error.message : "No se pudieron cargar los snapshots.");
      })
      .finally(() => { if (activo) setCargandoSnapshots(false); });
    return () => { activo = false; };
  }, [observacionId, publicacionId]);

  const publicacionSeleccionada = publicaciones.find((item) => item.id === publicacionId);
  const lecturas = useMemo<LecturaIndicador[]>(() => snapshots
    .flatMap((snapshot) => Object.entries(snapshot.indicadores || {}).map(([nombre, indicador]) => ({
      snapshot, nombre, indicador,
    })))
    .sort((a, b) => a.snapshot.registrada_en.localeCompare(b.snapshot.registrada_en)
      || a.nombre.localeCompare(b.nombre)), [snapshots]);

  const datosGrafico = useMemo(() => snapshots
    .filter((snapshot) => snapshot.indicadores[indicadorSeleccionado])
    .map((snapshot) => {
      const indicador = snapshot.indicadores[indicadorSeleccionado];
      const valor = typeof indicador.valor === "number" && Number.isFinite(indicador.valor)
        ? indicador.valor : null;
      const instante = new Date(snapshot.registrada_en).getTime();
      return {
        fechaRegistro: instante,
        observado: indicador.estado === "OBSERVADO" ? valor : null,
        heredado: indicador.estado === "HEREDADO" ? valor : null,
      };
    })
    .filter((punto) => Number.isFinite(punto.fechaRegistro)), [snapshots, indicadorSeleccionado]);

  return (
    <section className="dashboard-section" style={{ marginTop: 24 }}>
      <h2>Seguimiento longitudinal</h2>
      <p>
        Historial de publicaciones, adquisiciones y mediciones disponibles para esta Observación.
        Consultar esta sección no crea ni ejecuta cortes.
      </p>

      <div style={{ marginTop: 20 }}>
        <h3>Adquisiciones registradas</h3>
        {cargandoBase ? <p role="status">Cargando adquisiciones…</p> : errorAdquisiciones ? (
          <p role="alert">{errorAdquisiciones}</p>
        ) : adquisiciones.length === 0 ? (
          <p>No hay adquisiciones registradas para esta Observación.</p>
        ) : (
          <div className="dashboard-cards">
            {adquisiciones.map((adquisicion) => (
              <article className="dashboard-card" key={adquisicion.id}>
                <h4>{adquisicion.fuente}</h4>
                <p><strong>Origen:</strong> {adquisicion.origen}</p>
                <p><strong>Estado:</strong> {adquisicion.estado_origen || adquisicion.estado_incorporacion}</p>
                <p><strong>Adquirida:</strong> {fecha(adquisicion.fecha_adquisicion)}</p>
                <p><strong>Registrada:</strong> {fecha(adquisicion.registrada_en)}</p>
                {(adquisicion.periodo_documental_desde || adquisicion.periodo_documental_hasta) && (
                  <p><strong>Período documental:</strong> {adquisicion.periodo_documental_desde || "Sin inicio"}
                    {" — "}{adquisicion.periodo_documental_hasta || "Sin fin"}</p>
                )}
                {adquisicion.referencia_documental && (
                  <p style={{ overflowWrap: "anywhere" }}>
                    <strong>Referencia:</strong> {adquisicion.referencia_documental}
                  </p>
                )}
                {(adquisicion.inventario_externo_id || adquisicion.ejecucion_externa_id) && (
                  <p style={{ overflowWrap: "anywhere" }}>
                    <strong>Origen externo:</strong> {adquisicion.inventario_externo_id || "—"}
                    {" · "}{adquisicion.ejecucion_externa_id || "—"}
                  </p>
                )}
              </article>
            ))}
          </div>
        )}
      </div>

      <div style={{ marginTop: 24 }}>
        <h3>Publicaciones de la Observación</h3>
        {cargandoBase ? <p role="status">Cargando publicaciones…</p> : errorPublicaciones ? (
          <p role="alert">{errorPublicaciones}</p>
        ) : publicaciones.length === 0 ? (
          <p>No hay publicaciones registradas para esta Observación.</p>
        ) : (
          <>
            <label style={{ display: "block", maxWidth: 760 }}>
              <strong>Publicación</strong>
              <select
                value={publicacionId}
                onChange={(event) => setPublicacionId(event.target.value)}
                style={{ display: "block", width: "100%", marginTop: 6, padding: 9 }}
              >
                {publicaciones.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.titulo || item.url_canonica || item.external_id || item.id}
                  </option>
                ))}
              </select>
            </label>
            {publicacionSeleccionada && (
              <article className="dashboard-card" style={{ marginTop: 12 }}>
                <strong>{publicacionSeleccionada.titulo || "Publicación sin título"}</strong>
                <p><strong>Plataforma:</strong> {publicacionSeleccionada.plataforma}</p>
                {publicacionSeleccionada.url_canonica && (
                  <p style={{ overflowWrap: "anywhere" }}>
                    <strong>URL:</strong> {publicacionSeleccionada.url_canonica}
                  </p>
                )}
                {publicacionSeleccionada.external_id && (
                  <p style={{ overflowWrap: "anywhere" }}>
                    <strong>ID externo:</strong> {publicacionSeleccionada.external_id}
                  </p>
                )}
                <p><strong>Primera observación:</strong> {fecha(publicacionSeleccionada.primera_observacion_en)}
                  {" · "}<strong>Última:</strong> {fecha(publicacionSeleccionada.ultima_observacion_en)}</p>
              </article>
            )}
          </>
        )}
      </div>

      {publicacionId && (
        <div style={{ marginTop: 24 }}>
          <h3>Snapshots de métricas</h3>
          {cargandoSnapshots ? <p role="status">Cargando snapshots…</p> : errorSnapshots ? (
            <p role="alert">{errorSnapshots}</p>
          ) : snapshots.length === 0 ? (
            <p>No hay snapshots de métricas para esta publicación.</p>
          ) : (
            <>
              <p role="note" style={{ borderLeft: "4px solid #d97706", padding: 12, background: "#fffbeb" }}>
                Los valores <strong>HEREDADO</strong> conservan una medición original y no representan una lectura nueva.
                Los indicadores numéricos son contadores o valores de su fuente; no equivalen a comentarios recuperados.
                Esta vista no lista el contenido de comentarios.
              </p>

              <label style={{ display: "block", maxWidth: 500, margin: "16px 0" }}>
                <strong>Indicador</strong>
                <select
                  value={indicadorSeleccionado}
                  onChange={(event) => setIndicadorSeleccionado(event.target.value)}
                  style={{ display: "block", width: "100%", marginTop: 6, padding: 9 }}
                >
                  {[...new Set(snapshots.flatMap((snapshot) => Object.keys(snapshot.indicadores)))].map((nombre) => (
                    <option key={nombre} value={nombre}>{nombre}</option>
                  ))}
                </select>
              </label>

              {datosGrafico.length > 0 && (
                <div style={{ width: "100%", height: 300, margin: "12px 0 24px" }}>
                  <p style={{ fontSize: 13, color: "#475569" }}>
                    Eje temporal: fecha de registro del snapshot. La serie observada muestra lecturas nuevas;
                    los puntos heredados muestran valores conservados.
                  </p>
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={datosGrafico} margin={{ top: 8, right: 20, left: 8, bottom: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis
                        dataKey="fechaRegistro"
                        type="number"
                        scale="time"
                        domain={["dataMin", "dataMax"]}
                        tickFormatter={(value: number) => new Date(value).toLocaleDateString("es-AR")}
                      />
                      <YAxis allowDecimals />
                      <Tooltip
                        labelFormatter={(value) => `Registro: ${fecha(new Date(Number(value)).toISOString())}`}
                        formatter={(value, name) => [value ?? "Sin valor", name]}
                      />
                      <Legend />
                      <Line
                        type="linear"
                        dataKey="observado"
                        name="Observado · lectura nueva"
                        stroke={colorIndicador(indicadorSeleccionado)}
                        strokeWidth={2}
                        connectNulls={false}
                        dot={{ r: 4 }}
                      />
                      <Scatter
                        dataKey="heredado"
                        name="Heredado · valor conservado"
                        fill="#d97706"
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              )}

              <h4>Lecturas y estados</h4>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead>
                    <tr>
                      <th style={{ textAlign: "left" }}>Indicador</th>
                      <th>Valor</th>
                      <th>Estado</th>
                      <th>Fecha observada</th>
                      <th>Fecha recuperada</th>
                      <th>Registrado</th>
                      <th>Fuente</th>
                      <th>Procedencia</th>
                    </tr>
                  </thead>
                  <tbody>
                    {lecturas.map(({ snapshot, nombre, indicador }) => (
                      <tr key={`${snapshot.id}:${nombre}`}>
                        <td>{nombre}</td>
                        <td style={{ textAlign: "center" }}>
                          {typeof indicador.valor === "number"
                            ? indicador.valor.toLocaleString("es-AR") : "Sin valor"}
                        </td>
                        <td style={{ textAlign: "center" }}><Estado estado={indicador.estado} /></td>
                        <td>{fecha(indicador.fecha_observada || snapshot.fecha_observada)}</td>
                        <td>{fecha(indicador.fecha_recuperada || snapshot.fecha_recuperada)}</td>
                        <td>{fecha(snapshot.registrada_en)}</td>
                        <td>{indicador.fuente || snapshot.fuente || "No disponible"}</td>
                        <td>
                          <details>
                            <summary>Ver detalle</summary>
                            {indicador.heredado_de && (
                              <p style={{ overflowWrap: "anywhere" }}>
                                <strong>Origen original:</strong> {indicador.heredado_de.snapshot_id}
                                {" · "}{indicador.heredado_de.indicador}
                              </p>
                            )}
                            {indicador.heredado_de_inmediato && (
                              <p style={{ overflowWrap: "anywhere" }}>
                                <strong>Referencia inmediata:</strong> {indicador.heredado_de_inmediato.snapshot_id}
                                {" · "}{indicador.heredado_de_inmediato.indicador}
                              </p>
                            )}
                            <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", fontSize: 12 }}>
                              {json(indicador.procedencia || snapshot.procedencia)}
                            </pre>
                            {snapshot.referencias_documentales?.map((referencia, index) => (
                              <pre key={index} style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", fontSize: 12 }}>
                                {json(referencia)}
                              </pre>
                            ))}
                          </details>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}
