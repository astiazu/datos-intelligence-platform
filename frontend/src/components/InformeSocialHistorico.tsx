// frontend\src\components\InformeSocialHistorico.tsx

import { useEffect, useState } from "react";

import {
  obtenerInformesSociales,
  listarCapturasSociales,
  subirCapturaSocial,
  reprocesarCapturaSocial,
  type CapturaSocial,
  type PlataformaCapturaSocial,
} from "../api/observacionesDigitales";

type Clasificacion = {
  contenido_id: string;
  valoracion?: string;
  valoracion_dirigida?: string;
  destinatario: string | null;
  fundamento?: string;
  fundamento_valoracion?: string;
  senales_expresivas?: string[];
  recursos_expresivos?: string[];
};
type Referencia = { autor_publico?: string; fecha_comentario?: string; posicion_captura?: number };
type Informe = {
  tipo: string;
  identidad: string;
  fecha_publicacion: string;
  dentro_periodo_corte: boolean;
  total_analizados: number;
  distribucion: Record<string, number>;
  clasificaciones: Clasificacion[];
  excluidos: Array<{ posicion: number; motivo: string }>;
  referencias_por_contenido_id: Record<string, Referencia>;
};

function esInforme(valor: unknown): valor is Informe {
  if (!valor || typeof valor !== "object") return false;
  const x = valor as Partial<Informe>;
  return x.tipo === "CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA" &&
    typeof x.identidad === "string" &&
    typeof x.fecha_publicacion === "string" &&
    typeof x.total_analizados === "number" &&
    Array.isArray(x.clasificaciones) && Array.isArray(x.excluidos) &&
    !!x.distribucion && typeof x.distribucion === "object" &&
    !!x.referencias_por_contenido_id && typeof x.referencias_por_contenido_id === "object";
}

const CATEGORIAS = ["POSITIVO", "NEGATIVO", "NEUTRO", "MIXTO", "INDETERMINABLE"] as const;
const COLORES: Record<string, string> = {
  POSITIVO: "#16803c", NEGATIVO: "#c0392b", NEUTRO: "#64748b",
  MIXTO: "#a16207", INDETERMINABLE: "#7c3aed",
};

// La clave usa los identificadores de evidencia, no la fecha de captura.
// Evita repetir el mismo informe si llega por los dos endpoints actuales.
function claveInforme(informe: Informe): string {
  return JSON.stringify([
    informe.identidad, informe.fecha_publicacion,
    Object.keys(informe.referencias_por_contenido_id).sort(),
    informe.clasificaciones.map(c => [
      c.contenido_id,
      c.valoracion_dirigida ?? c.valoracion ?? "",
    ]).sort((a, b) => a[0].localeCompare(b[0])),
  ]);
}

