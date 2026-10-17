import { useMemo, useState } from "react";

/** Presentación para clientes: lectura sin IA, basada exclusivamente en análisis ya guardados. */
type Clasificacion = {
  contenido_id: string;
  valoracion_dirigida?: string;
  destinatario?: string | null;
  fundamento_valoracion?: string;
};

type Referencia = { autor_publico?: string; fecha_comentario?: string; posicion_captura?: number };
type Hallazgo = {
  _hallazgo_id?: string;
  etiqueta?: string;
  evidencias?: Array<{ contenido_id: string }>;
  descripciones_observadas?: string[];
};
type Conclusion = { titulo?: string; conclusion?: string; contenido_ids?: string[] };

export type InformeObservatorioFuente = {
  captura_id: string;
  ejecucion_referencia: string;
  incorporacion_postgresql?: boolean;
  fecha_publicacion?: string | null;
  plataforma?: string;
  total_analizados: number;
  clasificaciones: Clasificacion[];
  referencias_por_contenido_id?: Record<string, Referencia>;
  evidencias_originales?: Record<string, { texto?: string; autor?: string; fecha?: string }>;
  resultado_semantico?: {
    hallazgos?: Record<string, Hallazgo[]>;
    lectura_analitica?: {
      sintesis_general?: string;
      conclusiones?: Conclusion[];
      advertencias?: string[];
    };
  };
};

export type CorteInformeCliente = {
  id: string;
  numero_corte: number;
  estado: string;
  fecha_desde: string;
  fecha_hasta: string;
  marco_snapshot?: { marco_observacion?: string };
};

export type CapturaInformeCliente = {
  captura_id: string;
  identidad_publicacion?: string | null;
  metricas_interaccion?: {
    interacciones_por_nivel?: Record<string, { intervenciones?: number; reacciones_observadas?: number }>;
  } | null;
};

type Props = {
  nombreObservacion: string;
  corte?: CorteInformeCliente;
  informes: InformeObservatorioFuente[];
  capturas: CapturaInformeCliente[];
  cargando: boolean;
  error?: string | null;
};

const estilo = {
  tarjeta: { padding: 18, border: "1px solid #dbe3ed", borderRadius: 12, background: "#fff" },
  suave: { color: "#475569", fontSize: 13 },
} as const;

function normalizar(s: string): string {
  return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim().toLocaleLowerCase("es");
}

function etiquetaSentimiento(valor?: string) {
  const etiqueta = normalizar(valor || "").toUpperCase();
  return ["POSITIVO", "NEGATIVO", "NEUTRO", "MIXTO", "INDETERMINABLE"].includes(etiqueta)
    ? etiqueta : "SIN_CLASIFICAR";
}

function fechaLegible(fecha?: string | null): string {
  if (!fecha) return "Sin fecha de publicación determinada";
  const corta = fecha.slice(0, 10);
  const partes = corta.split("-");
  return partes.length === 3 ? `${partes[2]}/${partes[1]}/${partes[0]}` : fecha;
}

