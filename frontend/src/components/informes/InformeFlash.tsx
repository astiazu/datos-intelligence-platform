// frontend\src\components\informes\InformeFlash.tsx

import { useEffect, useRef, useState } from "react";

import type {
  MetricasDigitales,
  HistorialMetricasDigitales,
  RespuestaBusquedaDigital,
  ResultadoCoordinacionDigital,
} from "../../api/busquedaDigital";
import { EvidenciasAdmitidasFlash } from "./EvidenciasAdmitidasFlash";

type Conteo = { total: number; cantidad: number };
type Lectura = {
  item: RespuestaBusquedaDigital["resultados"][number];
  m: MetricasDigitales;
};

export type InformeFlashProps = {
  resultado: RespuestaBusquedaDigital;
  fechaInformeFlash: string | null;
  descubrimientoCompleto: boolean;
  operacionesPendientes: unknown[];
  metricasConsultadas: number;
  lecturasNuevas: number;
  lecturasGuardadas: number;
  primeraLectura: string;
  ultimaLectura: string;
  coordinacion: ResultadoCoordinacionDigital | null;
  coberturaContextual: Record<string, number>;
  metricasTecnicas: number;
  ultimaActualizacionIniciada: boolean;
  avanceActualizacion: { total: number; completadas: number; nuevas: number; fallidas: number };
  consultandoRanking: boolean;
  cantidadConInteracciones: number;
  totalInteracciones: number;
  candidatos: RespuestaBusquedaDigital["resultados"];
  autoresIdentificados: number;
  totalVistas: Conteo;
  publicacionesConVisualizaciones: Lectura[];
  totalVistasAuditado: number;
  duplicadosYoutube: number;
  metricasRanking: Record<string, MetricasDigitales>;
  cobertura: { facebook: number; instagram: number; youtube: number; web: number; x: number };
  publicacionesConVistas: number;
  consultasAutomaticas: number;
  facebookElegibles: number;
  facebookFallidas: number;
  publicacionesConInteracciones: number;
  perfilesCandidatos: RespuestaBusquedaDigital["resultados"];
  emisoresInformados: RespuestaBusquedaDigital["resultados"];
  evidenciasConMetricas: Lectura[];
  totalMeGusta: Conteo;
  totalComentarios: Conteo;
  totalCompartidos: Conteo;
  evidenciasCoordinadas: Map<string, ResultadoCoordinacionDigital["evidencias"][number]>;
  registrosConTexto: RespuestaBusquedaDigital["resultados"];
  erroresMetricas: Record<string, string>;
  resultadosVisibles: RespuestaBusquedaDigital["resultados"];
  fuenteDe: (url: string) => string;
  numero: (n: number) => string;
  historicosMetricas: Record<string, HistorialMetricasDigitales>;
  consultandoHistoricos: boolean;
  errorHistoricos: string | null;
  onCargarHistoricos: () => void;
};