function EvolucionValoraciones({ informes, seleccionar }: {
  informes: Informe[]; seleccionar: (indice: number) => void;
}) {
  const puntos = informes.map((informe, indice) => ({ informe, indice }))
    .filter(p => /^\d{4}-\d{2}-\d{2}$/.test(p.informe.fecha_publicacion))
    .sort((a, b) => a.informe.fecha_publicacion.localeCompare(b.informe.fecha_publicacion) || a.indice - b.indice);
  if (puntos.length < 2) return null;

  const ancho = Math.max(680, puntos.length * 120);
  const alto = 290;
  const izquierda = 52, derecha = 26, arriba = 24, abajo = 58;
  const x = (i: number) => izquierda + (puntos.length === 1 ? 0 : i * (ancho - izquierda - derecha) / (puntos.length - 1));
  const y = (porcentaje: number) => arriba + (100 - porcentaje) * (alto - arriba - abajo) / 100;
  const porcentaje = (informe: Informe, categoria: string) => informe.total_analizados > 0
    ? 100 * (informe.distribucion[categoria] ?? 0) / informe.total_analizados : 0;

  return (
    <section aria-label="Evolución de valoraciones observadas" style={{ margin: "24px 0", padding: 16, border: "1px solid #dbe1e8", borderRadius: 8 }}>
      <h3>Evolución de valoraciones observadas</h3>
      <p>Comparación descriptiva por fecha de publicación. Cada punto representa un informe; no es una estimación de opinión pública ni demuestra una tendencia poblacional.</p>
      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 12 }}>
        {CATEGORIAS.map(c => <span key={c} style={{ fontSize: 13 }}><span aria-hidden="true" style={{ color: COLORES[c], fontWeight: 900 }}>●</span> {c.toLowerCase()}</span>)}
      </div>
      <div style={{ overflowX: "auto" }}>
        <svg viewBox={`0 0 ${ancho} ${alto}`} width={ancho} height={alto} role="img" aria-label="Líneas de porcentajes de valoraciones por publicación">
          {[0, 25, 50, 75, 100].map(v => <g key={v}>
            <line x1={izquierda} x2={ancho - derecha} y1={y(v)} y2={y(v)} stroke="#e2e8f0" />
            <text x={izquierda - 9} y={y(v) + 4} textAnchor="end" fontSize="12" fill="#475569">{v}%</text>
          </g>)}
          {CATEGORIAS.map(c => <g key={c}>
            <polyline fill="none" stroke={COLORES[c]} strokeWidth="2.5"
              points={puntos.map((p, i) => `${x(i)},${y(porcentaje(p.informe, c))}`).join(" ")} />
            {puntos.map((p, i) => <circle key={`${c}-${p.indice}`} cx={x(i)} cy={y(porcentaje(p.informe, c))} r="4" fill={COLORES[c]}>
              <title>{p.informe.fecha_publicacion} · {c}: {p.informe.distribucion[c] ?? 0} de {p.informe.total_analizados} ({porcentaje(p.informe, c).toFixed(1)}%)</title>
            </circle>)}
          </g>)}
          {puntos.map((p, i) => <text key={p.indice} x={x(i)} y={alto - 29} textAnchor="middle" fontSize="12" fill="#334155">{p.informe.fecha_publicacion.slice(5).split("-").reverse().join("/")}</text>)}
          <text x={ancho / 2} y={alto - 7} textAnchor="middle" fontSize="11" fill="#64748b">Fecha de publicación (día/mes)</text>
        </svg>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead><tr><th style={{ textAlign: "left" }}>Publicación</th><th>Clasificados</th><th>Sin análisis</th>{CATEGORIAS.map(c => <th key={c}>{c}</th>)}<th>Detalle</th></tr></thead>
          <tbody>{puntos.map(p => <tr key={p.indice}>
            <td>{p.informe.fecha_publicacion}</td>
            <td style={{ textAlign: "center" }}>{p.informe.total_analizados}</td>
            <td style={{ textAlign: "center" }}>{p.informe.excluidos.length}</td>
            {CATEGORIAS.map(c => <td key={c} style={{ textAlign: "center" }}>{p.informe.distribucion[c] ?? 0} ({porcentaje(p.informe, c).toFixed(1)}%)</td>)}
            <td><button type="button" onClick={() => seleccionar(p.indice)}>Ver evidencias</button></td>
          </tr>)}</tbody>
        </table>
      </div>
      <p style={{ fontSize: 12, color: "#64748b" }}>Denominador: comentarios clasificados en cada publicación. Los indeterminables no son neutros. Las capturas repetidas de una misma evidencia no deben duplicarse. Los informes históricos fuera del período observado no forman parte de O1.</p>
    </section>
  );
}

type IndicadorInteraccion = { valor?: number | null; estado?: string };
type ComplementoInteraccion = {
  fecha_publicacion?: string | null;
  metricas?: Record<string, IndicadorInteraccion>;
};
type CapturaConMetricas = CapturaSocial & {
  metricas_interaccion?: ComplementoInteraccion | null;
};

const SERIES_INTERACCION = [
  { clave: "reacciones", nombre: "Reacciones", color: "#2563eb" },
  { clave: "comentarios", nombre: "Comentarios visibles", color: "#a16207" },
  { clave: "compartidos", nombre: "Compartidos", color: "#0f766e" },
] as const;

