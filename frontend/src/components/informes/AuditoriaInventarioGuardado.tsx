import { useState } from "react";
import {
  consultarEvolucionMetricasDigitales,
  type EvolucionMetricasDigitales,
  type RespuestaBusquedaDigital,
} from "../../api/busquedaDigital";

const TAMANO_PAGINA = 25;
const INDICADORES = [
  ["me_gusta", "Me gusta o reacciones"], ["comentarios", "Comentarios"],
  ["compartidos", "Compartidos"], ["visualizaciones", "Visualizaciones"],
] as const;

function normalizar(texto: string) {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function enlacePublico(url: string) {
  try {
    return ["http:", "https:"].includes(new URL(url).protocol);
  } catch {
    return false;
  }
}

type Props = { inventario: RespuestaBusquedaDigital; token: string; onCerrar: () => void };

export function AuditoriaInventarioGuardado({ inventario, token, onCerrar }: Props) {
  const [texto, setTexto] = useState("");
  const [fuente, setFuente] = useState("");
  const [admision, setAdmision] = useState("");
  const [filtroAcreditacion, setFiltroAcreditacion] = useState("");
  const [documentacion, setDocumentacion] = useState("");
  const [pagina, setPagina] = useState(0);
  const [metricas, setMetricas] = useState<Record<string, EvolucionMetricasDigitales>>({});
  const [cargandoUrl, setCargandoUrl] = useState<string | null>(null);
  const [error, setError] = useState<{ url: string; mensaje: string } | null>(null);
  const filas = inventario.resultados;
  const admitidas = filas.filter((f) => f.admitido_analisis === true).length;
  const noAdmitidas = filas.filter((f) => f.admitido_analisis === false).length;
  const acreditadas = filas.filter((f) => f.auditoria_guardada?.acreditacion_documental?.estado === "ADMITIDO_CONTEXTUAL").length;
  const plataformas = [...new Set(filas.map((f) => f.plataforma || "Sin plataforma"))].sort();
  const filtradas = filas.filter((f) => {
    const doc = f.auditoria_guardada?.acreditacion_documental?.documento_acreditacion;
    const extras = f.auditoria_guardada?.documentacion_complementaria ?? [];
    const acreditada = f.auditoria_guardada?.acreditacion_documental?.estado === "ADMITIDO_CONTEXTUAL";
    const decision = f.admitido_analisis === true ? "SI" : f.admitido_analisis === false ? "NO" : "DESCONOCIDA";
    return (!fuente || fuente === (f.plataforma || "Sin plataforma"))
      && (!admision || decision === admision)
      && (!filtroAcreditacion || acreditada === (filtroAcreditacion === "SI"))
      && (!documentacion || Boolean(doc?.contenido || f.contenido || extras.some((e) => e.contenido)) === (documentacion === "SI"))
      && normalizar([f.url, f.titulo, f.descripcion, f.contenido, doc?.titulo, doc?.descripcion, doc?.contenido,
        ...extras.flatMap((e) => [e.titulo, e.descripcion, e.contenido])].join(" "))
        .includes(normalizar(texto.trim()));
  });
  const paginas = Math.max(1, Math.ceil(filtradas.length / TAMANO_PAGINA));
  const actual = Math.min(pagina, paginas - 1);
  const visibles = filtradas.slice(actual * TAMANO_PAGINA, (actual + 1) * TAMANO_PAGINA);
  const periodo = inventario.metadata_busqueda?.periodo_original;

  async function cargarMetricas(url: string) {
    setCargandoUrl(url);
    setError(null);
    try {
      const lectura = await consultarEvolucionMetricasDigitales(url, token);
      setMetricas((previas) => ({ ...previas, [url]: lectura }));
    } catch (err) {
      setError({ url, mensaje: err instanceof Error ? err.message : "Lectura guardada no disponible." });
    } finally {
      setCargandoUrl(null);
    }
  }

  return (
    <section className="dashboard-section" aria-label="Auditoría de evidencias guardadas">
      <h2>Auditoría de evidencias guardadas</h2>
      <button type="button" onClick={onCerrar}>Cerrar auditoría</button>
      <p>{inventario.consulta}</p>
      {periodo && <p>Período original {periodo.desde} a {periodo.hasta}</p>}
      <p>{filas.length} registros · {admitidas} admitidos · {noAdmitidas} no admitidos · {acreditadas} acreditaciones documentales</p>
      {filas.length > admitidas + noAdmitidas && <p>Decisión de admisión sin registro para {filas.length - admitidas - noAdmitidas} filas.</p>}
      <label>Buscar publicaciones <input value={texto} onChange={(e) => { setTexto(e.target.value); setPagina(0); }} /></label>
      <label>Plataforma <select value={fuente} onChange={(e) => { setFuente(e.target.value); setPagina(0); }}>
        <option value="">Todas</option>
        {plataformas.map((p) => <option key={p}>{p}</option>)}
      </select></label>
      <label>Admisión <select value={admision} onChange={(e) => { setAdmision(e.target.value); setPagina(0); }}>
        <option value="">Todas</option><option value="SI">Admitidas</option><option value="NO">No admitidas</option><option value="DESCONOCIDA">Decisión desconocida</option>
      </select></label>
      <label>Acreditación vigente <select value={filtroAcreditacion} onChange={(e) => { setFiltroAcreditacion(e.target.value); setPagina(0); }}>
        <option value="">Todas</option><option value="SI">Con acreditación</option><option value="NO">Sin acreditación</option>
      </select></label>
      <label>Contenido guardado <select value={documentacion} onChange={(e) => { setDocumentacion(e.target.value); setPagina(0); }}>
        <option value="">Todos</option><option value="SI">Con contenido</option><option value="NO">Sin contenido</option>
      </select></label>
      <p role="status">{filtradas.length} coincidencias · página {actual + 1} de {paginas}</p>
      {!filtradas.length && <p>No hay publicaciones para mostrar.</p>}
      {visibles.map((f) => {
        const auditoria = f.auditoria_guardada;
        const acreditacion = auditoria?.acreditacion_documental;
        const doc = acreditacion?.documento_acreditacion;
        const lectura = metricas[f.url];
        const evaluacion = auditoria?.evaluacion_registrada;
        const decision = f.admitido_analisis === true ? "Admitida" : f.admitido_analisis === false ? "No admitida" : "Decisión desconocida";
        return (
          <details key={f.url}>
            <summary>{f.titulo || f.url} · {f.plataforma || "Sin plataforma"}
              {f.publicado_en && ` · ${f.publicado_en}`} · {decision}
              {acreditacion?.estado === "ADMITIDO_CONTEXTUAL" && " · Acreditación vigente"}
            </summary>
            {enlacePublico(f.url) && <a href={f.url} target="_blank" rel="noreferrer">Abrir URL original</a>}
            <h3>Documentación original guardada</h3>
            <p>{f.titulo || "Sin título guardado"}</p>
            <p>{f.descripcion || "Sin descripción guardada"}</p>
            <p style={{ whiteSpace: "pre-wrap" }}>{f.contenido || "Sin contenido guardado"}</p>
            <p>Procedencia documental {f.procedencia_documental || "sin registro"}</p>
            {auditoria?.documentacion_complementaria?.map((extra) => (
              <div key={extra.origen}>
                <h4>Proyección guardada · {extra.origen}</h4>
                {extra.publicado_en && <p>{extra.publicado_en}</p>}
                {extra.titulo && <p>{extra.titulo}</p>}
                {extra.descripcion && <p>{extra.descripcion}</p>}
                {extra.contenido && <p style={{ whiteSpace: "pre-wrap" }}>{extra.contenido}</p>}
                {extra.procedencia_documental && <p>{extra.procedencia_documental}</p>}
              </div>
            ))}
            <h3>Documento de acreditación vigente</h3>
            {doc ? <>
              {doc.titulo && <p>{doc.titulo}</p>}
              {doc.descripcion && <p>{doc.descripcion}</p>}
              {doc.contenido && <p style={{ whiteSpace: "pre-wrap" }}>{doc.contenido}</p>}
              <p>{[acreditacion?.motivo, acreditacion?.relacion, acreditacion?.territorio, doc.procedencia, acreditacion?.evaluado_en].filter(Boolean).join(" · ")}</p>
            </> : <p>Sin acreditación vigente registrada</p>}
            <dl>
              <dt>Fundamento de la admisión guardada</dt>
              <dd>{auditoria?.conflicto_admision ? "Proyecciones guardadas contradictorias" : auditoria?.motivo_admision || "Sin fundamento guardado"}</dd>
              {auditoria?.conflicto_admision && auditoria.motivo_auditoria &&
                <dd>Fundamento en la proyección de auditoría · {auditoria.motivo_auditoria}</dd>}
              <dt>Estado documental</dt>
              <dd>{doc ? "Documento de acreditación guardado" : f.contenido ? "Contenido guardado" : "Sin estado de recuperación persistido"}</dd>
              <dt>Última evaluación registrada</dt>
              <dd>{evaluacion ? [evaluacion.estado_nuevo, evaluacion.motivo, evaluacion.registrado_en].filter(Boolean).join(" · ") : "Sin registro"}</dd>
              <dt>Entidad, contexto y territorio registrados</dt>
              <dd>{[evaluacion?.entidad, evaluacion?.relacion, evaluacion?.territorio].map((valor) => valor || "Sin registro").join(" · ")}</dd>
              <dt>Identificador técnico de la URL</dt><dd>{auditoria?.identificador_tecnico_url || "Sin identificador disponible"}</dd>
              <dt>Inclusión en el Flash original</dt><dd>{auditoria?.incluida_flash == null ? "Sin registro persistido" : auditoria.incluida_flash ? "Incluida" : "No incluida"}</dd>
            </dl>
            {!lectura && <button type="button" disabled={cargandoUrl !== null} onClick={() => void cargarMetricas(f.url)}>Consultar métricas guardadas</button>}
            {error?.url === f.url && <p role="alert">{error.mensaje}</p>}
            {lectura && <>
              <h3>Últimas lecturas históricas guardadas</h3>
              <dl>{INDICADORES.map(([id, etiqueta]) => {
                const serie = lectura.series[id] ?? [];
                const tecnica = lectura.series_tecnicas[id] ?? [];
                const lecturaHistorica = serie[serie.length - 1];
                const lecturaTecnica = tecnica[tecnica.length - 1];
                return <div key={id}>
                  <dt>{etiqueta}</dt>
                  <dd>{lecturaHistorica?.valor ?? "N/D"}{lecturaHistorica?.fecha && ` · ${lecturaHistorica.fecha}`}{lecturaHistorica?.fuente && ` · ${lecturaHistorica.fuente}`}</dd>
                  <dd>Lectura técnica {lecturaTecnica?.valor ?? "N/D"}{lecturaTecnica?.fecha && ` · ${lecturaTecnica.fecha}`}{lecturaTecnica?.fuente && ` · ${lecturaTecnica.fuente}`}</dd>
                </div>;
              })}</dl>
            </>}
          </details>
        );
      })}
      <button type="button" disabled={!actual} onClick={() => setPagina(actual - 1)}>Anterior</button>
      <button type="button" disabled={actual + 1 >= paginas} onClick={() => setPagina(actual + 1)}>Siguiente</button>
    </section>
  );
}