export function InformeFlash({
  resultado,
  fechaInformeFlash,
  descubrimientoCompleto,
  operacionesPendientes,
  metricasConsultadas,
  lecturasNuevas,
  lecturasGuardadas,
  primeraLectura,
  ultimaLectura,
  coordinacion,
  coberturaContextual,
  metricasTecnicas,
  ultimaActualizacionIniciada,
  avanceActualizacion,
  consultandoRanking,
  cantidadConInteracciones,
  totalInteracciones,
  candidatos,
  autoresIdentificados,
  totalVistas,
  publicacionesConVisualizaciones,
  totalVistasAuditado,
  duplicadosYoutube,
  metricasRanking,
  cobertura,
  publicacionesConVistas,
  consultasAutomaticas,
  facebookElegibles,
  facebookFallidas,
  publicacionesConInteracciones,
  perfilesCandidatos,
  emisoresInformados,
  evidenciasConMetricas,
  totalMeGusta,
  totalComentarios,
  totalCompartidos,
  evidenciasCoordinadas,
  registrosConTexto,
  erroresMetricas,
  resultadosVisibles,
  fuenteDe,
  numero,
  historicosMetricas,
  consultandoHistoricos,
  errorHistoricos,
  onCargarHistoricos,
}: InformeFlashProps) {
  const [urlSerie, setUrlSerie] = useState("");
  const [incluirFuentesPdf, setIncluirFuentesPdf] = useState(false);

  // Una solicitud automática por consulta.
  // No modifica métricas ni genera nuevas observaciones.
  const consultaHistoricosSolicitada = useRef<string | null>(null);

  useEffect(() => {
    if (!coordinacion || consultandoHistoricos) return;

    const claveConsulta = resultado.consulta.trim();
    if (!claveConsulta) return;

    // Si ya hay históricos, no necesitamos consultarlos nuevamente.
    if (Object.keys(historicosMetricas).length > 0) return;

    // Evita solicitudes repetidas durante los renders.
    if (consultaHistoricosSolicitada.current === claveConsulta) return;

    consultaHistoricosSolicitada.current = claveConsulta;
    onCargarHistoricos();
  }, [
    coordinacion,
    resultado.consulta,
    consultandoHistoricos,
    historicosMetricas,
    onCargarHistoricos,
  ]);
  
type CampoMetrica =
  | "visualizaciones"
  | "me_gusta"
  | "comentarios"
  | "compartidos";

  const opcionesMetricas: {
    campo: CampoMetrica;
    etiqueta: string;
    color: string;
  }[] = [
    { campo: "visualizaciones", etiqueta: "Visualizaciones", color: "#2563eb" },
    { campo: "me_gusta", etiqueta: "Me gusta / reacciones", color: "#16a34a" },
    { campo: "comentarios", etiqueta: "Comentarios", color: "#ea580c" },
    { campo: "compartidos", etiqueta: "Compartidos", color: "#9333ea" },
  ];

  const [metricasVisibles, setMetricasVisibles] = useState<CampoMetrica[]>([
    "visualizaciones",
    "me_gusta",
    "comentarios",
    "compartidos",
  ]);
    const seriesDisponibles = Object.entries(historicosMetricas).filter(([, historial]) => historial.observaciones?.length > 0);
    const urlActiva = seriesDisponibles.some(([url]) => url === urlSerie) ? urlSerie : (seriesDisponibles[0]?.[0] ?? "");
    const observaciones = (historicosMetricas[urlActiva]?.observaciones ?? []).map((observacion) => ({
      observacion,
      fecha: observacion.recuperado_en ?? observacion.guardado_en,
    })).filter((lectura) => lectura.fecha && Number.isFinite(Date.parse(lectura.fecha)))
      .sort((a, b) => Date.parse(a.fecha) - Date.parse(b.fecha));

  const series = opcionesMetricas
    .filter(({ campo }) => metricasVisibles.includes(campo))
    .map((opcion) => ({
      ...opcion,
      puntos: observaciones
        .filter(({ observacion }) => {
          const valor = observacion[opcion.campo];
          return typeof valor === "number" && Number.isFinite(valor);
        })
        .map(({ observacion, fecha }) => ({
          x: Date.parse(fecha),
          y: observacion[opcion.campo] as number,
          fecha,
        })),
    }));

  const todosLosPuntos = series.flatMap((serie) => serie.puntos);

  const minimoX = todosLosPuntos.length
    ? Math.min(...todosLosPuntos.map((p) => p.x))
    : 0;

  const maximoX = todosLosPuntos.length
    ? Math.max(...todosLosPuntos.map((p) => p.x))
    : 0;

  const maximoY = todosLosPuntos.length
    ? Math.max(...todosLosPuntos.map((p) => p.y), 1)
    : 1;

  const xGrafico = (x: number) =>
    48 + ((x - minimoX) / (maximoX - minimoX || 1)) * 570;

  const yGrafico = (y: number) =>
    210 - (y / maximoY) * 160;

  const hayEvolucion =
    todosLosPuntos.length >= 2 && maximoX > minimoX;



  const [modoTemporalGeneral, setModoTemporalGeneral] = useState<
    "publicacion" | "lectura"
  >("publicacion");

  const [metricasGeneralesVisibles, setMetricasGeneralesVisibles] =
    useState<CampoMetrica[]>([
      "visualizaciones",
      "me_gusta",
      "comentarios",
      "compartidos",
    ]);

  type ObservacionHistorica =
    HistorialMetricasDigitales["observaciones"][number];

  type LecturaGeneral = {
    url: string;
    tiempo: number;
    observacion: ObservacionHistorica;
  };

  const lecturasGenerales: LecturaGeneral[] =
    Object.entries(historicosMetricas)
      .flatMap(([url, historial]) =>
        (historial.observaciones ?? []).flatMap((observacion) => {
          const fecha =
            observacion.recuperado_en ?? observacion.guardado_en;
          const tiempo = Date.parse(fecha ?? "");

          return Number.isFinite(tiempo)
            ? [{ url, tiempo, observacion }]
            : [];
        })
      )
      .sort((a, b) => a.tiempo - b.tiempo);

  // Una sola lectura final por URL.
  const ultimasPorUrl = new Map<string, LecturaGeneral>();

  for (const lectura of lecturasGenerales) {
    ultimasPorUrl.set(lectura.url, lectura);
  }

  const fechaDiaUTC = (tiempo: number) =>
    new Date(tiempo).toISOString().slice(0, 10);

  // La fecha original debe existir y ser válida.
  const publicacionesFechadas = [...ultimasPorUrl.values()]
    .flatMap((lectura) => {
      const publicada = lectura.observacion.publicado_en;
      const tiempo = Date.parse(publicada ?? "");

      return Number.isFinite(tiempo)
        ? [{ ...lectura, tiempoPublicacion: tiempo }]
        : [];
    })
    .sort((a, b) => a.tiempoPublicacion - b.tiempoPublicacion);

  const sinFechaPublicacion =
    ultimasPorUrl.size - publicacionesFechadas.length;

  const fechasPublicacion = [
    ...new Set(
      publicacionesFechadas.map((lectura) =>
        fechaDiaUTC(lectura.tiempoPublicacion)
      )
    ),
  ].sort();

  const fechasLectura = [
    ...new Set(
      lecturasGenerales.map((lectura) =>
        fechaDiaUTC(lectura.tiempo)
      )
    ),
  ].sort();

  const fechasGenerales =
    modoTemporalGeneral === "publicacion"
      ? fechasPublicacion
      : fechasLectura;

  const cortesGenerales = fechasGenerales.map((fecha) => {
    const limite = Date.parse(`${fecha}T23:59:59.999Z`);
    const vigentes = new Map<string, ObservacionHistorica>();

    if (modoTemporalGeneral === "publicacion") {
      // Acumulado de publicaciones por fecha original.
      for (const lectura of publicacionesFechadas) {
        if (lectura.tiempoPublicacion > limite) break;

        vigentes.set(lectura.url, lectura.observacion);
      }
    } else {
      // Última observación conocida por URL hasta el corte.
      for (const lectura of lecturasGenerales) {
        if (lectura.tiempo > limite) break;

        vigentes.set(lectura.url, lectura.observacion);
      }
    }

    const metricas = {} as Record<
      CampoMetrica,
      { total: number; cantidad: number }
    >;

    for (const { campo } of opcionesMetricas) {
      let total = 0;
      let cantidad = 0;

      for (const observacion of vigentes.values()) {
        const valor = observacion[campo];

        if (typeof valor === "number" && Number.isFinite(valor)) {
          total += valor;
          cantidad++;
        }
      }

      metricas[campo] = { total, cantidad };
    }

    return {
      fecha,
      tiempo: Date.parse(`${fecha}T12:00:00Z`),
      publicaciones: vigentes.size,
      metricas,
    };
  });

  const seriesGenerales = opcionesMetricas
    .filter(({ campo }) =>
      metricasGeneralesVisibles.includes(campo)
    )
    .map((opcion) => ({
      ...opcion,
      puntos: cortesGenerales
        .filter((corte) =>
          corte.metricas[opcion.campo].cantidad > 0
        )
        .map((corte) => ({
          x: corte.tiempo,
          y: corte.metricas[opcion.campo].total,
          cantidad: corte.metricas[opcion.campo].cantidad,
          fecha: corte.fecha,
        })),
    }));

  const puntosGenerales = seriesGenerales.flatMap(
    (serie) => serie.puntos
  );
  const origenGeneral =
    modoTemporalGeneral === "publicacion" && fechasGenerales.length
      ? Date.parse(`${fechasGenerales[0]}T12:00:00Z`) - 86400000
      : null;

  const minXGeneral = origenGeneral ??
    (puntosGenerales.length
      ? Math.min(...puntosGenerales.map((p) => p.x))
      : 0);

  const maxXGeneral = puntosGenerales.length
    ? Math.max(...puntosGenerales.map((p) => p.x))
    : 0;

  const maxYGeneral = Math.max(
    1,
    ...puntosGenerales.map((p) => p.y)
  );

  const xGeneral = (x: number) =>
    48 +
    ((x - minXGeneral) / (maxXGeneral - minXGeneral || 1)) *
      570;

  const yGeneral = (y: number) =>
    210 - (y / maxYGeneral) * 160;


  // Universo descubierto: independiente de la admisión EMM.
  const plataformasDescubiertas = ["YOUTUBE", "WEB", "INSTAGRAM", "FACEBOOK", "X"] as const;
  const distribucionDescubrimiento = plataformasDescubiertas.map((plataforma) => ({
    plataforma,
    cantidad: resultado.resultados.filter((item) => fuenteDe(item.url) === plataforma).length,
  }));
  const totalDescubierto = distribucionDescubrimiento.reduce((total, item) => total + item.cantidad, 0);
  const maximoDescubierto = Math.max(1, ...distribucionDescubrimiento.map((item) => item.cantidad));

  return (
<section
              className="informe-flash"
              aria-label="Informe Flash by DatosConsultora"
            >
              <style>{`@media print { .informe-flash .fuentes-opcionales:not(.fuentes-opcionales--imprimir) { display: none !important; } .informe-flash .controles-fuentes { display: none !important; } }`}</style>
              <div className="informe-flash__acciones controles-fuentes">
                <label style={{ marginRight: 16 }}>
                  <input type="checkbox" checked={incluirFuentesPdf} onChange={(event) => setIncluirFuentesPdf(event.target.checked)} />{" "}
                  Incluir fuentes y enlaces detallados en el PDF
                </label>
                <button type="button" onClick={() => window.print()}>
                  Imprimir / Guardar PDF
                </button>
              </div>
              <header className="informe-flash__header">
                <p className="informe-flash__eyebrow">
                  DATOS Intelligence Platform · DatosConsultora
                </p>
                <h2 className="informe-flash__titulo">Informe Flash</h2>
                {!descubrimientoCompleto && (
                  <p role="status" className="informe-flash__advertencia">
                    Informe preliminar de descubrimiento parcial: {operacionesPendientes.length} operaciones pendientes.
                    Los enlaces admitidos tienen pertinencia textual preliminar; no constituyen por sí solos
                    evidencia de identidad verificada, representatividad ni cobertura exhaustiva del Marco.
                  </p>
                )}
                <p className="informe-flash__subtitulo">{resultado.consulta}</p>
                <div className="informe-flash__meta">
                  <span>
                    Informe generado:{" "}
                    {fechaInformeFlash
                      ? new Date(fechaInformeFlash).toLocaleString("es-AR")
                      : "No disponible"}
                  </span>
                  <span>Estado: preliminar · sin análisis semántico</span>
                </div>
                <p className="informe-flash__descripcion">
                  Lecturas disponibles: {numero(metricasConsultadas)} · nuevas: {numero(lecturasNuevas)} ·
                  guardadas: {numero(lecturasGuardadas)} · sin origen informado: {numero(metricasConsultadas - lecturasNuevas - lecturasGuardadas)}.
                  {" "}Fecha más antigua de lectura: {primeraLectura}. Fecha más reciente: {ultimaLectura}.
                  {" "}Las fechas corresponden a cada adquisición, no a la generación del informe.
                </p>
                {coordinacion && <p className="informe-flash__descripcion">Cribado del inventario: {Object.entries(coberturaContextual).map(([estado, cantidad]) => `${estado}: ${numero(cantidad)}`).join(" · ")}. La coincidencia nominal no verifica identidad, faceta ni pertenencia al Marco. Se presentan {numero(metricasTecnicas)} enlaces con datos técnicos sin atribución automática.</p>}
                {ultimaActualizacionIniciada && (
                  <p className="informe-flash__descripcion">
                    Última actualización unificada solicitada: {numero(avanceActualizacion.completadas)} de {numero(avanceActualizacion.total)}
                    {" "}consultas finalizadas · {numero(avanceActualizacion.nuevas)} nuevas adquisiciones ·
                    {" "}{numero(avanceActualizacion.fallidas)} fallidas.
                    {" "}Los datos anteriores se conservan en pantalla si falla una consulta.
                  </p>
                )}
                {consultandoRanking && (
                  <p className="informe-flash__advertencia" role="status">
                    Coordinando métricas del inventario completo: los indicadores pueden
                    actualizarse.
                  </p>
                )}
                <p className="informe-flash__advertencia">Las interacciones de publicaciones propias y de terceros contextualmente pertinentes contribuyen a describir la conversación pública sobre la entidad. Su autoría no se atribuye automáticamente a la entidad investigada.</p>
                <div className="informe-flash__metricas">
                  <div className="informe-flash__metrica">
                    <span className="informe-flash__metrica-label">
                      Interacciones públicas observadas
                    </span>
                    <strong className="informe-flash__metrica-valor">
                      {cantidadConInteracciones ? numero(totalInteracciones) : "N/D"}
                    </strong>
                    <small className="informe-flash__metrica-nota">
                      Suma parcial de {numero(cantidadConInteracciones)} publicaciones con contadores. La inclusión contextual depende del cribado aplicado al conjunto de origen.
                    </small>
                  </div>
                  <div className="informe-flash__metrica">
                    <span className="informe-flash__metrica-label">
                      Referencias acreditadas
                    </span>
                    <strong className="informe-flash__metrica-valor">
                      {numero(candidatos.length)}
                    </strong>
                    <small className="informe-flash__metrica-nota">
                      No equivalen a menciones confirmadas
                    </small>
                  </div>
                  <div className="informe-flash__metrica">
                    <span className="informe-flash__metrica-label">
                      Registros con autor
                    </span>
                    <strong className="informe-flash__metrica-valor">
                      {autoresIdentificados
                        ? numero(autoresIdentificados)
                        : "N/D"}
                    </strong>
                    <small className="informe-flash__metrica-nota">
                      No representan usuarios únicos
                    </small>
                  </div>
                  <div className="informe-flash__metrica">
                    <span className="informe-flash__metrica-label">
                      Visualizaciones públicas observadas
                    </span>
                    <strong className="informe-flash__metrica-valor">
                      {totalVistas.cantidad ? numero(totalVistas.total) : "N/D"}
                    </strong>
                    <small className="informe-flash__metrica-nota">
                      Suma parcial de {numero(totalVistas.cantidad)} publicaciones. No equivale a personas únicas ni acredita autoría.
                    </small>
                  </div>
                </div>

                <details style={{ marginTop: 20 }}>
                  <summary style={{ cursor: "pointer", fontWeight: 700 }}>
                    Ver las {numero(publicacionesConVisualizaciones.length)} publicaciones
                    con visualizaciones recuperadas
                  </summary>

                  <div style={{ marginTop: 16 }}>
                    <p>
                      <strong>Total mostrado:</strong>{" "}
                      {numero(totalVistas.total)}
                      {" · "}
                      <strong>Total recalculado:</strong>{" "}
                      {numero(totalVistasAuditado)}
                    </p>

                    <p>
                      <strong>Comprobación aritmética:</strong>{" "}
                      {totalVistas.total === totalVistasAuditado &&
                      totalVistas.cantidad === publicacionesConVisualizaciones.length
                        ? "COINCIDE"
                        : "REVISAR DIFERENCIA"}
                    </p>

                    <p>
                      <strong>Posibles duplicaciones YouTube por ID:</strong>{" "}
                      {numero(duplicadosYoutube)}
                    </p>

                    <p className="informe-flash__descripcion">
                      El total corresponde a registros con visualizaciones
                      disponibles. No representa audiencia única ni impacto
                      atribuible a la identidad investigada.
                      La comprobación aritmética no garantiza ausencia de
                      duplicaciones ni exactitud de la fuente.
                    </p>

                    <div style={{ overflowX: "auto" }}>
                      <table style={{ width: "100%", borderCollapse: "collapse" }}>
                        <thead>
                          <tr>
                            <th scope="col">N.º</th>
                            <th scope="col">Publicación</th>
                            <th scope="col">Canal</th>
                            <th scope="col">Visualizaciones</th>
                            <th scope="col">Origen</th>
                          </tr>
                        </thead>
                        <tbody>
                          {publicacionesConVisualizaciones.map(({ item, m }, indice) => (
                            <tr key={`${item.url}-${indice}`}>
                              <td>{indice + 1}</td>
                              <td>
                                <a href={item.url} target="_blank" rel="noopener noreferrer">
                                  {item.titulo || item.url}
                                </a>
                                <small style={{ display: "block" }}>
                                  {item.url}
                                </small>
                              </td>
                              <td>{m.autor || "N/D"}</td>
                              <td style={{ textAlign: "right" }}>
                                {numero(m.visualizaciones!)}
                              </td>
                              <td>{m.origen_datos || "N/D"}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <p style={{ marginTop: 12 }}>
                      <strong>Total: {numero(totalVistasAuditado)} visualizaciones</strong>
                      {" · "}
                      {numero(publicacionesConVisualizaciones.length)} registros.
                    </p>
                  </div>
                </details>
              </header>

              <section className="informe-flash__seccion" aria-label="Resumen del descubrimiento">
                <h2>Resumen de la búsqueda digital</h2>
                <p className="informe-flash__descripcion">
                  Se localizaron <strong>{numero(totalDescubierto)} enlaces</strong> en fuentes públicas.
                  De ellos, <strong>{numero(candidatos.length)} referencias</strong> integran el corpus acreditado
                  del informe. El descubrimiento no equivale a acreditación, apoyo ni opinión pública.
                </p>
                <h3>Distribución de enlaces encontrados por plataforma</h3>
                <div className="informe-flash__panel" role="img" aria-label={`Distribución de ${totalDescubierto} enlaces descubiertos por plataforma`}>
                  {distribucionDescubrimiento.map(({ plataforma, cantidad }) => (
                    <div key={plataforma} style={{ display: "grid", gridTemplateColumns: "100px 1fr 65px", alignItems: "center", gap: 12, marginBottom: 12 }}>
                      <span>{plataforma === "WEB" ? "Web" : plataforma === "YOUTUBE" ? "YouTube" : plataforma === "INSTAGRAM" ? "Instagram" : plataforma === "FACEBOOK" ? "Facebook" : "X"}</span>
                      <div style={{ background: "#e2e8f0", height: 18, borderRadius: 4, overflow: "hidden" }}>
                        <div style={{ background: "#2563eb", width: `${cantidad / maximoDescubierto * 100}%`, height: "100%" }} />
                      </div>
                      <strong style={{ textAlign: "right" }}>{numero(cantidad)}</strong>
                    </div>
                  ))}
                  <p><strong>Total: {numero(totalDescubierto)} enlaces descubiertos</strong></p>
                </div>
                <p className="informe-flash__descripcion">El gráfico incluye todos los enlaces del inventario recibido, tanto admitidos como no admitidos. La evaluación contextual se presenta por separado.</p>
              </section>

              <section
                className="informe-flash__seccion"
                aria-label="Evolución temporal general"
              >
                <h2>Evolución temporal general de métricas</h2>

                <p className="informe-flash__descripcion">
                  {modoTemporalGeneral === "publicacion"
                    ? "Acumulado de métricas conocidas, organizado por fecha original de publicación."
                    : "Totales técnicos parciales según las fechas de observación."}
                  No implican autoría de la entidad investigada.
                </p>

                <div className="informe-flash__panel">

                  <div style={{ marginBottom: 16 }}>
                    <label
                      htmlFor="modo-temporal-general"
                      style={{ fontWeight: 600, marginRight: 12 }}
                    >
                      Organizar evolución por:
                    </label>

                    <select
                      id="modo-temporal-general"
                      value={modoTemporalGeneral}
                      onChange={(e) =>
                        setModoTemporalGeneral(
                          e.target.value as "publicacion" | "lectura"
                        )
                      }
                    >
                      <option value="publicacion">
                        Fecha de publicación
                      </option>
                      <option value="lectura">
                        Fecha de lectura
                      </option>
                    </select>
                  </div>

                  <p className="informe-flash__descripcion">
                    {modoTemporalGeneral === "publicacion"
                      ? `Acumulado histórico por fecha original de publicación.
                        Se utiliza la última lectura conocida de cada enlace.
                        ${sinFechaPublicacion} publicaciones sin fecha válida
                        quedan excluidas. Los valores no representan las
                        métricas que tenían las publicaciones en aquella fecha.`
                      : `Evolución de métricas observadas según la fecha de
                        captura. Cada corte conserva la última lectura
                        disponible de cada publicación.`}
                  </p>

                  <div style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: 16,
                    marginBottom: 16,
                  }}>
                    {opcionesMetricas.map(({ campo, etiqueta, color }) => (
                      <label key={campo} style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 6,
                        color,
                        fontWeight: 600,
                      }}>
                        <input
                          type="checkbox"
                          checked={metricasGeneralesVisibles.includes(campo)}
                          onChange={(e) => {
                            setMetricasGeneralesVisibles((actuales) =>
                              e.target.checked
                                ? [...actuales, campo]
                                : actuales.filter((m) => m !== campo)
                            );
                          }}
                        />
                        {etiqueta}
                      </label>
                    ))}
                  </div>

                  {puntosGenerales.length > 0 ? (
                    <div style={{ overflowX: "auto" }}>
                      <svg
                        viewBox="0 0 660 260"
                        role="img"
                        aria-label="Totales parciales por fecha y tipo de métrica"
                        style={{ width: "100%", maxWidth: 760 }}
                      >
                        <line
                          x1="48" y1="210" x2="618" y2="210"
                          stroke="currentColor" opacity="0.5"
                        />
                        <line
                          x1="48" y1="50" x2="48" y2="210"
                          stroke="currentColor" opacity="0.5"
                        />

                        <text x="48" y="35" fontSize="13" fill="currentColor">
                          Totales parciales · Máximo: {numero(maxYGeneral)}
                        </text>

                        {seriesGenerales.map((serie) => (
                          <g key={serie.campo}>
                            {origenGeneral !== null && serie.puntos.length > 0 && (
                              <>
                                <line
                                  x1={xGeneral(origenGeneral)}
                                  y1={yGeneral(0)}
                                  x2={xGeneral(serie.puntos[0].x)}
                                  y2={yGeneral(serie.puntos[0].y)}
                                  stroke={serie.color}
                                  strokeWidth="2"
                                  strokeDasharray="5 5"
                                  opacity="0.65"
                                />
                                <circle
                                  cx={xGeneral(origenGeneral)}
                                  cy={yGeneral(0)}
                                  r="4"
                                  fill="none"
                                  stroke={serie.color}
                                  strokeWidth="2"
                                />
                              </>
                            )}                            
                            {serie.puntos.length >= 2 && (
                              <polyline
                                points={serie.puntos
                                  .map((p) => `${xGeneral(p.x)},${yGeneral(p.y)}`)
                                  .join(" ")}
                                fill="none"
                                stroke={serie.color}
                                strokeWidth="2.5"
                              />
                            )}

                            {serie.puntos.map((p) => (
                              <circle
                                key={`${serie.campo}-${p.fecha}`}
                                cx={xGeneral(p.x)}
                                cy={yGeneral(p.y)}
                                r="4"
                                fill={serie.color}
                              >
                                <title>
                                  {`${serie.etiqueta} · ${p.fecha}: ${numero(p.y)} · ${p.cantidad} publicaciones`}
                                </title>
                              </circle>
                            ))}
                          </g>
                        ))}
                        <text x="48" y="232" fontSize="12" fill="currentColor">
                          {new Date(minXGeneral).toLocaleDateString("es-AR", {
                            timeZone: "UTC",
                          })}
                        </text>
                        <text
                          x="618" y="232" textAnchor="end"
                          fontSize="12" fill="currentColor"
                        >
                          {new Date(maxXGeneral).toLocaleDateString("es-AR", {
                            timeZone: "UTC",
                          })}
                        </text>
                      </svg>
                        {modoTemporalGeneral === "publicacion" && (
                          <p className="informe-flash__descripcion">
                            El origen en cero es una referencia gráfica, no una
                            medición histórica. Los tramos punteados representan
                            valores no observados. Los puntos sólidos muestran
                            métricas efectivamente recuperadas, agrupadas por
                            fecha original de publicación.
                          </p>
                        )}
                    </div>
                  ) : (
                    <p className="informe-flash__sin-datos">
                      No hay lecturas históricas válidas para las métricas seleccionadas.
                    </p>
                  )}

                  {cortesGenerales.length > 0 && (
                    <div style={{ overflowX: "auto", marginTop: 16 }}>
                      <table style={{ width: "100%", borderCollapse: "collapse" }}>
                        <thead>
                          <tr>
                            <th>
                              {modoTemporalGeneral === "publicacion"
                                ? "Fecha de publicación"
                                : "Fecha de lectura"} (UTC)
                            </th>
                            <th>Visualizaciones</th>
                            <th>Me gusta</th>
                            <th>Comentarios</th>
                            <th>Compartidos</th>
                          </tr>
                        </thead>
                        <tbody>
                          {cortesGenerales.map((corte) => {
                            const mostrar = (campo: CampoMetrica) => {
                              const dato = corte.metricas[campo];
                              return dato.cantidad
                                ? `${numero(dato.total)} (${dato.cantidad} publ.)`
                                : "N/D";
                            };

                            return (
                              <tr key={corte.fecha}>
                                <td>{corte.fecha}</td>
                                <td>{mostrar("visualizaciones")}</td>
                                <td>{mostrar("me_gusta")}</td>
                                <td>{mostrar("comentarios")}</td>
                                <td>{mostrar("compartidos")}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}

                  <p className="informe-flash__descripcion">
                    Los totales pueden variar por cambios de cobertura.
                    Las publicaciones sin datos para una métrica quedan excluidas
                    de su total. La cobertura se indica entre paréntesis.
                    Los valores aproximados de origen pueden estar incluidos;
                    esta vista no certifica precisión ni identidad.
                  </p>
                </div>
              </section>


              <section className="informe-flash__seccion" aria-label="Evolución temporal de métricas">
                <h2>Evolución temporal de métricas guardadas</h2>
                <p className="informe-flash__descripcion">
                  Series por publicación y fecha de lectura; no representan evolución de audiencia única ni acreditan autoría.
                  La fecha de publicación es distinta de la fecha de observación. Los valores ausentes no se convierten en cero.
                </p>
                <div className="informe-flash__acciones">
                  <button type="button" disabled={!coordinacion || consultandoHistoricos} onClick={onCargarHistoricos}>
                    {consultandoHistoricos ? "Consultando históricos..." : "Consultar históricos guardados (solo lectura)"}
                  </button>
                </div>
                {errorHistoricos && <p role="alert">{errorHistoricos}</p>}
                {seriesDisponibles.length === 0 ? (
                  <p className="informe-flash__sin-datos" role="status">
                    {consultandoHistoricos
                      ? "Cargando históricos guardados para construir los gráficos..."
                      : errorHistoricos
                        ? "No fue posible cargar los históricos. Podés reintentar con el botón."
                        : "No hay observaciones históricas disponibles para construir una serie temporal."}
                  </p>
                ) : (
                  <div className="informe-flash__panel">
                    <p>{numero(seriesDisponibles.length)} enlaces con observaciones históricas. Admisión preliminar no equivale a identidad verificada.</p>
                    <label>Publicación{" "}
                      <select value={urlActiva} onChange={(e) => setUrlSerie(e.target.value)}>
                        {seriesDisponibles.map(([url]) => <option key={url} value={url}>{url}</option>)}
                      </select>
                    </label>

                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        gap: 16,
                        marginTop: 16,
                        marginBottom: 12,
                      }}
                    >
                      {opcionesMetricas.map(({ campo, etiqueta, color }) => (
                        <label
                          key={campo}
                          style={{ display: "flex", alignItems: "center", gap: 6 }}
                        >
                          <input
                            type="checkbox"
                            checked={metricasVisibles.includes(campo)}
                            onChange={(e) => {
                              setMetricasVisibles((actuales) =>
                                e.target.checked
                                  ? [...actuales, campo]
                                  : actuales.filter((m) => m !== campo)
                              );
                            }}
                          />
                          <span style={{ color, fontWeight: 600 }}>{etiqueta}</span>
                        </label>
                      ))}
                    </div>

                    {hayEvolucion ? (
                      <div style={{ overflowX: "auto", marginTop: 16 }}>
                        <svg
                          viewBox="0 0 660 250"
                          role="img"
                          aria-label="Evolución temporal de métricas seleccionadas"
                          style={{ width: "100%", maxWidth: 720 }}
                        >
                          <line
                            x1="48" y1="210" x2="618" y2="210"
                            stroke="currentColor" opacity="0.5"
                          />
                          <line
                            x1="48" y1="50" x2="48" y2="210"
                            stroke="currentColor" opacity="0.5"
                          />

                          <text x="48" y="35" fontSize="13" fill="currentColor">
                            Escala común · Máximo: {numero(maximoY)}
                          </text>

                          {series.map((serie) => (
                            <g key={serie.campo}>
                              {serie.puntos.length >= 2 && (
                                <polyline
                                  points={serie.puntos
                                    .map((p) => `${xGrafico(p.x)},${yGrafico(p.y)}`)
                                    .join(" ")}
                                  fill="none"
                                  stroke={serie.color}
                                  strokeWidth="2.5"
                                />
                              )}

                              {serie.puntos.map((p, i) => (
                                <circle
                                  key={`${serie.campo}-${p.fecha}-${i}`}
                                  cx={xGrafico(p.x)}
                                  cy={yGrafico(p.y)}
                                  r="4"
                                  fill={serie.color}
                                >
                                  <title>
                                    {`${serie.etiqueta} · ${new Date(p.fecha).toLocaleString("es-AR")}: ${numero(p.y)}`}
                                  </title>
                                </circle>
                              ))}
                            </g>
                          ))}

                          <text x="48" y="228" fontSize="12" fill="currentColor">
                            {new Date(minimoX).toLocaleString("es-AR")}
                          </text>
                          <text
                            x="618" y="245" textAnchor="end"
                            fontSize="12" fill="currentColor"
                          >
                            {new Date(maximoX).toLocaleString("es-AR")}
                          </text>
                        </svg>
                      </div>
                    ) : (
                      <p>
                        No hay suficientes lecturas con fechas diferentes para
                        representar las métricas seleccionadas.
                      </p>
                    )}


                    <div style={{ overflowX: "auto", marginTop: 16 }}>
                      <table style={{ width: "100%", borderCollapse: "collapse" }}>
                        <thead>
                          <tr>
                            <th>Fecha de lectura</th>
                            <th>Fecha de publicación</th>
                            <th>Visualizaciones</th>
                            <th>Me gusta</th>
                            <th>Comentarios</th>
                            <th>Compartidos</th>
                            <th>Fuente</th>
                          </tr>
                        </thead>
                        <tbody>
                          {observaciones.map(({ observacion, fecha }, i) => {
                            const valor = (campo: CampoMetrica) => {
                              const n = observacion[campo];
                              if (typeof n !== "number" || !Number.isFinite(n)) {
                                return "N/D";
                              }

                              const aproximado =
                                campo === "me_gusta"
                                  ? observacion.me_gusta_aproximado
                                  : campo === "comentarios"
                                    ? observacion.comentarios_aproximado
                                    : campo === "compartidos"
                                      ? observacion.compartidos_aproximado
                                      : false;

                              return `${aproximado ? "≈" : ""}${numero(n)}`;
                            };

                            return (
                              <tr key={`${fecha}-${i}`}>
                                <td>{new Date(fecha).toLocaleString("es-AR")}</td>
                                <td>{observacion.publicado_en ?? "N/D"}</td>
                                <td>{valor("visualizaciones")}</td>
                                <td>{valor("me_gusta")}</td>
                                <td>{valor("comentarios")}</td>
                                <td>{valor("compartidos")}</td>
                                <td>{observacion.fuente ?? "N/D"}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                    <p className="informe-flash__descripcion">Cada punto corresponde a una lectura conservada de la misma publicación. No se suman snapshots ni se atribuye automáticamente la autoría a la entidad investigada.</p>
                  </div>
                )}
              </section>

              <div className={`fuentes-opcionales${incluirFuentesPdf ? " fuentes-opcionales--imprimir" : ""}`}>
              <EvidenciasAdmitidasFlash
                coordinacion={coordinacion}
                consultando={consultandoRanking}
                metricasRanking={metricasRanking}
              />

              <section className="informe-flash__seccion">
                <h2>Por qué importa</h2>
                 {candidatos.length === 0 && <p className="informe-flash__sin-datos">No hay evidencias acreditadas dentro del período para elaborar conclusiones temáticas. Los hallazgos no admitidos permanecen en auditoría.</p>}
                <div className="informe-flash__panel">
                  <p className="informe-flash__descripcion">
                    {candidatos.length > 0 && resultado.temas_calientes?.length
                      ? `Los términos más frecuentes en las fuentes recuperadas incluyen ${
                          resultado.temas_calientes
                            .slice(0, 4)
                            .map((tema) => tema.termino)
                            .join(", ")
                        }. Estos temas permiten identificar líneas de cobertura
                        para profundizar la investigación, contrastar fuentes
                        y orientar el seguimiento.`
                      : `Las fuentes recuperadas todavía no permiten establecer
                        términos recurrentes suficientes. Conviene ampliar o
                        revisar la cobertura antes de priorizar temas.`}
                  </p>

                  <p className="informe-flash__descripcion">
                    {cobertura.youtube > 0
                      ? `YouTube aporta ${numero(cobertura.youtube)} enlaces
                        al corpus recuperado. ${
                          publicacionesConVistas > 0
                            ? `Hay visualizaciones disponibles para ${
                                numero(publicacionesConVistas)
                              } publicaciones, lo que permite examinar
                              su exposición audiovisual.`
                            : `No hay visualizaciones disponibles para
                              cuantificar su exposición.`
                        }`
                      : `No se recuperaron enlaces de YouTube en
                        esta búsqueda.`}
                  </p>

                  <p className="informe-flash__descripcion">
                    <strong>Aplicación práctica:</strong>{" "}
                    Utilizar los temas identificados para seleccionar
                    fuentes que merecen seguimiento, detectar posibles
                    vacíos de cobertura y definir qué evidencias
                    necesitan un análisis más profundo.
                  </p>

                  <p className="informe-flash__descripcion">
                    <strong>Alcance:</strong>{" "}
                    Estas conclusiones describen únicamente el corpus
                    recuperado. No constituyen mediciones de sentimiento,
                    audiencia única ni representatividad de la opinión
                    pública. Una plataforma sin enlaces recuperados
                    no implica ausencia de actividad en ella.
                  </p>
                </div>
              </section>


              <section className="informe-flash__seccion">
                <h2>Cobertura y calidad de datos</h2>
                <p className="informe-flash__descripcion">
                  Resultados de búsqueda pública. La ausencia de una plataforma
                  indica que no se recuperaron enlaces en esta búsqueda, no que
                  no existan.
                </p>

                <div className="informe-flash__grid">
                  <div className="informe-flash__panel">
                    <h3>Fuentes recuperadas por plataforma</h3>
                    <div className="informe-flash__fila">
                      <span>YouTube</span>
                      <strong>{numero(cobertura.youtube)} enlaces</strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Web (medios)</span>
                      <strong>{numero(cobertura.web)} enlaces</strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Facebook</span>
                      <strong>{numero(cobertura.facebook)} enlaces</strong>
                    </div>
                    <div
                      className="informe-flash__fila"
                      style={{
                        color: cobertura.instagram > 0 ? "inherit" : "#64748b",
                      }}
                    >
                      <span>Instagram</span>
                      <strong>
                        {numero(cobertura.instagram)}{" "}
                        {cobertura.instagram === 0
                          ? "enlaces (no recuperados en esta búsqueda)"
                          : "enlaces"}
                      </strong>
                    </div>
                    <div
                      className="informe-flash__fila"
                      style={{ color: cobertura.x > 0 ? "inherit" : "#64748b" }}
                    >
                      <span>X (Twitter)</span>
                      <strong>
                        {numero(cobertura.x)}{" "}
                        {cobertura.x === 0
                          ? "enlaces (no recuperados en esta búsqueda)"
                          : "enlaces"}
                      </strong>
                    </div>

                    <p
                      className="informe-flash__descripcion"
                      style={{ marginTop: 8, fontSize: 12 }}
                    >
                      Nota: La búsqueda pública puede no recuperar enlaces de
                      Instagram o X debido a restricciones de las plataformas o
                      a la disponibilidad del buscador en el momento de la
                      consulta.
                    </p>
                  </div>

                  <div className="informe-flash__panel">
                    <h3>Disponibilidad de métricas</h3>
                    <div className="informe-flash__fila">
                      <span>Enlaces con lectura disponible</span>
                      <strong>
                        {numero(metricasConsultadas)} /{" "}
                        {numero(candidatos.length)}
                      </strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Consultas automáticas finalizadas</span>
                      <strong>{numero(consultasAutomaticas)}</strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Fallidas en última actualización unificada</span>
                      <strong>{ultimaActualizacionIniciada ? numero(avanceActualizacion.fallidas) : "No ejecutada"}</strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Facebook: enlaces compatibles / errores actuales</span>
                      <strong>
                        {numero(facebookElegibles)} /{" "}
                        {numero(facebookFallidas)}
                      </strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Publicaciones con interacciones</span>
                      <strong>{numero(publicacionesConInteracciones)}</strong>
                    </div>
                    <div className="informe-flash__fila">
                      <span>Publicaciones con vistas</span>
                      <strong>{numero(publicacionesConVistas)}</strong>
                    </div>
                  </div>
                </div>

                <p
                  className="informe-flash__descripcion"
                  style={{ marginTop: 16 }}
                >
                  Las interacciones suman reacciones/me gusta, comentarios y compartidos disponibles, sin
                  deduplicar personas ni publicaciones. No incluyen reposts ni otras métricas
                  no recuperadas. Las vistas tampoco representan audiencia única.
                </p>
              </section>
              {/* --- NUEVA SECCIÓN DE ANÁLISIS TEMÁTICO --- */}
              <section className="informe-flash__seccion">
                <h2>Términos frecuentes en evidencias acreditadas</h2>
                <div className="informe-flash__grid">
                  <div className="informe-flash__panel">
                    <h3>Ejes de la conversación</h3>
                    <p className="informe-flash__descripcion">
                      Términos más frecuentes extraídos de títulos y descripciones de las
                      fuentes recuperadas.
                    </p>
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        gap: 8,
                        marginTop: 12,
                      }}
                    >
                      {resultado.temas_calientes?.map((t) => (
                        <span
                          key={t.termino}
                          style={{
                            background: "#eef2f6",
                            padding: "6px 12px",
                            borderRadius: 16,
                            fontSize: 14,
                          }}
                        >
                          {t.termino} <strong>({t.frecuencia})</strong>
                        </span>
                      ))}
                      {!resultado.temas_calientes?.length && (
                        <p className="informe-flash__sin-datos">
                          No se detectaron términos recurrentes.
                        </p>
                      )}
                    </div>
                    <p
                      style={{ marginTop: 16, fontSize: 13, color: "#475569" }}
                    >
                      <strong>Lectura de contexto:</strong> Estos términos
                      indican los temas principales cubiertos por los medios y
                      publicaciones recuperadas. No representan una medición de
                      sentimiento ni de opinión pública.
                    </p>
                  </div>
                  <div className="informe-flash__panel">
                    <h3>Análisis de Audiencia</h3>
                    <p className="informe-flash__sin-datos">
                      Género, edades y usuarios únicos: N/D.
                    </p>
                    <p>
                      La búsqueda pública de fuentes no proporciona datos
                      demográficos verificables. Para obtener un perfil de
                      audiencia se requiere acceso a la API de la plataforma o
                      un análisis de una muestra autorizada.
                    </p>
                  </div>
                </div>
              </section>
              <section className="informe-flash__seccion">
                <h2>Cuentas y emisores detectados</h2>
                <p className="informe-flash__descripcion">
                  {numero(perfilesCandidatos.length)} perfiles candidatos · {numero(emisoresInformados.length)}
                  {" "}registros con emisor informado. Son registros, no personas únicas ni cuentas oficiales confirmadas.
                  La relación con el objeto investigado requiere verificación contextual.
                </p>
                {perfilesCandidatos.length === 0 ? (
                  <p className="informe-flash__sin-datos">No se identificaron enlaces de perfil entre los candidatos.</p>
                ) : (
                  <div className="informe-flash__panel">
                    {perfilesCandidatos.map((item) => (
                      <div className="informe-flash__fila" key={item.url}>
                        <span>
                          <strong>{fuenteDe(item.url)}</strong>{" · "}
                          <a href={item.url} target="_blank" rel="noopener noreferrer">
                            {item.titulo || item.url}
                          </a>
                          <small style={{ display: "block" }}>Identidad y vínculo: no verificados</small>
                          {item.descripcion && <small style={{ display: "block" }}>{item.descripcion}</small>}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
                {emisoresInformados.length > 0 && (
                  <div className="informe-flash__panel" style={{ marginTop: 12 }}>
                    <h3>Emisores informados por las fuentes de métricas</h3>
                    {emisoresInformados.map((item) => (
                      <div className="informe-flash__fila" key={item.url}>
                        <span>
                          {metricasRanking[item.url].autor}{" · "}{fuenteDe(item.url)}{" · "}
                          <a href={item.url} target="_blank" rel="noopener noreferrer">Ver evidencia</a>
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
              </div>
              <div className={`fuentes-opcionales${incluirFuentesPdf ? " fuentes-opcionales--imprimir" : ""}`}>
              <section className="informe-flash__seccion">
                <h2>Métricas recuperadas por publicación</h2>
                <p className="informe-flash__descripcion">
                  {numero(evidenciasConMetricas.length)} lecturas disponibles sobre {numero(candidatos.length)} enlaces.
                  Valores técnicos tal como fueron recuperados, sin certificación automática de autoría ni de pertinencia al Marco.
                  N/D significa que el campo no fue recuperado; las sumas son parciales y no representan audiencia única.
                </p>
                <div className="informe-flash__panel">
                  <p><strong>Me gusta/reacciones:</strong> {totalMeGusta.cantidad ? numero(totalMeGusta.total) : "N/D"} ({numero(totalMeGusta.cantidad)} registros)</p>
                  <p><strong>Comentarios:</strong> {totalComentarios.cantidad ? numero(totalComentarios.total) : "N/D"} ({numero(totalComentarios.cantidad)} registros)</p>
                  <p><strong>Compartidos:</strong> {totalCompartidos.cantidad ? numero(totalCompartidos.total) : "N/D"} ({numero(totalCompartidos.cantidad)} registros)</p>
                  <p><strong>Visualizaciones:</strong> {totalVistas.cantidad ? numero(totalVistas.total) : "N/D"} ({numero(totalVistas.cantidad)} registros)</p>
                </div>
                {evidenciasConMetricas.length === 0 && <p className="informe-flash__sin-datos">No hay lecturas técnicas disponibles.</p>}
                {evidenciasConMetricas.map(({ item, m }) => {
                  const evidencia = evidenciasCoordinadas.get(item.url);
                  const valor = (n: number | null | undefined) => n == null ? "N/D" : numero(n);
                  return (
                    <article className="informe-flash__panel" key={item.url} style={{ marginTop: 12 }}>
                      <h3>{fuenteDe(item.url)} · {item.titulo || "Sin título recuperado"}</h3>
                      <p><a href={item.url} target="_blank" rel="noopener noreferrer">Abrir publicación original</a></p>
                      <p><strong>Autor informado:</strong> {m.autor || "N/D"} · <strong>Publicación:</strong> {m.publicado_en || "N/D"}</p>
                      <p><strong>Visualizaciones:</strong> {valor(m.visualizaciones)} · <strong>Me gusta/reacciones:</strong> {valor(m.me_gusta)} · <strong>Comentarios:</strong> {valor(m.comentarios)} · <strong>Compartidos:</strong> {valor(m.compartidos)}</p>
                      <p className="informe-flash__descripcion">
                        Lectura: {m.recuperado_en ? new Date(m.recuperado_en).toLocaleString("es-AR") : "N/D"} · Fuente de métricas: {m.fuente || "N/D"} · Origen: {m.origen_datos || "N/D"}.
                        Cribado: {evidencia?.evaluacion_contextual?.estado || "PENDIENTE"} · Identidad y faceta: no verificadas.
                      </p>
                    </article>
                  );
                })}
              </section>
              <section className="informe-flash__seccion">
                <h2>Evidencias acreditadas: inventario textual y cuantitativo</h2>
                <p className="informe-flash__descripcion">
                  {numero(candidatos.length)} enlaces inventariados · {numero(registrosConTexto.length)} con título o descripción.
                  Solo se presentan las evidencias acreditadas y habilitadas para el Informe Flash. Los demás hallazgos permanecen en la auditoría de búsqueda.
                  Los textos son fragmentos de descubrimiento, no transcripciones completas verificadas.
                </p>
                {candidatos.map((item, indice) => {
                  const m = metricasRanking[item.url];
                  const tieneInteracciones = m && [m.me_gusta, m.comentarios, m.compartidos].some((v) => v != null);
                  return (
                    <article key={item.url} className="informe-flash__panel" style={{ marginBottom: 12 }}>
                      <h3>{indice + 1}. {fuenteDe(item.url)} · {item.titulo || "Sin título recuperado"}</h3>
                      <p><a href={item.url} target="_blank" rel="noopener noreferrer">Ver fuente original</a></p>
                      <p>{item.descripcion || "Descripción no recuperada."}</p>
                      <p className="informe-flash__descripcion">
                        Estado: {item.admitido_analisis === true ? "admitido preliminarmente" : "no admitido preliminarmente"} · {item.pertinencia_preliminar
                          ? `evaluación textual: ${item.pertinencia_preliminar.estado.replaceAll("_", " ").toLowerCase()} (${item.pertinencia_preliminar.motivo})`
                          : "pertinencia textual no evaluada"} · identidad y relaciones no verificadas ·
                        {" "}{item.encontrado_ahora === false ? "enlace histórico conservado" : "hallazgo de la búsqueda"}.
                        {evidenciasCoordinadas.get(item.url) ? ` Recuperación: ${evidenciasCoordinadas.get(item.url)?.estado_recuperacion}. Cribado: ${evidenciasCoordinadas.get(item.url)?.evaluacion_contextual?.estado ?? "PENDIENTE"}. Relación: ${evidenciasCoordinadas.get(item.url)?.relacion_evaluada ?? "NO_EVALUADA"}.` : " Recuperación aún no coordinada."}
                        {m?.autor ? ` Emisor informado: ${m.autor}.` : " Emisor no identificado en métricas."}
                      </p>
                      <p className="informe-flash__descripcion">
                        Métricas: {tieneInteracciones && m
                          ? `Me gusta/reacciones ${m.me_gusta == null ? "N/D" : numero(m.me_gusta)} · comentarios ${m.comentarios == null ? "N/D" : numero(m.comentarios)} · compartidos ${m.compartidos == null ? "N/D" : numero(m.compartidos)}`
                          : "Interacciones no disponibles"}
                        {m?.visualizaciones != null ? ` · vistas ${numero(m.visualizaciones)}` : ""}.
                        {m?.recuperado_en ? ` Lectura: ${new Date(m.recuperado_en).toLocaleString("es-AR")}.` : ""}
                        {erroresMetricas[item.url] ? " Hubo un error de recuperación de métricas." : ""}
                      </p>
                      {evidenciasCoordinadas.get(item.url)?.fundamento_relacion && <p className="informe-flash__descripcion">Fundamento contextual: {evidenciasCoordinadas.get(item.url)?.fundamento_relacion}. Identidad y faceta no verificadas.</p>}
                      {item.fuente_hallazgo && (
                        <p className="informe-flash__descripcion">
                          Procedencia: <a href={item.fuente_hallazgo} target="_blank" rel="noopener noreferrer">documento de hallazgo</a>
                        </p>
                      )}
                    </article>
                  );
                })}
              </section>
              </div>
              <section className="informe-flash__seccion">
                <h2>Metodología y Diferencial</h2>
                <p className="informe-flash__descripcion">
                  <strong>¿Qué mide este informe?</strong> La recuperación de
                  fuentes y las métricas de interacción públicas (Capa 1).{" "}
                  <br />
                  <strong>¿Qué NO mide?</strong> Sentimiento, opinión pública o
                  representatividad poblacional (Capa 2). <br />
                  <strong>¿Por qué es diferente?</strong> A diferencia de otras
                  herramientas que estiman sentimiento sin mostrar el
                  denominador, DATOS prioriza la trazabilidad de la evidencia.
                  Este informe es un punto de partida para investigar, no un
                  índice de reputación.
                  {" "}La disponibilidad de métricas varía según la fuente y el momento de consulta;
                  los valores no recuperados no se consideran cero ni se suman.
                </p>
              </section>
              <section className="informe-flash__seccion">
                <h2>Evidencias disponibles</h2>
                <p>
                  {numero(candidatos.length)} enlaces inventariados. El
                  listado de búsqueda que sigue contiene las referencias
                  visibles ({numero(resultadosVisibles.length)}), no
                  necesariamente todas las recuperadas.
                </p>
                <p className="informe-flash__advertencia">
                  Informe exploratorio. No representa una medición completa de
                  la conversación digital.
                </p>
              </section>
            </section>
  );
}