function EvolucionInteracciones({ capturas, informes, seleccionar }: {
  capturas: CapturaSocial[]; informes: Informe[]; seleccionar: (indice: number) => void;
}) {
  const registros = (capturas as CapturaConMetricas[])
    .filter(c => c.metricas_interaccion?.metricas)
    .map(c => ({
      fecha: c.metricas_interaccion?.fecha_publicacion || c.fecha_publicacion || "",
      capturaId: c.captura_id,
      metricas: c.metricas_interaccion!.metricas!,
    }))
    .filter(c => /^\d{4}-\d{2}-\d{2}$/.test(c.fecha))
    .sort((a, b) => a.fecha.localeCompare(b.fecha) || a.capturaId.localeCompare(b.capturaId));

  if (!registros.length) return null;

  const valor = (registro: typeof registros[number], clave: string): number | null => {
    const n = registro.metricas[clave]?.valor;
    return typeof n === "number" && Number.isFinite(n) && n >= 0 ? n : null;
  };
  const maximo = Math.max(1, ...registros.flatMap(r => SERIES_INTERACCION.map(s => valor(r, s.clave) ?? 0)));
  const ancho = Math.max(680, registros.length * 140);
  const alto = 280;
  const izquierda = 54, derecha = 25, arriba = 22, abajo = 58;
  const x = (i: number) => izquierda + (registros.length === 1
    ? (ancho - izquierda - derecha) / 2
    : i * (ancho - izquierda - derecha) / (registros.length - 1));
  const y = (n: number) => arriba + (maximo - n) * (alto - arriba - abajo) / maximo;

  return (
    <section aria-label="Interacción y amplificación observadas" style={{ margin: "24px 0", padding: 16, border: "1px solid #dbe1e8", borderRadius: 8 }}>
      <h3>Interacción y amplificación observadas</h3>
      <p>Contadores visibles en capturas MHTML, ordenados por fecha de publicación. No representan una serie de crecimiento de una misma publicación ni equivalen a adhesión, rechazo o personas únicas.</p>
      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 12 }}>
        {SERIES_INTERACCION.map(s => <span key={s.clave} style={{ fontSize: 13 }}><span aria-hidden="true" style={{ color: s.color, fontWeight: 900 }}>●</span> {s.nombre}</span>)}
      </div>
      <div style={{ overflowX: "auto" }}>
        <svg viewBox={`0 0 ${ancho} ${alto}`} width={ancho} height={alto} role="img" aria-label="Contadores de interacciones por publicación">
          {[0, 0.25, 0.5, 0.75, 1].map(fraccion => <g key={fraccion}>
            <line x1={izquierda} x2={ancho - derecha} y1={y(maximo * fraccion)} y2={y(maximo * fraccion)} stroke="#e2e8f0" />
            <text x={izquierda - 8} y={y(maximo * fraccion) + 4} textAnchor="end" fontSize="12" fill="#475569">{Math.round(maximo * fraccion)}</text>
          </g>)}
          {SERIES_INTERACCION.map(serie => <g key={serie.clave}>
            {registros.slice(1).map((registro, i) => {
              const anterior = valor(registros[i], serie.clave);
              const actual = valor(registro, serie.clave);
              return anterior !== null && actual !== null
                ? <line key={i} x1={x(i)} y1={y(anterior)} x2={x(i + 1)} y2={y(actual)} stroke={serie.color} strokeWidth="2.5" />
                : null;
            })}
            {registros.map((registro, i) => {
              const n = valor(registro, serie.clave);
              return n === null ? null : <circle key={registro.capturaId} cx={x(i)} cy={y(n)} r="4" fill={serie.color}>
                <title>{registro.fecha} · {serie.nombre}: {n}</title>
              </circle>;
            })}
          </g>)}
          {registros.map((registro, i) => <text key={registro.capturaId} x={x(i)} y={alto - 29} textAnchor="middle" fontSize="12" fill="#334155">{registro.fecha.slice(5).split("-").reverse().join("/")}</text>)}
          <text x={ancho / 2} y={alto - 7} textAnchor="middle" fontSize="11" fill="#64748b">Fecha de publicación (día/mes)</text>
        </svg>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead><tr><th style={{ textAlign: "left" }}>Publicación</th>{SERIES_INTERACCION.map(s => <th key={s.clave}>{s.nombre}</th>)}<th>Detalle</th></tr></thead>
          <tbody>{registros.map(registro => {
            const indices = informes.map((informe, indice) => informe.fecha_publicacion === registro.fecha ? indice : -1).filter(i => i >= 0);
            return <tr key={registro.capturaId}>
              <td>{registro.fecha}</td>
              {SERIES_INTERACCION.map(serie => <td key={serie.clave} style={{ textAlign: "center" }}>{valor(registro, serie.clave) ?? "No disponible"}</td>)}
              <td>{indices.length === 1 ? <button type="button" onClick={() => seleccionar(indices[0])}>Ver evidencias</button> : "—"}</td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      {informes.some(informe => !registros.some(r => r.fecha === informe.fecha_publicacion)) &&
        <p style={{ fontSize: 12, color: "#92400e" }}>Hay informes con métricas aún no expuestas por la API. No se representan como cero.</p>}
      <p style={{ fontSize: 12, color: "#64748b" }}>Los compartidos sin contador se muestran como «No disponible». La fecha de publicación no debe confundirse con la fecha de captura. Las publicaciones históricas fuera del corte no forman parte de O1.</p>
    </section>
  );
}

type EstadoCapturaAPB = CapturaSocial & {
  fase_procesamiento?: string | null;
  advertencia_temporal?: string | null;
  extraccion_metricas?: string | null;
  analisis_semantico?: string | null;
  advertencia_metricas?: string | null;
  metricas_interaccion?: ComplementoInteraccion | null;
};

function describirCaptura(captura: EstadoCapturaAPB) {
  const metricasDisponibles =
    captura.extraccion_metricas === "DISPONIBLE" ||
    !!captura.metricas_interaccion?.metricas;

  const extraccion =
    metricasDisponibles
      ? "Interacciones recuperadas"
      : captura.extraccion_metricas === "NO_DISPONIBLE"
        ? "No pudimos recuperar las interacciones"
        : "Interacciones pendientes de verificar";

  let analisis = "Análisis de opiniones pendiente";

  if (
    captura.analisis_semantico === "DISPONIBLE" ||
    captura.estado === "INFORME_DISPONIBLE"
  ) {
    analisis = "Análisis de opiniones disponible";
  } else if (
    captura.analisis_semantico === "EN_PROCESO" ||
    captura.estado === "PROCESANDO"
  ) {
    analisis = "Analizando opiniones";
  } else if (
    captura.analisis_semantico === "PARCIAL" ||
    captura.estado === "ANALISIS_AGREGADO" ||
    captura.estado === "ANALISIS_SIN_INCORPORAR"
  ) {
    analisis = "Análisis parcial; todavía no incorporado al corte";
  } else if (
    captura.analisis_semantico === "ERROR" ||
    captura.estado === "ERROR"
  ) {
    analisis = "No pudimos completar el análisis de opiniones";
  }

  return { extraccion, analisis };
}

type SnapshotMetricas = CapturaSocial & {
  identidad_publicacion?: string | null;
  metricas_interaccion?: ComplementoInteraccion & {
    fecha_captura?: string | null;
    interacciones_por_nivel?: Record<string, {
      intervenciones?: number;
      con_contador?: number;
      sin_contador?: number;
      reacciones_observadas?: number;
    }>;
  };
};

function InformeEvolucionCapturas({ capturas }: { capturas: CapturaSocial[] }) {
  const registros = (capturas as SnapshotMetricas[])
    .filter(c => !!c.identidad_publicacion && !!c.metricas_interaccion?.interacciones_por_nivel)
    .sort((a, b) =>
      (a.identidad_publicacion || "").localeCompare(b.identidad_publicacion || "") ||
      (a.metricas_interaccion?.fecha_captura || a.recibida_en || "").localeCompare(b.metricas_interaccion?.fecha_captura || b.recibida_en || "")
    );
  if (!registros.length) return null;
  const grupos = new Map<string, SnapshotMetricas[]>();
  for (const registro of registros) {
    const clave = registro.identidad_publicacion!;
    grupos.set(clave, [...(grupos.get(clave) || []), registro]);
  }
  const numero = (c: SnapshotMetricas, nivel: string, campo: "intervenciones" | "reacciones_observadas") => {
    const dato = c.metricas_interaccion?.interacciones_por_nivel?.[nivel];
    if (!dato) return null;
    if (campo === "reacciones_observadas" && !dato.con_contador) return null;
    const valor = dato[campo];
    return typeof valor === "number" && Number.isFinite(valor) ? valor : null;
  };
  const fecha = (c: SnapshotMetricas) => c.metricas_interaccion?.fecha_captura || c.recibida_en || "Sin fecha";
  const formato = (n: number | null) => n === null ? "No recuperado" : n.toLocaleString("es-AR");
  return (
    <section aria-label="Informe de evolución por capturas" style={{ border: "1px solid #dbe1e8", borderRadius: 8, padding: 18, margin: "24px 0" }}>
      <h3>Evolución documentada de la conversación</h3>
      <p>Comparación de capturas de una misma publicación, ordenadas por fecha de captura. Se conservan los valores observados en cada momento, sin sumar capturas como si fueran publicaciones distintas.</p>
      {[...grupos.entries()].map(([identidad, serie]) => (
        <div key={identidad} style={{ marginTop: 18 }}>
          <h4 style={{ overflowWrap: "anywhere" }}>Publicación: {identidad}</h4>
          <div style={{ overflowX: "auto" }}>
            <table style={{ borderCollapse: "collapse", width: "100%", fontSize: 13 }}>
              <thead><tr><th style={{ textAlign: "left" }}>Captura</th><th>Comentarios visibles</th><th>Respuestas visibles</th><th>Reacciones en comentarios*</th><th>Reacciones en respuestas*</th><th>Total de intervenciones</th></tr></thead>
              <tbody>{serie.map((c, i) => {
                const anterior = i > 0 ? serie[i - 1] : null;
                const celda = (nivel: string, campo: "intervenciones" | "reacciones_observadas") => {
                  const actual = numero(c, nivel, campo);
                  const previo = anterior ? numero(anterior, nivel, campo) : null;
                  const diferencia = actual !== null && previo !== null ? actual - previo : null;
                  return <td style={{ textAlign: "center", padding: 8, borderBottom: "1px solid #e2e8f0" }}>
                    {formato(actual)}{anterior && diferencia !== null && <small style={{ display: "block", color: "#475569" }}>Variación visible: {diferencia > 0 ? "+" : ""}{diferencia}</small>}
                  </td>;
                };
                return <tr key={c.captura_id}>
                  <td style={{ padding: 8, borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap" }}>{fecha(c).replace("T", " ").slice(0, 19)} UTC</td>
                  {celda("COMENTARIO", "intervenciones")}
                  {celda("RESPUESTA", "intervenciones")}
                  {celda("COMENTARIO", "reacciones_observadas")}
                  {celda("RESPUESTA", "reacciones_observadas")}
                  {celda("TOTAL", "intervenciones")}
                </tr>;
              })}</tbody>
            </table>
          </div>
          {serie.length > 1 && <p style={{ fontSize: 13 }}>Se comparan {serie.length} capturas de esta publicación. Las variaciones no demuestran por sí solas altas, bajas ni reacciones nuevas: pueden cambiar la cobertura y el contenido visible.</p>}
        </div>
      ))}
      <p style={{ fontSize: 12, color: "#475569" }}>* Sumas de contadores efectivamente recuperados; los valores sin contador no equivalen a cero. Los contadores generales de la publicación que figuran como NO_RECUPERADO no se sustituyen por estas sumas. Sin identificadores estables de intervenciones, no se certifican comentarios nuevos individuales.</p>
    </section>
  );
}

export function InformeSocialHistorico({ observacionId }: { observacionId: string }) {
  const [informes, setInformes] = useState<Informe[]>([]);
  const [metricasHistoricas, setMetricasHistoricas] =
    useState<CapturaConMetricas[]>([]);  
  const [seleccionado, setSeleccionado] = useState(0);
  const [capturas, setCapturas] = useState<CapturaSocial[]>([]);
  const [archivo, setArchivo] = useState<File | null>(null);
  const [plataforma, setPlataforma] =
    useState<PlataformaCapturaSocial>("FACEBOOK");  
  const [subiendo, setSubiendo] = useState(false);
  const [reprocesando, setReprocesando] = useState<string | null>(null);
  const [errorCarga, setErrorCarga] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  async function incorporarArchivo() {
    if (!archivo) return;
    const token = localStorage.getItem("access_token");
    if (!token) { setErrorCarga("Sesión no disponible."); return; }
    setSubiendo(true); setErrorCarga(null);
    try {
      await subirCapturaSocial(observacionId, archivo, token, plataforma);
      setArchivo(null);
      setVersion(v => v + 1);
    } catch (e) {
      setErrorCarga(e instanceof Error ? e.message : "No se pudo cargar la captura.");
    } finally { setSubiendo(false); }
  }
  async function reintentar(capturaId: string) {
    const token = localStorage.getItem('access_token');
    if (!token) { setErrorCarga('Sesión no disponible.'); return; }
    setReprocesando(capturaId); setErrorCarga(null);
    try {
      await reprocesarCapturaSocial(observacionId, capturaId, token);
      setVersion(v => v + 1);
    } catch (e) { setErrorCarga(e instanceof Error ? e.message : 'No se pudo reanudar.'); }
    finally { setReprocesando(null); }
  }
  useEffect(() => {
    let activo = true;
    const token = localStorage.getItem("access_token");
    if (!token) return;
    const actualizar = async () => {
      try {
        const nuevas = await listarCapturasSociales(observacionId, token);
        if (activo) setCapturas(nuevas);
      } catch (e) { if (activo) setErrorCarga(e instanceof Error ? e.message : "Error consultando capturas."); }
    };
    void actualizar();
    const timer = window.setInterval(() => { void actualizar(); }, 5000);
    return () => { activo = false; window.clearInterval(timer); };
  }, [observacionId, version]);
  const informesProcesados = capturas.map(c => c.informe).filter(esInforme);
  const informesDisponibles = [...new Map(
    [...informes, ...informesProcesados].map(item => [claveInforme(item), item] as const)
  ).values()];
  const informe = informesDisponibles[seleccionado] ?? null;
  const [error, setError] = useState<string | null>(null);
  const [consultando, setConsultando] = useState(true);
  useEffect(() => {
    let activo = true;
    const token = localStorage.getItem("access_token");
    if (!token) { setError("Sesión no disponible."); setConsultando(false); return; }
    setConsultando(true);
    obtenerInformesSociales(observacionId, token).then((registros) => {
      if (!activo) return;
      const validos = registros.map((r) => r.informe).filter(esInforme);
      setInformes(validos);

      const complementos = registros.flatMap((registro, indice) => {
        const dato = registro as typeof registro & {
          archivo?: string;
          metricas_interaccion?: ComplementoInteraccion | null;
        };

        if (!esInforme(dato.informe) || !dato.metricas_interaccion?.metricas) {
          return [];
        }

        return [{
          captura_id: `historico-${dato.archivo ?? indice}`,
          fecha_publicacion: dato.informe.fecha_publicacion,
          metricas_interaccion: dato.metricas_interaccion,
        } as CapturaConMetricas];
      });

      setMetricasHistoricas(complementos);

      setSeleccionado(0);
    }).catch((e) => { if (activo) setError(e instanceof Error ? e.message : "Error consultando informes.");
    }).finally(() => { if (activo) setConsultando(false); });
    return () => { activo = false; };
  }, [observacionId]);


  const total = informe ? informe.clasificaciones.length + informe.excluidos.length : 0;
  return (
    <section className="dashboard-section" style={{ marginTop: 24 }}>
      <h2>Análisis de sentimientos · Capturas sociales</h2>
      <p>Informes asociados a esta observación. Las valoraciones dirigidas no deben confundirse con el tono general ni con intención de voto.</p>
      {consultando && <p>Consultando informes guardados...</p>}
      {error && <p role="alert" style={{ color: "#b91c1c" }}>{error}</p>}
      <div style={{ padding: 16, border: "1px solid #ddd", borderRadius: 8, marginBottom: 16 }}>
        <h3>Incorporar información al Observatorio</h3>

        <p>
          Agregá información que ayude a conocer cómo se habla de la
          identidad definida en el Marco de Observación.
        </p>

        <div style={{ marginBottom: 14 }}>
          <label htmlFor="fuente-captura-social">
            <strong>¿De dónde proviene la información?</strong>
          </label>

          <select
            id="fuente-captura-social"
            value={plataforma}
            disabled={subiendo}
            onChange={(e) => {
              setPlataforma(e.target.value as PlataformaCapturaSocial);
              setArchivo(null);
            }}
            style={{
              display: "block",
              marginTop: 6,
              padding: 9,
              minWidth: 220,
            }}
          >
            <option value="FACEBOOK">Facebook</option>
            <option value="INSTAGRAM">Instagram</option>            
          </select>

          <p style={{ fontSize: 13, color: "#64748b", marginTop: 6 }}>
            Podés incorporar publicaciones de Facebook o Instagram
            guardadas como archivos MHTML (.mhtml o .mht).
            La información recuperada puede ser parcial.
          </p>

        </div>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
          <input
            type="file"
            accept=".mhtml,.mht"
            aria-label={`Seleccionar captura de ${plataforma === "FACEBOOK" ? "Facebook" : "Instagram"}`}
            onChange={e => setArchivo(e.target.files?.[0] ?? null)}
          />

          <button
            type="button"
            disabled={!archivo || subiendo}
            onClick={() => void incorporarArchivo()}
            style={{ padding: "9px 14px" }}
          >
            {subiendo ? "Incorporando información..." : "Incorporar información"}
          </button>
        </div>

        {archivo && (
          <p style={{ fontSize: 13 }}>
            Archivo seleccionado: <strong>{archivo.name}</strong>
          </p>
        )}
        {subiendo && <p role="status" aria-live="polite">Recibiendo el archivo. Luego DATOS continuará el procesamiento; podés seguir su estado aquí.</p>}
        {errorCarga && <p role="alert">{errorCarga}</p>}
        {capturas.length > 0 && (
          <div style={{ marginTop: 20 }}>
            <h4>Información incorporada</h4>

            <div style={{ display: "grid", gap: 12 }}>
              {capturas.map(c => {
                const captura = c as EstadoCapturaAPB;
                const mensajes = describirCaptura(captura);

                return (
                  <article
                    key={c.captura_id}
                    style={{
                      border: "1px solid #dbe1e8",
                      borderRadius: 8,
                      padding: 14,
                      background: "#fff",
                    }}
                  >
                    <strong style={{ overflowWrap: "anywhere" }}>
                      {c.nombre_original}
                    </strong>
                    <span style={{ marginLeft: 8, fontSize: 12, color: "#64748b" }}>
                      · {c.plataforma === "INSTAGRAM" ? "Instagram" : "Facebook"}
                    </span>
                    <p style={{ fontSize: 13, color: "#64748b" }}>
                      Incorporada: {new Date(c.recibida_en).toLocaleString("es-AR")}
                      {c.fecha_publicacion
                        ? ` · Publicación: ${c.fecha_publicacion}`
                        : ""}
                    </p>

                    {(c.estado === 'PROCESANDO' || c.estado === 'RECIBIDA') && (
                      <p role="status" aria-live="polite" style={{ color: '#1d4ed8', fontWeight: 600 }}>
                        ⏳ DATOS está trabajando: {captura.fase_procesamiento === 'GENERACION_INFORME' ? 'preparando el informe' : captura.fase_procesamiento === 'ANALISIS_SEMANTICO' ? 'analizando opiniones' : 'preparando la captura'}. Esta pantalla se actualiza automáticamente.
                      </p>
                    )}
                    <p>● {mensajes.extraccion}</p>
                    <p>● {mensajes.analisis}</p>

                    {captura.advertencia_temporal && <p style={{ color: '#92400e' }}>{captura.advertencia_temporal}</p>}
                    {c.estado === 'ERROR' && (
                      <button type="button" disabled={reprocesando !== null} onClick={() => void reintentar(c.captura_id)}>
                        {reprocesando === c.captura_id ? 'Reanudando…' : 'Reintentar análisis sin volver a subir archivo'}
                      </button>
                    )}
                    {(c.advertencia || captura.advertencia_metricas) && (
                      <p style={{ color: "#92400e" }}>
                        {c.advertencia || captura.advertencia_metricas}
                      </p>
                    )}

                    {c.error && (
                      <details>
                        <summary>Ver detalle del problema</summary>
                        <p style={{ overflowWrap: "anywhere" }}>{c.error}</p>
                      </details>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        )}
      </div>
      {!consultando && informesDisponibles.length === 0 && <p>No hay informes sociales registrados para esta observación.</p>}
      <EvolucionValoraciones informes={informesDisponibles} seleccionar={setSeleccionado} />
      <InformeEvolucionCapturas capturas={capturas} />
      <EvolucionInteracciones
        capturas={[...capturas, ...metricasHistoricas]}
        informes={informesDisponibles}
        seleccionar={setSeleccionado}
      />
      {informesDisponibles.length > 1 && (
        <label style={{ display: "block", margin: "16px 0" }}>
          <strong>Captura analizada</strong>
          <select value={seleccionado} onChange={(e) => setSeleccionado(Number(e.target.value))}
            style={{ display: "block", padding: 8, marginTop: 8 }}>
            {informesDisponibles.map((item, index) => <option key={index} value={index}>
              {item.fecha_publicacion} · {item.identidad} · Informe {index + 1}
            </option>)}
          </select>
        </label>
      )}
      {informe && (
        <>
          <p><strong>Identidad:</strong> {informe.identidad} · <strong>Publicación:</strong> {informe.fecha_publicacion}</p>
          {!informe.dentro_periodo_corte && <p role="status" style={{ borderLeft: "4px solid #b45309", padding: 12, background: "#fff7ed", color: "#78350f" }}>
            Prueba histórica fuera del período del corte. No constituye un punto de la curva O1.
          </p>}
          <div className="dashboard-cards">
            {[
              ["Recuperados", total], ["Clasificados", informe.total_analizados], ["Sin análisis", informe.excluidos.length],
              ["Positivo dirigido", informe.distribucion.POSITIVO ?? 0],
              ["Negativo dirigido", informe.distribucion.NEGATIVO ?? 0],
              ["Neutro dirigido", informe.distribucion.NEUTRO ?? 0],
              ["Mixto", informe.distribucion.MIXTO ?? 0],
              ["Indeterminable", informe.distribucion.INDETERMINABLE ?? 0],
            ].map(([titulo, cantidad]) => <article className="dashboard-card" key={titulo}>
              <h3>{cantidad}</h3><p>{titulo}</p>
            </article>)}
          </div>
          <h3 style={{ marginTop: 24 }}>Evidencias clasificadas</h3>
          <div className="dashboard-cards">
            {informe.clasificaciones.map((c) => {
              const ref = informe.referencias_por_contenido_id[c.contenido_id];
              return <article className="dashboard-card" key={c.contenido_id}>
                <h3>{ref?.autor_publico || "Autor no recuperado"}</h3>
                <p><strong>Fecha:</strong> {ref?.fecha_comentario || "No determinada"}</p>
                <p>
                  <strong>Valoración dirigida:</strong>{" "}
                  {c.valoracion_dirigida ?? c.valoracion ?? "No disponible"}
                </p>
                <p>
                  <strong>Destinatario:</strong> {c.destinatario || "No demostrado"}
                </p>
                <p>
                  <strong>Fundamento:</strong>{" "}
                  {c.fundamento_valoracion ?? c.fundamento ?? "No disponible"}
                </p>
                {(c.recursos_expresivos ?? c.senales_expresivas)?.length ? (
                  <p>
                    <strong>Recursos expresivos:</strong>{" "}
                    {(c.recursos_expresivos ?? c.senales_expresivas)?.join(", ")}
                  </p>
                ) : null}
                <small>Referencia de evidencia: {c.contenido_id}</small>
              </article>;
            })}
          </div>
          <h3 style={{ marginTop: 24 }}>Contenido no analizado</h3>
          <p>{informe.excluidos.map((e) => `Comentario #${e.posicion}: ${e.motivo}`).join(" · ") || "Ninguno"}</p>
          <p style={{ fontSize: ".9rem", opacity: .8 }}>Clasificación experimental. Los indeterminables no son neutros. Los informes guardados se recuperan del backend. Los MHTML se procesan en el backend; el análisis histórico no constituye un punto de O1.</p>
        </>
      )}
    </section>
  );
}