export function InformeObservatorioCliente({ nombreObservacion, corte, informes, capturas, cargando, error }: Props) {
  const [filtroValoracion, setFiltroValoracion] = useState("TODAS");
  const [filtroDestinatario, setFiltroDestinatario] = useState("TODOS");
  const [filtroPublicacion, setFiltroPublicacion] = useState("TODAS");
  const [busqueda, setBusqueda] = useState("");

  const marco = corte?.marco_snapshot?.marco_observacion?.trim() || "";
  const registros = useMemo(() => informes.flatMap(informe => (informe.clasificaciones || []).map(c => {
    const original = informe.evidencias_originales?.[c.contenido_id];
    const ref = informe.referencias_por_contenido_id?.[c.contenido_id];
    return {
      ...c,
      idUnico: `${informe.captura_id}:${c.contenido_id}`,
      capturaId: informe.captura_id,
      plataforma: informe.plataforma || "Fuente social",
      fechaPublicacion: informe.fecha_publicacion,
      fechaIntervencion: ref?.fecha_comentario || original?.fecha || "",
      autor: ref?.autor_publico || original?.autor || "No recuperado",
      texto: original?.texto || "",
      valoracion: etiquetaSentimiento(c.valoracion_dirigida),
      destinatarioNormalizado: (c.destinatario || "").trim() || "Sin destinatario identificado",
    };
  })), [informes]);

  const estadisticas = useMemo(() => {
    const conteo = new Map<string, number>();
    for (const r of registros) conteo.set(r.valoracion, (conteo.get(r.valoracion) || 0) + 1);
    return conteo;
  }, [registros]);

  // Identidad principal: se elimina solamente el subtítulo visual,
  // por ejemplo "Mina Clavero — Destino turístico".
  const identidadPrincipal = nombreObservacion
    .split(/\s+[—–]\s+/)[0]
    .trim();

  const registrosIdentidad = useMemo(
    () => registros.filter(
      r => normalizar(r.destinatarioNormalizado) === normalizar(identidadPrincipal)
    ),
    [registros, identidadPrincipal]
  );

  const estadisticasIdentidad = useMemo(() => {
    const conteo = new Map<string, number>();
    for (const r of registrosIdentidad) {
      conteo.set(r.valoracion, (conteo.get(r.valoracion) || 0) + 1);
    }
    return conteo;
  }, [registrosIdentidad]);

  const totalIdentidad = registrosIdentidad.length;
  const porcentajeIdentidad = registros.length
    ? (totalIdentidad / registros.length) * 100
    : 0;

  const destinatarios = useMemo(() => [...new Set(registros.map(r => r.destinatarioNormalizado))].sort((a, b) => a.localeCompare(b, "es")), [registros]);
  const principalesDestinatarios = useMemo(() => {
    const conteo = new Map<string, number>();
    for (const r of registros) conteo.set(r.destinatarioNormalizado, (conteo.get(r.destinatarioNormalizado) || 0) + 1);
    return [...conteo.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
  }, [registros]);

  const temas = useMemo(() => informes.flatMap(informe => (informe.resultado_semantico?.hallazgos?.temas || []).map(h => ({
    ...h, capturaId: informe.captura_id,
    cantidad: new Set((h.evidencias || []).map(e => e.contenido_id)).size,
  }))).sort((a, b) => b.cantidad - a.cantidad), [informes]);

  const filtrados = useMemo(() => registros.filter(r =>
    (filtroValoracion === "TODAS" || r.valoracion === filtroValoracion) &&
    (filtroDestinatario === "TODOS" || r.destinatarioNormalizado === filtroDestinatario) &&
    (filtroPublicacion === "TODAS" || r.capturaId === filtroPublicacion) &&
    (!busqueda.trim() || normalizar(`${r.texto} ${r.fundamento_valoracion || ""} ${r.destinatarioNormalizado}`).includes(normalizar(busqueda)))
  ), [registros, filtroValoracion, filtroDestinatario, filtroPublicacion, busqueda]);

  const total = registros.length;
  const preguntasMarco = useMemo(() => (marco.match(/[^\n¿?]*¿[^?\n]+\?/g) || []).map(p => p.trim()).slice(0, 12), [marco]);
  const recuentoFuentes = new Set(informes.map(i => i.captura_id)).size;

  const imprimir = () => window.print();
  const estilosImpresion = `
    @media print {
      nav, aside, header, button, select, input, .datos-cliente-filtros { display: none !important; }
      .datos-informe-cliente { color: #111827 !important; background: #fff !important; }
      .datos-informe-cliente section, .datos-informe-cliente article { break-inside: avoid; }
      .datos-informe-cliente details { display: none; }
    }
  `;

  if (!corte) return <section className="dashboard-section"><p>No se encontró el corte seleccionado.</p></section>;

  return (
    <section className="datos-informe-cliente" style={{ maxWidth: 1120, margin: "0 auto", color: "#14263d" }}>
      <style>{estilosImpresion}</style>
      <div style={{ ...estilo.tarjeta, background: "linear-gradient(125deg, #f1f6ff, #fff)", marginBottom: 20 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <p style={{ ...estilo.suave, fontWeight: 700, letterSpacing: 1 }}>DATOS · OBSERVATORIO DIGITAL</p>
            <h1 style={{ margin: "8px 0" }}>{nombreObservacion}</h1>
            <p style={{ margin: 0 }}>Informe de observación · Corte O{corte.numero_corte}</p>
            <p style={estilo.suave}>Del {fechaLegible(corte.fecha_desde)} al {fechaLegible(corte.fecha_hasta)} · Estado {corte.estado}</p>
          </div>
          <button onClick={imprimir} type="button" style={{ alignSelf: "start", padding: "9px 15px", cursor: "pointer" }}>Imprimir / Guardar PDF</button>
        </div>
        <p style={{ ...estilo.suave, marginBottom: 0 }}>Resultados de las fuentes efectivamente incorporadas al corte. No constituye una encuesta representativa ni un índice automático de reputación.</p>
      </div>

      {cargando ? <p role="status">Recuperando las evidencias del informe…</p> : error ? <p role="alert">{error}</p> : <>
        <section style={{ marginBottom: 22 }}>
          <h2>1. Qué permite responder el Marco</h2>
          {marco ? <details style={estilo.tarjeta}><summary style={{ cursor: "pointer", fontWeight: 700 }}>Consultar Marco de Observación congelado</summary><p style={{ whiteSpace: "pre-wrap", lineHeight: 1.65 }}>{marco}</p></details>
            : <p role="alert">El corte no contiene un Marco recuperable. No se emiten conclusiones específicas de identidad.</p>}
          {preguntasMarco.length > 0 && <div style={{ ...estilo.tarjeta, marginTop: 12 }}><strong>Preguntas que orientan este informe</strong><ul>{preguntasMarco.map((p, i) => <li key={i} style={{ marginTop: 7 }}>{p}</li>)}</ul></div>}
          <p style={estilo.suave}>Las preguntas del Marco delimitan la interpretación. Las categorías mostradas provienen de la evidencia; no se generan nuevas clasificaciones.</p>
        </section>

        <section style={{ marginBottom: 22 }}>
          <div style={{ ...estilo.tarjeta, marginBottom: 18 }}>
            <h3 style={{ marginTop: 0 }}>
              Destinatario explícito de las intervenciones
            </h3>

            <div style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexWrap: "wrap",
              gap: 28
            }}>
              <div
                role="img"
                aria-label={`${totalIdentidad} de ${total} intervenciones dirigidas explícitamente a ${identidadPrincipal}`}
                style={{
                  width: 190,
                  height: 190,
                  borderRadius: "50%",
                  background: `conic-gradient(
                    #315fa8 0% ${porcentajeIdentidad}%,
                    #dbe3ed ${porcentajeIdentidad}% 100%
                  )`,
                  display: "grid",
                  placeItems: "center"
                }}
              >
                <div style={{
                  width: 125,
                  height: 125,
                  borderRadius: "50%",
                  background: "#fff",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  alignItems: "center"
                }}>
                  <strong style={{ fontSize: 28 }}>
                    {porcentajeIdentidad.toFixed(1)}%
                  </strong>
                  <small>Destinatario explícito</small>
                </div>
              </div>

              <div style={{ lineHeight: 2 }}>
                <div>
                  <strong style={{ color: "#315fa8" }}>
                    {totalIdentidad}
                  </strong>
                  {" "}dirigidas a {identidadPrincipal}
                </div>
                <div>
                  <strong>{total - totalIdentidad}</strong>
                  {" "}con otro destinatario o sin identificar
                </div>
                <div>
                  <strong>{total}</strong>
                  {" "}intervenciones clasificadas
                </div>
              </div>
            </div>

            <p style={estilo.suave}>
              Esta distribución representa destinatarios explícitos, no una
              clasificación definitiva de pertinencia al Marco. Una intervención
              sobre turismo, alojamiento o experiencias del destino puede ser
              pertinente aunque tenga otro destinatario o ninguno identificado.
            </p>
          </div>          
          <h2>2. Resumen ejecutivo y cobertura</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 12 }}>
            {[
              ["Publicaciones analizadas", String(recuentoFuentes)],
              ["Intervenciones clasificadas", total.toLocaleString("es-AR")],
              ["Capturas registradas", String(capturas.length)],
              ["Hallazgos temáticos", String(temas.length)],
            ].map(([titulo, valor]) => <div key={titulo} style={estilo.tarjeta}><div style={estilo.suave}>{titulo}</div><strong style={{ fontSize: 29 }}>{valor}</strong></div>)}
          </div>
          {informes.length === 0 ? <p>Este corte no tiene análisis incorporados que puedan sustentar un informe interpretativo.</p> :
            <div style={{ display: "grid", gap: 12, marginTop: 15 }}>
              {informes.map(informe => <article key={informe.captura_id} style={estilo.tarjeta}>
                <strong>{informe.plataforma || "Fuente social"} · Publicación del {fechaLegible(informe.fecha_publicacion)}</strong>
                <p style={{ lineHeight: 1.65 }}>{informe.resultado_semantico?.lectura_analitica?.sintesis_general || "No hay síntesis interpretativa disponible para esta publicación."}</p>
                <small style={estilo.suave}>Síntesis guardada del análisis de esta publicación; no es una conclusión global de todo el destino o identidad.</small>
              </article>)}
            </div>}
        </section>

        <section style={{ marginBottom: 22 }}>
          <h2>3. Valoraciones y destinatarios</h2>
          <div style={{
            ...estilo.tarjeta,
            marginBottom: 15,
            borderLeft: "5px solid #315fa8"
          }}>
            <h3 style={{ marginTop: 0 }}>
              Valoraciones dirigidas a {identidadPrincipal}
            </h3>

            <p style={estilo.suave}>
              {totalIdentidad} intervenciones con destinatario explícito.
              Los porcentajes se calculan exclusivamente sobre este conjunto.
            </p>

            {totalIdentidad === 0 ? (
              <p>No hay valoraciones con destinatario explícito identificado.</p>
            ) : (
              <div style={{ display: "grid", gap: 12 }}>
                {["POSITIVO", "NEGATIVO", "NEUTRO", "MIXTO", "INDETERMINABLE", "SIN_CLASIFICAR"].map(tipo => {
                  const cantidad = estadisticasIdentidad.get(tipo) || 0;
                  if (!cantidad) return null;

                  const porcentaje = cantidad * 100 / totalIdentidad;

                  return (
                    <div key={tipo}>
                      <div style={{
                        display: "flex",
                        justifyContent: "space-between"
                      }}>
                        <strong>{tipo}</strong>
                        <span>{cantidad} · {porcentaje.toFixed(1)}%</span>
                      </div>
                      <div style={{
                        height: 10,
                        background: "#e6edf5",
                        borderRadius: 6
                      }}>
                        <div style={{
                          width: `${porcentaje}%`,
                          height: 10,
                          background: "#315fa8",
                          borderRadius: 6
                        }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>          
          <p style={estilo.suave}>Estos valores describen clasificaciones de intervenciones recuperadas, dirigidas a distintos actores. No representan automáticamente el posicionamiento de {nombreObservacion}.</p>
          <div style={{ ...estilo.tarjeta, display: "grid", gap: 12 }}>
            {["NEGATIVO", "INDETERMINABLE", "POSITIVO", "NEUTRO", "MIXTO", "SIN_CLASIFICAR"].map(tipo => {
              const cantidad = estadisticas.get(tipo) || 0;
              if (cantidad === 0) return null;
              return <div key={tipo}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}><strong style={{ fontSize: 13 }}>{tipo}</strong><span>{cantidad} · {total ? (cantidad * 100 / total).toFixed(1) : "0"}%</span></div>
                <div style={{ height: 10, background: "#e6edf5", borderRadius: 7 }}><div style={{ height: 10, borderRadius: 7, background: "#315fa8", width: `${total ? (cantidad / total) * 100 : 0}%` }} /></div>
              </div>;
            })}
          </div>
          <h3>¿A quién se dirigen las valoraciones?</h3>
          <div style={estilo.tarjeta}>
            {principalesDestinatarios.length === 0 ? <p>No hay destinatarios identificados.</p> : principalesDestinatarios.map(([nombre, cantidad]) =>
              <div key={nombre} style={{ display: "flex", justifyContent: "space-between", gap: 12, padding: "8px 0", borderBottom: "1px solid #eef2f7" }}><span>{nombre}</span><strong>{cantidad}</strong></div>)}
          </div>
          <p style={estilo.suave}>No se fusionan etiquetas semánticamente parecidas sin una relación validada. «Sin destinatario identificado» no equivale a la identidad observada.</p>
        </section>

        <section style={{ marginBottom: 22 }}>
          <h2>4. Temas presentes en las conversaciones</h2>
          <p style={estilo.suave}>Hallazgos originales del motor, no categorías consolidadas entre publicaciones. Una intervención puede respaldar más de un tema.</p>
          <div style={{ ...estilo.tarjeta, display: "grid", gap: 12 }}>
            {temas.length === 0 ? <p>No existen hallazgos temáticos guardados para estas publicaciones.</p> : temas.slice(0, 10).map((tema, idx) => <div key={`${tema.capturaId}-${tema._hallazgo_id || idx}`}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}><span>{tema.etiqueta || "Tema sin etiqueta"}</span><strong>{tema.cantidad}</strong></div>
              <div style={{ background: "#e6edf5", height: 9, borderRadius: 6 }}><div style={{ width: `${100 * tema.cantidad / Math.max(1, temas[0]?.cantidad || 1)}%`, background: "#315fa8", height: 9, borderRadius: 6 }} /></div>
              <details><summary style={{ ...estilo.suave, cursor: "pointer" }}>Descripción y evidencia</summary>
                <p>{(tema.descripciones_observadas || []).join(" · ") || "Sin descripción adicional"}</p>
                <p style={estilo.suave}>Referencias: {(tema.evidencias || []).map(e => e.contenido_id).join(" · ") || "No disponibles"}</p>
              </details>
            </div>)}
            {temas.length > 10 && <p style={estilo.suave}>Hay {temas.length - 10} hallazgos adicionales disponibles en «Consultar análisis del corte».</p>}
          </div>
        </section>

        <section style={{ marginBottom: 22 }}>
          <h2>5. Conclusiones respaldadas y límites</h2>
          {informes.flatMap(i => (i.resultado_semantico?.lectura_analitica?.conclusiones || []).map((c, idx) => ({ ...c, clave: `${i.captura_id}-${idx}`, fuente: fechaLegible(i.fecha_publicacion) }))).length === 0 ?
            <p>No hay conclusiones documentadas disponibles. Se muestran los hallazgos y sus límites, sin producir nuevas afirmaciones.</p> :
            <div style={{ display: "grid", gap: 12 }}>
              {informes.flatMap(i => (i.resultado_semantico?.lectura_analitica?.conclusiones || []).map((c, idx) => ({ ...c, clave: `${i.captura_id}-${idx}`, fuente: fechaLegible(i.fecha_publicacion) }))).map(c =>
                <article key={c.clave} style={estilo.tarjeta}><strong>{c.titulo || "Hallazgo interpretativo"}</strong><p style={{ lineHeight: 1.6 }}>{c.conclusion || "Sin texto de conclusión"}</p><small style={estilo.suave}>Publicación {c.fuente} · {(c.contenido_ids || []).length} referencia(s) declaradas por el análisis</small></article>)}
            </div>}
          <p style={{ ...estilo.suave, marginTop: 13 }}>No se infiere una tendencia temporal de posicionamiento desde dos publicaciones o capturas repetidas. Las fechas declaradas por operador conservan esa condición.</p>
        </section>

        <section style={{ marginBottom: 22 }}>
          <h2>6. Evidencias consultables</h2>
          <p style={estilo.suave}>Filtros sobre las intervenciones efectivamente clasificadas. «Sin texto disponible» significa que el contrato no entregó el original en esta consulta.</p>
          <div className="datos-cliente-filtros" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, marginBottom: 14 }}>
            <label>Valoración<select value={filtroValoracion} onChange={e => setFiltroValoracion(e.target.value)} style={{ display: "block", width: "100%", padding: 8 }}><option value="TODAS">Todas</option>{[...estadisticas.keys()].map(v => <option key={v} value={v}>{v}</option>)}</select></label>
            <label>Destinatario<select value={filtroDestinatario} onChange={e => setFiltroDestinatario(e.target.value)} style={{ display: "block", width: "100%", padding: 8 }}><option value="TODOS">Todos</option>{destinatarios.map(d => <option key={d} value={d}>{d}</option>)}</select></label>
            <label>Publicación<select value={filtroPublicacion} onChange={e => setFiltroPublicacion(e.target.value)} style={{ display: "block", width: "100%", padding: 8 }}><option value="TODAS">Todas</option>{informes.map(i => <option key={i.captura_id} value={i.captura_id}>{i.plataforma || "Fuente"} · {fechaLegible(i.fecha_publicacion)}</option>)}</select></label>
            <label>Buscar texto<input value={busqueda} onChange={e => setBusqueda(e.target.value)} placeholder="Texto, destinatario, fundamento…" style={{ display: "block", width: "100%", boxSizing: "border-box", padding: 8 }} /></label>
          </div>
          <p role="status" style={estilo.suave}>{filtrados.length} de {total} intervenciones coinciden con los filtros. Se muestran como máximo 50 por página visual.</p>
          <div style={{ display: "grid", gap: 9 }}>
            {filtrados.slice(0, 50).map(r => <article key={r.idUnico} style={estilo.tarjeta}>
              <strong>{r.valoracion}</strong> · {r.destinatarioNormalizado}
              <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{r.texto || "Texto original no disponible en esta consulta"}</p>
              <small style={estilo.suave}>{r.plataforma} · {fechaLegible(r.fechaPublicacion)} · Intervención: {r.fechaIntervencion || "Fecha no recuperada"} · Autor: {r.autor}</small>
              {r.fundamento_valoracion && <details><summary style={{ cursor: "pointer", marginTop: 8 }}>Fundamento de clasificación</summary><p>{r.fundamento_valoracion}</p></details>}
            </article>)}
            {filtrados.length === 0 && <p>No hay evidencias que coincidan con estos filtros.</p>}
            {filtrados.length > 50 && <p style={estilo.suave}>Para consultar las restantes {filtrados.length - 50} intervenciones, precisá los filtros o utilizá la vista técnica completa.</p>}
          </div>
        </section>
        <p style={{ ...estilo.suave, borderTop: "1px solid #dbe3ed", paddingTop: 14 }}>Metodología: cobertura parcial de capturas sociales; sin representatividad estadística. Los originales, clasificaciones y hallazgos se obtienen de los análisis guardados; este componente no llama al motor semántico ni incorpora nuevos datos.</p>
      </>}
    </section>
  );
}
