// frontend/src/pages/BusquedaDigitalPage.tsx

import { InformeFlash } from "../components/informes/InformeFlash";
import { AuditoriaInventarioGuardado } from "../components/informes/AuditoriaInventarioGuardado";
import { InventarioFlash } from "../components/informes/InventarioFlash";
import { InformeIndiceExterno } from "../components/informes/InformeIndiceExterno";
import { HistorialInvestigaciones } from "../components/informes/HistorialInvestigaciones";

import { useEffect, useState } from "react";
import {
  abrirIndiceExterno,
  actualizarIndiceExterno,
  listarIndicesExternos,
  type EjecucionIndiceExterno,
} from "../api/historialIndicesExternos";

import "../styles/informe-flash.css";
import {
  buscarDigital,
  coordinarInventarioDigital,
  importarIndiceExterno,
  type InformeFlashIndiceExterno,  
  type ResultadoCoordinacionDigital,
  consultarMetricasDigitales,
  type MetricasDigitales,
  type RespuestaBusquedaDigital,
  consultarHistoricoMetricasDigitales,
  type HistorialMetricasDigitales,  
} from "../api/busquedaDigital";

import {
  contarMetrica,
  obtenerLecturasFlash,
} from "../components/informes/calculosMetricasFlash";

type BusquedaDigitalPageProps = {
  token: string;
  onVolver: () => void;
};

function SeguimientoMetricas({
  url, token, plataforma, onMetricas,
}: {
  url: string;
  token: string;
  plataforma: "INSTAGRAM" | "FACEBOOK";
  onMetricas: (url: string, datos: MetricasDigitales) => void;
}) {
  const [metricas, setMetricas] = useState<MetricasDigitales | null>(null);
  const [consultando, setConsultando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function consultar(actualizar: boolean) {
    if (consultando) return;
    setConsultando(true);
    setError(null);
    try {
      const datos = await consultarMetricasDigitales(url, token, actualizar);
      setMetricas(datos);
      onMetricas(url, datos);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron recuperar las métricas.");
      // La lectura anterior permanece visible; la caché del backend no se elimina.
    } finally {
      setConsultando(false);
    }
  }

  return (
    <div style={{ marginTop: 12 }}>
      <button type="button" disabled={consultando} onClick={() => void consultar(false)}>
        {consultando ? "Consultando..." : "Consultar métricas guardadas o disponibles"}
      </button>{" "}
      <button type="button" disabled={consultando} onClick={() => void consultar(true)}>
        Actualizar métricas ahora
      </button>
      {metricas && (
        <div style={{ marginTop: 12, padding: 16, border: "1px solid #ddd", borderRadius: 8 }}>
          <strong>{plataforma === "INSTAGRAM" ? "Instagram" : "Facebook"} · {metricas.autor ? `@${metricas.autor}` : "Autor no identificado"}</strong>
          <p>Me gusta/reacciones: {metricas.me_gusta == null ? "No disponible" : `${metricas.me_gusta_aproximado ? "≈" : ""}${metricas.me_gusta.toLocaleString("es-AR")}`}</p>
          <p>Comentarios: {metricas.comentarios == null ? "No disponible" : `${metricas.comentarios_aproximado ? "≈" : ""}${metricas.comentarios.toLocaleString("es-AR")}`}</p>
          {plataforma === "FACEBOOK" && <p>Compartidos: {metricas.compartidos == null ? "No disponible" : metricas.compartidos.toLocaleString("es-AR")}</p>}
          <small>Lectura: {metricas.recuperado_en ? new Date(metricas.recuperado_en).toLocaleString("es-AR") : "No disponible"} · {metricas.origen_datos === "GUARDADOS" ? "Datos guardados" : "Nueva adquisición"} · Fuente: {metricas.fuente}</small>
        </div>
      )}
      {error && <p role="alert" style={{ color: "#b42318" }}>{error}{metricas ? " Se conservan los datos anteriores." : " El enlace sigue disponible para exportación."}</p>}
    </div>
  );
}

// function esPublicacionInstagram(direccion: string): boolean {
//   try {
//     const url = new URL(direccion);
//     return (
//       ["instagram.com", "www.instagram.com"].includes(
//         url.hostname.toLowerCase(),
//       ) && /^\/(p|reel)\/[^/]+\/?$/.test(url.pathname)
//     );
//   } catch {
//     return false;
//   }
// }

function esPublicacionFacebook(direccion: string): boolean {
  try {
    const url = new URL(direccion);
    if (
      url.protocol !== "https:" ||
      ![
        "facebook.com",
        "www.facebook.com",
        "m.facebook.com",
        "web.facebook.com",
      ].includes(url.hostname.toLowerCase())
    )
      return false;
    const segmentos = url.pathname.split("/").filter(Boolean);
    if (segmentos[0] === "watch")
      return /^\d+$/.test(url.searchParams.get("v") ?? "");
    if (segmentos[0] === "reel" && segmentos.length === 2)
      return /^\d+$/.test(segmentos[1]);
    if (segmentos[0] === "permalink.php")
      return /^\d+$/.test(url.searchParams.get("story_fbid") ?? "");
    const posts = segmentos.indexOf("posts");
    if (posts >= 0)
      return (
        segmentos.length - posts >= 2 &&
        /^\d+$/.test(segmentos[segmentos.length - 1])
      );
    const videos = segmentos.indexOf("videos");
    return (
      videos >= 0 &&
      segmentos.length - videos >= 2 &&
      /^\d+$/.test(segmentos[segmentos.length - 1])
    );
  } catch {
    return false;
  }
}

// Un perfil es una cuenta candidata, no una identidad verificada.
function esPerfilSocial(direccion: string): boolean {
  try {
    const u = new URL(direccion);
    const host = u.hostname.toLowerCase();
    const partes = u.pathname.split("/").filter(Boolean);
    if (host === "instagram.com" || host === "www.instagram.com") {
      return partes.length === 1 && !["p", "reel", "stories", "explore", "accounts"].includes(partes[0]);
    }
    if (host === "x.com" || host === "www.x.com" || host === "twitter.com" || host === "www.twitter.com") {
      return partes.length === 1 && !["home", "search", "explore", "i", "intent"].includes(partes[0]);
    }
    if (host === "youtube.com" || host === "www.youtube.com") {
      return partes.length === 1 && (partes[0].startsWith("@") || partes[0] === "channel");
    }
    if (host === "facebook.com" || host === "www.facebook.com") {
      return partes.length === 1 && !["watch", "reel", "groups", "posts", "videos", "share", "photo.php"].includes(partes[0]);
    }
    return false;
  } catch {
    return false;
  }
}

export function BusquedaDigitalPage({
  token,
  onVolver,
}: BusquedaDigitalPageProps) {
  const [consulta, setConsulta] = useState("");
  const [limite, setLimite] = useState(30);
  const [abriendoInventario, setAbriendoInventario] = useState(false);
  const [inventarioGuardado, setInventarioGuardado] = useState<RespuestaBusquedaDigital | null>(null);
  const [tipoPeriodo, setTipoPeriodo] = useState<"dia" | "rango" | "todos">("rango");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [fuenteSeleccionada, setFuenteSeleccionada] = useState("TODAS");
  const [ordenSeleccionado, setOrdenSeleccionado] = useState("INTERACCIONES");
  const [procesando, setProcesando] = useState(false);
  const [resultado, setResultado] = useState<RespuestaBusquedaDigital | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [metricasRanking, setMetricasRanking] = useState<
    Record<string, MetricasDigitales>
  >({});
  const [consultandoRanking] = useState(false);
  const [coordinacion, setCoordinacion] = useState<ResultadoCoordinacionDigital | null>(null);
  const [revisionMetricas, setRevisionMetricas] = useState(0);
  const [errorCoordinacion, setErrorCoordinacion] = useState<string | null>(null);
  const [actualizandoTodas, setActualizandoTodas] = useState(false);
  const [avanceActualizacion, setAvanceActualizacion] = useState({
    total: 0,
    completadas: 0,
    nuevas: 0,
    fallidas: 0,
  });
  const [erroresMetricas, setErroresMetricas] = useState<
    Record<string, string>
  >({});
  const [verInformeFlash, setVerInformeFlash] = useState(false);
  const [fechaInformeFlash, setFechaInformeFlash] = useState<string | null>(
    null,
  );

  const [historicosMetricas, setHistoricosMetricas] = useState<
  Record<string, HistorialMetricasDigitales>
  >({});
  const [consultandoHistoricos, setConsultandoHistoricos] = useState(false);
  const [errorHistoricos, setErrorHistoricos] = useState<string | null>(null);
  // ---------------------------------------------
  const [archivoEvidencias, setArchivoEvidencias] =
    useState<File | null>(null);

  const [archivoIncidencias, setArchivoIncidencias] =
    useState<File | null>(null);

  const [archivoManifiesto, setArchivoManifiesto] =
    useState<File | null>(null);
  const [marcoImportado, setMarcoImportado] = useState<string | null>(null);
  const [periodoImportado, setPeriodoImportado] = useState<string | null>(null);
  const [errorArchivos, setErrorArchivos] = useState<string | null>(null);

  const [informeIndiceExterno, setInformeIndiceExterno] =
    useState<InformeFlashIndiceExterno | null>(null);
  const [ejecucionIndiceActiva, setEjecucionIndiceActiva] =
    useState<string | null>(null);  
  // La búsqueda manual queda disponible en el código, pero no en esta etapa de la interfaz.
  const mostrarBusquedaManual = true;
  const [historialIndices, setHistorialIndices] = useState<EjecucionIndiceExterno[]>([]);
  const [cargandoHistorial, setCargandoHistorial] = useState(false);
  const [errorHistorial, setErrorHistorial] = useState<string | null>(null);

  async function actualizarHistorialIndices() {
    setCargandoHistorial(true);
    setErrorHistorial(null);
    try {
      setHistorialIndices(await listarIndicesExternos(token));
    } catch (err) {
      setErrorHistorial(err instanceof Error ? err.message : "No se pudo consultar el historial.");
    } finally {
      setCargandoHistorial(false);
    }
  }

  useEffect(() => {
    void actualizarHistorialIndices();
    // Consultar al ingresar o cuando cambia la sesión.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  async function abrirInformeGuardado(item: EjecucionIndiceExterno) {
    if (abriendoInventario) return;
    setInventarioGuardado(null);
    setCargandoHistorial(true);
    setErrorHistorial(null);
    try {
      const respuesta = await abrirIndiceExterno(token, item.inventario_id, item.ejecucion_id);
      setInformeIndiceExterno(respuesta.informe_flash_indice);
      setEjecucionIndiceActiva(item.ejecucion_id);
      setCoordinacion(respuesta.coordinacion);
      setResultado(null);
      setVerInformeFlash(true);
      setFechaInformeFlash(respuesta.guardado_en);
      await actualizarHistorialIndices();
    } catch (err) {
      setErrorHistorial(err instanceof Error ? err.message : "No se pudo abrir el informe.");
    } finally {
      setCargandoHistorial(false);
    }
  }

  async function actualizarMetricasInforme(
  item: EjecucionIndiceExterno,
) {
  if (abriendoInventario) return;
  setInventarioGuardado(null);
  setCargandoHistorial(true);
  setErrorHistorial(null);

  try {
    const respuesta = await actualizarIndiceExterno(
      token,
      item.inventario_id,
      item.ejecucion_id,
    );

    setInformeIndiceExterno(respuesta.informe_flash_indice);
    setEjecucionIndiceActiva(item.ejecucion_id);
    setCoordinacion(respuesta.coordinacion);
    setResultado(null);
    setVerInformeFlash(true);
    setFechaInformeFlash(respuesta.guardado_en);
    // La actualización terminó correctamente.
    // Volver a consultar las series históricas.
    setRevisionMetricas((anterior) => anterior + 1);

    await actualizarHistorialIndices();
  } catch (err) {
    setErrorHistorial(
      err instanceof Error
        ? err.message
        : "No se pudieron actualizar las métricas.",
    );
  } finally {
    setCargandoHistorial(false);
  }
}
  // ---------------------------------------------


  async function cargarHistoricosAdmitidos() {
  if (!coordinacion || consultandoHistoricos) return;

  const urls = [
    ...new Set(
      coordinacion.evidencias_informe_flash
        .map((evidencia) => evidencia.url)
        .filter(Boolean),
    ),
  ];

  setConsultandoHistoricos(true);
  setErrorHistoricos(null);

  try {
    const resultados: Record<string, HistorialMetricasDigitales> = {};
    let fallidas = 0;

    for (const url of urls) {
      try {
        resultados[url] = await consultarHistoricoMetricasDigitales(
          url,
          token,
        );
      } catch {
        fallidas++;
      }
    }

    setHistoricosMetricas((anteriores) => ({
      ...anteriores,
      ...resultados,
    }));

    if (fallidas > 0) {
      setErrorHistoricos(
        `${fallidas} de ${urls.length} históricos no pudieron consultarse. ` +
        "Se conservan las observaciones recuperadas.",
      );
    }
  } finally {
    setConsultandoHistoricos(false);
  }
}
  const evidenciasCoordinadas = new Map((coordinacion?.evidencias ?? []).map((e) => [e.url, e]));
  const coberturaContextual = coordinacion?.por_contexto ?? {};
  const metricasTecnicas = (coordinacion?.evidencias ?? []).filter((e) =>
    [e.datos?.me_gusta, e.datos?.comentarios, e.datos?.compartidos, e.datos?.visualizaciones]
      .some((v) => typeof v === "number" && Number.isFinite(v))).length;
  
  function fuenteDe(url: string): string {
    try {
      const host = new URL(url).hostname.toLowerCase();
      if (host === "x.com" || host.endsWith(".x.com") || host === "twitter.com" || host.endsWith(".twitter.com")) return "X";
      if (host === "facebook.com" || host.endsWith(".facebook.com"))
        return "FACEBOOK";
      if (host === "instagram.com" || host.endsWith(".instagram.com"))
        return "INSTAGRAM";
      if (
        host === "youtube.com" ||
        host.endsWith(".youtube.com") ||
        host === "youtu.be"
      )
        return "YOUTUBE";
    } catch {
      /* URL no reconocida: tratar como Web. */
    }
    return "WEB";
  }

  const conteosFuentes = { FACEBOOK: 0, INSTAGRAM: 0, YOUTUBE: 0, X: 0, WEB: 0 };
  for (const item of resultado?.resultados ?? []) {
    const fuente = fuenteDe(item.url) as keyof typeof conteosFuentes;
    conteosFuentes[fuente]++;
  }

  const resultadosFiltrados = (resultado?.resultados ?? []).filter(
    (item) =>
      fuenteSeleccionada === "TODAS" ||
      fuenteDe(item.url) === fuenteSeleccionada,
  );
  const resultadosOrdenados = [...resultadosFiltrados].sort((a, b) => {
    if (ordenSeleccionado === "ORIGINAL") return 0;
    const ma = metricasRanking[a.url];
    const mb = metricasRanking[b.url];
    const tieneA = ma?.me_gusta != null || ma?.comentarios != null;
    const tieneB = mb?.me_gusta != null || mb?.comentarios != null;
    if (tieneA !== tieneB) return tieneA ? -1 : 1;
    if (!tieneA && !tieneB) return 0;
    const volumenA = (ma.me_gusta ?? 0) + (ma.comentarios ?? 0);
    const volumenB = (mb.me_gusta ?? 0) + (mb.comentarios ?? 0);
    return volumenB - volumenA;
  });

  const resultadosVisibles =
    limite === 0 ? resultadosOrdenados : resultadosOrdenados.slice(0, limite);

  const candidatos = resultado?.resultados ?? [];
  const admitidosPreliminares = candidatos.filter((item) => item.admitido_analisis === true).length;
  const perfilesCandidatos = candidatos.filter((item) => esPerfilSocial(item.url));
  const registrosConTexto = candidatos.filter((item) =>
    Boolean(item.titulo?.trim() || item.descripcion?.trim()),
  );
  const emisoresInformados = candidatos.filter((item) =>
    Boolean(metricasRanking[item.url]?.autor?.trim()),
  );
  const cobertura = { facebook: 0, instagram: 0, youtube: 0, web: 0, x: 0 };
  let publicacionesConInteracciones = 0;
  let publicacionesConVistas = 0;
  let autoresIdentificados = 0;
  let metricasConsultadas = 0;
  // B6.23.12.6 · trazabilidad de lecturas
  const consultasAutomaticas = coordinacion?.evidencias.filter((e) => e.estado_recuperacion === "GUARDADOS" || e.estado_recuperacion === "NUEVOS").length ?? 0;
  const ultimaActualizacionIniciada = avanceActualizacion.total > 0;
  const facebookElegibles = candidatos.filter(
    (item) => esPublicacionFacebook(item.url),
  ).length;
  const facebookFallidas = candidatos.filter(
    (item) => esPublicacionFacebook(item.url) && !!erroresMetricas[item.url],
  ).length;
  const fechasLectura: number[] = [];
  let lecturasGuardadas = 0;
  let lecturasNuevas = 0;

  for (const item of candidatos) {
    const fuente = fuenteDe(item.url);
    if (fuente === "FACEBOOK") cobertura.facebook++;
    else if (fuente === "INSTAGRAM") cobertura.instagram++;
    else if (fuente === "YOUTUBE") cobertura.youtube++;
    else if (fuente === "X") cobertura.x++;
    else cobertura.web++;
    const m = metricasRanking[item.url];
    if (!m) continue;
    metricasConsultadas++;
    if (m.origen_datos === "GUARDADOS") lecturasGuardadas++;
    if (m.origen_datos === "NUEVOS") lecturasNuevas++;
    if (m.recuperado_en) {
      const fecha = Date.parse(m.recuperado_en);
      if (Number.isFinite(fecha)) fechasLectura.push(fecha);
    }
    if (m.autor) autoresIdentificados++;
    if (m.me_gusta != null || m.comentarios != null || m.compartidos != null) {
      publicacionesConInteracciones++;
    }
    const vistas = (
      m as MetricasDigitales & { visualizaciones?: number | null }
    ).visualizaciones;
    if (vistas != null) {
      publicacionesConVistas++;
    }
  }

// Evidencias admitidas por EMM: publicaciones propias y de terceros.
// El inventario de búsqueda no necesariamente contiene todas las URL
// que el coordinador acredita posteriormente.

// Corpus del Informe Flash: exclusivamente evidencias admitidas por EMM.
// Incluye publicaciones propias y de terceros.
// Una URL se contabiliza una sola vez.

const evidenciasAdmitidasFlash =
  coordinacion?.evidencias_informe_flash ?? [];

const candidatosPorUrl = new Map(
  candidatos.map((item) => [item.url, item]),
);

const metricasAdmitidasFlash: Record<string, MetricasDigitales> = {};

for (const evidencia of evidenciasAdmitidasFlash) {
  const url = evidencia.url;
  if (!url) continue;

  // Incorporar evidencias que el coordinador admitió posteriormente,
  // aunque no estén en resultado.resultados.
  if (!candidatosPorUrl.has(url)) {
    candidatosPorUrl.set(url, {
      url,
      titulo: evidencia.titulo_inventario ?? null,
      descripcion: evidencia.descripcion_inventario ?? null,
      admitido_analisis: true,
      consulta_origen: evidencia.consulta_origen,
      fuente_hallazgo: evidencia.fuente_hallazgo,
    });
  }

  // Conservar métricas ya recuperadas y, cuando falten,
  // utilizar los datos del coordinador.
  const datos = metricasRanking[url] ?? evidencia.datos;

  if (datos) {
      metricasAdmitidasFlash[url] = datos;
    }
  }

  const urlsAdmitidasFlash = new Set(
    evidenciasAdmitidasFlash
      .map((evidencia) => evidencia.url)
      .filter(Boolean),
  );

  const candidatosAdmitidosFlash = [
    ...candidatosPorUrl.values(),
  ].filter((item) => urlsAdmitidasFlash.has(item.url));

  const lecturasConDatos = obtenerLecturasFlash(
    candidatosAdmitidosFlash,
    metricasAdmitidasFlash,
  );

  const totalMeGusta = contarMetrica(lecturasConDatos, "me_gusta");
  const totalComentarios = contarMetrica(lecturasConDatos, "comentarios");
  const totalCompartidos = contarMetrica(lecturasConDatos, "compartidos");
  const totalVistas = contarMetrica(lecturasConDatos, "visualizaciones");
  // DIAGNÓSTICO TEMPORAL: conciliación de métricas Facebook
  if (import.meta.env.DEV && lecturasConDatos.length > 0) {
    const auditoriaFacebook = lecturasConDatos
      .filter(({ item }) => fuenteDe(item.url) === "FACEBOOK")
      .map(({ item, m }) => ({
        url: item.url,
        me_gusta: m.me_gusta ?? null,
        comentarios: m.comentarios ?? null,
        compartidos: m.compartidos ?? null,
        recuperado_en: m.recuperado_en ?? null,
        origen_datos: m.origen_datos ?? null,
      }));

    (window as Window & {
      __auditoriaFacebook?: typeof auditoriaFacebook;
    }).__auditoriaFacebook = auditoriaFacebook;
  }
  // Auditoría de las publicaciones que componen el total de vistas.
  const publicacionesConVisualizaciones = lecturasConDatos
    .filter(
      ({ m }) =>
        typeof m.visualizaciones === "number" &&
        Number.isFinite(m.visualizaciones)
    )
    .sort(
      (a, b) =>
        (b.m.visualizaciones ?? 0) - (a.m.visualizaciones ?? 0)
    );

  const totalVistasAuditado = publicacionesConVisualizaciones.reduce(
    (suma, { m }) => suma + (m.visualizaciones ?? 0),
    0
  );

  const identificadorYoutube = (direccion: string): string | null => {
    try {
      const u = new URL(direccion);
      const host = u.hostname.toLowerCase();
      if (host === "youtu.be" || host === "www.youtu.be") {
        return u.pathname.split("/").filter(Boolean)[0] ?? null;
      }
      if (host === "youtube.com" || host === "www.youtube.com" || host === "m.youtube.com") {
        if (u.pathname === "/watch") return u.searchParams.get("v");
        const partes = u.pathname.split("/").filter(Boolean);
        if (["shorts", "live", "embed"].includes(partes[0])) {
          return partes[1] ?? null;
        }
      }
      return null;
    } catch {
      return null;
    }
  };

  const idsYoutube = publicacionesConVisualizaciones
    .filter(({ item }) => identificadorYoutube(item.url) !== null)
    .map(({ item }) => identificadorYoutube(item.url));

  const duplicadosYoutube =
    idsYoutube.length - new Set(idsYoutube).size;

  const totalInteracciones = totalMeGusta.total + totalComentarios.total + totalCompartidos.total;
  const cantidadConInteracciones = lecturasConDatos.filter(({ m }) =>
    [m.me_gusta, m.comentarios, m.compartidos].some((v) => typeof v === "number")
  ).length;
  const evidenciasConMetricas = [...lecturasConDatos].sort((a, b) => {
    const volumen = (m: MetricasDigitales) => (m.visualizaciones ?? 0) + (m.me_gusta ?? 0) + (m.comentarios ?? 0) + (m.compartidos ?? 0);
    return volumen(b.m) - volumen(a.m);
  });
  const numero = (n: number) => n.toLocaleString("es-AR");
  const fechaLegible = (n: number) => new Date(n).toLocaleString("es-AR");
  const primeraLectura = fechasLectura.length ? fechaLegible(Math.min(...fechasLectura)) : "N/D";
  const ultimaLectura = fechasLectura.length ? fechaLegible(Math.max(...fechasLectura)) : "N/D";

  async function actualizarMetricasBusqueda() {
    if (!resultado || actualizandoTodas || consultandoRanking) return;
    setActualizandoTodas(true);
    setErrorCoordinacion(null);
    try {
      const datos = await coordinarInventarioDigital(
        resultado.consulta, token, true,
      );
      setCoordinacion(datos);
      const lecturas: Record<string, MetricasDigitales> = {};
      for (const evidencia of datos.evidencias) {
        const m = evidencia.datos;
        // Metadatos HTML no son métricas; N/D nunca equivale a cero.
        if (m && [m.me_gusta, m.comentarios, m.compartidos, m.visualizaciones]
          .some((v) => typeof v === "number" && Number.isFinite(v))) {
          lecturas[evidencia.url] = {
            ...m,
            origen_datos: evidencia.estado_recuperacion === "GUARDADOS" ? "GUARDADOS" : "NUEVOS",
            guardado_en: evidencia.guardado_en,
          };
        }
      }
      // Mantener datos anteriores ante lecturas incompletas.
      setMetricasRanking((anterior) => ({ ...anterior, ...lecturas }));
      const nuevos = datos.por_estado.NUEVOS ?? 0;
      const fallidas = datos.por_estado.PENDIENTE_ERROR_TECNICO ?? 0;
      setAvanceActualizacion({ total: datos.inventario_total, completadas: datos.inventario_total - fallidas, nuevas: nuevos, fallidas });
      setRevisionMetricas((anterior) => anterior + 1);
    } catch (err) {
      setErrorCoordinacion(err instanceof Error ? err.message : "No se pudo actualizar el inventario.");
    } finally {
      setActualizandoTodas(false);
    }
  }

  function descargarCsv() {
    if (!resultado) return;
    const columnas = ["consulta", "plataforma", "url", "titulo", "descripcion", "admitido_analisis", "pertinencia_preliminar", "consulta_origen", "eje_origen", "pregunta_origen", "consultas_origen", "encontrado_ahora", "descubierto_en", "metodo_descubrimiento", "fuente_hallazgo", "estado_recuperacion", "cribado_contextual", "relacion_evaluada", "fundamento_relacion", "procedencia_recuperacion", "estado_metricas", "me_gusta", "comentarios", "compartidos", "visualizaciones", "autor", "recuperado_en", "origen_datos", "fuente_metricas", "error"];
    const celda = (valor: unknown) => `"${String(valor ?? "").replace(/"/g, '""')}"`;
    const filas = resultado.resultados.map((item) => {
      const m = metricasRanking[item.url];
      const error = erroresMetricas[item.url];
      const estado = fuenteDe(item.url) === "X" && !m ? "NO_FUE_POSIBLE_RECUPERAR" : m ? ([m.me_gusta, m.comentarios, m.compartidos, m.visualizaciones].some((v) => v != null) ? "RECUPERADAS_O_PARCIALES" : "SIN_CONTADORES") : error ? "NO_RECUPERADAS" : "NO_CONSULTADAS";
      const evidencia = evidenciasCoordinadas.get(item.url);
      return [resultado.consulta, fuenteDe(item.url), item.url, item.titulo, item.descripcion, item.admitido_analisis === true ? "SI" : "NO", item.pertinencia_preliminar?.estado, item.consulta_origen, item.eje_origen, item.pregunta_origen, item.consultas_origen, item.encontrado_ahora === false ? "NO" : "SI", item.descubierto_en, item.metodo_descubrimiento, item.fuente_hallazgo, evidencia?.estado_recuperacion, evidencia?.evaluacion_contextual?.estado, evidencia?.relacion_evaluada, evidencia?.fundamento_relacion, evidencia?.procedencia_recuperacion, estado, m?.me_gusta, m?.comentarios, m?.compartidos, m?.visualizaciones, m?.autor, m?.recuperado_en, m?.origen_datos, m?.fuente, error].map(celda).join(";");
    });
    const csv = "\uFEFF" + [columnas.join(";"), ...filas].join("\r\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = `busqueda_digital_${new Date().toISOString().slice(0, 10)}.csv`;
    enlace.click();
    URL.revokeObjectURL(url);
  }

  
  async function seleccionarArchivosExternos(archivos: FileList | null) {
    setArchivoEvidencias(null);
    setArchivoIncidencias(null);
    setArchivoManifiesto(null);
    setMarcoImportado(null);
    setPeriodoImportado(null);
    setErrorArchivos(null);
    if (!archivos?.length) return;

    const seleccion = Array.from(archivos);
    const nombres = ["evidencias.csv", "incidencias.csv", "manifiesto.json"];
    const porNombre = new Map<string, File>();
    for (const archivo of seleccion) {
      const nombre = archivo.name.toLowerCase();
      if (!nombres.includes(nombre) || porNombre.has(nombre)) {
        setErrorArchivos("Seleccioná exactamente Evidencias.csv, Incidencias.csv y Manifiesto.json, sin duplicados.");
        return;
      }
      porNombre.set(nombre, archivo);
    }
    if (porNombre.size !== 3) {
      setErrorArchivos("Faltan archivos: seleccioná los tres documentos en una sola operación.");
      return;
    }

    try {
      const manifiesto = porNombre.get("manifiesto.json")!;
      const contenido: unknown = JSON.parse((await manifiesto.text()).replace(/^\uFEFF/, ""));
      if (!contenido || typeof contenido !== "object") throw new Error("Formato de manifiesto inválido.");
      const datos = contenido as Record<string, unknown>;
      const marco = datos.marco;
      const periodo = datos.periodo;
      if (!marco || typeof marco !== "object" || !periodo || typeof periodo !== "object") {
        throw new Error("El manifiesto no contiene Marco y período válidos.");
      }
      const m = marco as Record<string, unknown>;
      const fechas = periodo as Record<string, unknown>;
      const partes = [m.entidad, m.contexto, m.territorio];
      if (partes.some((v) => typeof v !== "string" || !v.trim() || v.includes(";"))) {
        throw new Error("El Marco del manifiesto está incompleto.");
      }
      if (typeof fechas.inicio !== "string" || typeof fechas.fin !== "string" ||
          !/^\d{4}-\d{2}-\d{2}$/.test(fechas.inicio) ||
          !/^\d{4}-\d{2}-\d{2}$/.test(fechas.fin) || fechas.inicio > fechas.fin) {
        throw new Error("El período del manifiesto es inválido.");
      }
      setArchivoEvidencias(porNombre.get("evidencias.csv")!);
      setArchivoIncidencias(porNombre.get("incidencias.csv")!);
      setArchivoManifiesto(manifiesto);
      setMarcoImportado(partes.map((v) => (v as string).trim()).join(" ; "));
      setPeriodoImportado(`${fechas.inicio} al ${fechas.fin}`);
    } catch (err) {
      setErrorArchivos(err instanceof Error ? err.message : "No se pudo leer el manifiesto.");
    }
  }

  async function procesarIndiceExterno(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (
      procesando ||
      !archivoEvidencias ||
      !archivoIncidencias ||
      !archivoManifiesto
    ) {
      return;
    }

    const marco = marcoImportado?.trim() ?? "";

    if (!marco) {
      setError("El Marco debe obtenerse del Manifiesto.json.");
      return;
    }

    if (abriendoInventario) return;
    setInventarioGuardado(null);
    setProcesando(true);
    setError(null);
    setInformeIndiceExterno(null);
    setEjecucionIndiceActiva(null);
    setResultado(null);
    setCoordinacion(null);
    setVerInformeFlash(false);

    try {
      const respuesta = await importarIndiceExterno(
        {
          evidencias: archivoEvidencias,
          incidencias: archivoIncidencias,
          manifiesto: archivoManifiesto,
        },
        marco,
        token,
        true,
      );

      setInformeIndiceExterno(
        respuesta.informe_flash_indice,
      );

      setCoordinacion(respuesta.coordinacion);
      setFechaInformeFlash(new Date().toISOString());
      setVerInformeFlash(true);
      await actualizarHistorialIndices();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo generar el Informe Flash.",
      );
    } finally {
      setProcesando(false);
    }
  }

  async function abrirInventarioGuardado() {
    if (procesando || abriendoInventario || cargandoHistorial || consulta.trim().length < 2) return;
    setAbriendoInventario(true);
    setError(null);
    setInventarioGuardado(null);
    setResultado(null);
    setCoordinacion(null);
    setInformeIndiceExterno(null);
    setEjecucionIndiceActiva(null);
    setVerInformeFlash(false);
    try {
      setInventarioGuardado(await buscarDigital(consulta, 200, token, "consultar", false));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo abrir el inventario guardado.");
    } finally {
      setAbriendoInventario(false);
    }
  }

  async function ejecutarBusqueda(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const texto = consulta.trim();
    if (texto.length < 2 || procesando || abriendoInventario) return;
    if (tipoPeriodo !== "todos" && (!desde || (tipoPeriodo === "rango" && (!hasta || desde > hasta)))) {
      setError("Indicá un período válido.");
      return;
    }

    setInventarioGuardado(null);
    setProcesando(true);
    setError(null);
    setResultado(null);
    setCoordinacion(null);
    setInformeIndiceExterno(null);
    setEjecucionIndiceActiva(null);    
    setHistoricosMetricas({});
    setErrorHistoricos(null);
    setMetricasRanking({});
    setErrorCoordinacion(null);
    setVerInformeFlash(false);
    setFechaInformeFlash(null);
    setFuenteSeleccionada("TODAS");

    try {
      const respuesta = await buscarDigital(
        texto, 200, token, "actualizar", false,
        tipoPeriodo === "todos" ? undefined : { desde, hasta: tipoPeriodo === "dia" ? desde : hasta },
      );
      setResultado(respuesta);
      setCoordinacion(respuesta.coordinacion ?? null);
      if (respuesta.coordinacion) {
        const lecturas: Record<string, MetricasDigitales> = {};
        for (const evidencia of respuesta.coordinacion.evidencias) {
          const m = evidencia.datos;
          if (m && [m.me_gusta, m.comentarios, m.compartidos, m.visualizaciones]
            .some((v) => typeof v === "number" && Number.isFinite(v))) {
            lecturas[evidencia.url] = { ...m, origen_datos: evidencia.estado_recuperacion === "GUARDADOS" ? "GUARDADOS" : "NUEVOS", guardado_en: evidencia.guardado_en };
          }
        }
        setMetricasRanking(lecturas);
        setVerInformeFlash(true);
        setFechaInformeFlash(new Date().toISOString());
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo realizar la búsqueda.",
      );
    } finally {
      setProcesando(false);
    }
  }





  const diagnosticoWeb = resultado?.diagnostico_web;
  const descubrimientoCompleto = diagnosticoWeb?.estado === "COMPLETA";
  const operacionesPendientes = diagnosticoWeb?.operaciones_pendientes ?? [];
  const consultasCompletadas = diagnosticoWeb?.consultas_primera_pagina_completadas?.length ?? 0;

  return (
    <div>
      <header className="dashboard-header">
        <button type="button" onClick={onVolver}>
          ← Volver al Dashboard
        </button>
        <p className="dashboard-eyebrow">Exploración de fuentes públicas</p>
        <h1 className="dashboard-title">Búsqueda Digital</h1>
        <p>
          Importá evidencias públicas y consultá los informes de tus investigaciones.
        </p>
      </header>

      <section className="dashboard-section">

        <form
          onSubmit={procesarIndiceExterno}
          style={{
            display: "grid",
            gap: 14,
            marginBottom: 24,
          }}
        >
          <h2>Generar Informe Flash desde archivos</h2>

          <p>
            Seleccioná juntos Evidencias.csv, Incidencias.csv y Manifiesto.json. El Marco y el período se leen automáticamente del manifiesto.
            Se conservarán todas las fichas y sus evidencias
            disponibles.
          </p>

          <label>
            Seleccionar los tres archivos
            <input
              type="file"
              accept=".csv,.json"
              multiple
              disabled={procesando}
              onChange={(e) => void seleccionarArchivosExternos(e.target.files)}
              style={{ display: "block", marginTop: 8 }}
            />
          </label>
          {errorArchivos && <p role="alert" style={{ color: "#b42318" }}>{errorArchivos}</p>}
          {marcoImportado && (
            <div style={{ padding: 12, border: "1px solid #a8b5c4", borderRadius: 8 }}>
              <p><strong>Archivos reconocidos:</strong> Evidencias.csv · Incidencias.csv · Manifiesto.json</p>
              <p><strong>Marco del manifiesto:</strong> {marcoImportado}</p>
              <p><strong>Período del manifiesto:</strong> {periodoImportado}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={
              procesando ||
              !archivoEvidencias ||
              !archivoIncidencias ||
              !archivoManifiesto ||
              !marcoImportado
            }
          >
            {procesando
              ? "Procesando el inventario..."
              : "Procesar y generar Informe Flash"}
          </button>
        </form>

        <HistorialInvestigaciones
          historialIndices={historialIndices}
          cargandoHistorial={cargandoHistorial}
          errorHistorial={errorHistorial}
          procesando={procesando}
          onActualizar={() => void actualizarHistorialIndices()}
          onAbrir={(item) => void abrirInformeGuardado(item)}
          onActualizarMetricas={(item) =>
            void actualizarMetricasInforme(item)
          }          
        />

        {mostrarBusquedaManual && (
          <>
        <form onSubmit={ejecutarBusqueda}>
          <label htmlFor="consulta-digital">¿Qué querés investigar?</label>
          <div
            style={{
              display: "flex",
              gap: 12,
              marginTop: 10,
              flexWrap: "wrap",
            }}
          >
            <input
              id="consulta-digital"
              type="text"
              value={consulta}
              onChange={(event) => setConsulta(event.target.value)}
              placeholder="Entidad ; Contexto ; Territorio"
              minLength={2}
              maxLength={200}
              disabled={procesando}
              style={{ flex: "1 1 280px", padding: 12 }}
            />

          </div>

          <div style={{ marginTop: 14, display: "flex", gap: 12, alignItems: "end", flexWrap: "wrap" }}>
            <label>Período
              <select value={tipoPeriodo} disabled={procesando} onChange={(e) => setTipoPeriodo(e.target.value as "dia" | "rango" | "todos")}>
                <option value="todos">Sin límite temporal</option>
                <option value="dia">Una fecha</option>
                <option value="rango">Entre fechas</option>
              </select>
            </label>
            {tipoPeriodo !== "todos" && <label>{tipoPeriodo === "dia" ? "Fecha" : "Desde"}<input type="date" value={desde} disabled={procesando} onChange={(e) => setDesde(e.target.value)} /></label>}
            {tipoPeriodo === "rango" && <label>Hasta<input type="date" value={hasta} min={desde || undefined} disabled={procesando} onChange={(e) => setHasta(e.target.value)} /></label>}
            <button type="submit" disabled={procesando || abriendoInventario || consulta.trim().length < 2}>
              {procesando ? "Buscando y analizando..." : "Buscar"}
            </button>
            <button type="button" disabled={procesando || abriendoInventario || consulta.trim().length < 2}
              onClick={() => void abrirInventarioGuardado()}>
              {abriendoInventario ? "Abriendo inventario guardado…" : "Abrir inventario guardado"}
            </button>
          </div>
        </form>
        <p style={{ marginTop: 12 }}>
          Una búsqueda ejecuta descubrimiento, enriquecimiento documental y el Informe Flash.
          Los históricos se conservan para auditoría, sin pasos adicionales.
        </p>
          </>
        )}
      </section>

      {procesando && (
        <section className="dashboard-section">
          <p role="status">Buscando información pública...</p>
        </section>
      )}
      {error && (
        <section className="dashboard-section">
          <p role="alert" style={{ color: "#b42318" }}>
            {error}
          </p>
        </section>
      )}


      {informeIndiceExterno && (
        <InformeIndiceExterno
          informe={informeIndiceExterno}
          token={token}
          revisionMetricas={revisionMetricas}
          ejecucionId={ejecucionIndiceActiva}
        />
      )}

      {inventarioGuardado && (
        <AuditoriaInventarioGuardado key={inventarioGuardado.consulta} inventario={inventarioGuardado} token={token}
          onCerrar={() => setInventarioGuardado(null)} />
      )}

      {resultado && (
        <section className="dashboard-section">
          <h2>Resultados de: {resultado.consulta}</h2>
          <div role="status" style={{ border: "1px solid #a8b5c4", borderRadius: 8, padding: 14, marginBottom: 14 }}>
            <strong>Descubrimiento: {descubrimientoCompleto ? "COMPLETO" : "PARCIAL / PENDIENTE"}</strong>
            <p>Consultas iniciales ejecutadas: {consultasCompletadas} de {diagnosticoWeb?.consultas_totales ?? "?"}.
              Operaciones pendientes (incluidas páginas adicionales): {operacionesPendientes.length}.</p>
            {diagnosticoWeb?.consultas_planificadas && (
              <details>
                <summary>Ver las {diagnosticoWeb.consultas_planificadas.length} consultas planificadas y su estado</summary>
                <ol>
                  {diagnosticoWeb.consultas_planificadas.map((item) => (
                    <li key={item.consulta}>
                      {item.consulta} — {diagnosticoWeb.consultas_primera_pagina_completadas?.includes(item.consulta.toLowerCase())
                        ? "primera página recuperada" : "primera página pendiente"}
                    </li>
                  ))}
                </ol>
              </details>
            )}
            {!descubrimientoCompleto && (
              <>
                <p>Los resultados se conservan entre lotes. Podés emitir un Informe Flash preliminar con los hallazgos actuales; las operaciones pendientes no se consideran agotadas.</p>

              </>
            )}
          </div>
          <div role="status" style={{ border: "1px solid #a8b5c4", borderRadius: 8, padding: 12, marginBottom: 12 }}>
            <strong>Coordinador digital único</strong>
            {consultandoRanking && <p>Recuperando datos del inventario completo...</p>}
            {errorCoordinacion && <p role="alert" style={{ color: "#b42318" }}>{errorCoordinacion}. Se conservan los hallazgos.</p>}
            {coordinacion && <>
              <p>Inventario coordinado: {numero(coordinacion.inventario_total)} enlaces. {Object.entries(coordinacion.por_estado).map(([estado, cantidad]) => `${estado}: ${numero(cantidad)}`).join(" · ")}.</p>
              <p>Cribado contextual: {Object.entries(coberturaContextual).map(([estado, cantidad]) => `${estado}: ${numero(cantidad)}`).join(" · ") || "sin resultados"}.</p>
              <p>Enlaces con datos técnicos: {numero(metricasTecnicas)}. Identidades verificadas: {numero(coordinacion.identidades_verificadas ?? 0)}. No hay métricas atribuibles automáticamente.</p>
              <p>{coordinacion.advertencia}</p>
            </>}
          </div>
          {resultado.cobertura_inventario && (
            <p>Inventario acumulado: {resultado.cobertura_inventario.acumulados} enlaces · {resultado.cobertura_inventario.actuales} encontrados en esta búsqueda · {resultado.cobertura_inventario.historicos} conservados de búsquedas anteriores.</p>
          )}
          <p>Auditoría del inventario: {numero(resultado.resultados.length)} registros recibidos del backend · {numero(admitidosPreliminares)} admitidos preliminarmente · {numero(resultado.resultados.length - admitidosPreliminares)} no admitidos. El CSV exporta todos los registros recibidos; el informe analítico mantiene separados los candidatos.</p>
          <p>
            {resultado.total === 0
              ? "No se encontraron resultados con esta consulta."
              : `${resultadosVisibles.length} resultados mostrados de ${candidatos.length} hallazgos (${resultado.total} en inventario).`}
          </p>

          {resultado.total > 0 && (
            <button type="button" onClick={descargarCsv}>Descargar CSV completo de hallazgos y métricas disponibles</button>
          )}

          {resultado.total > 0 && (
            <div style={{ marginTop: 12 }}>
              <button
                type="button"
                disabled={actualizandoTodas || consultandoRanking || procesando}
                onClick={() => void actualizarMetricasBusqueda()}
              >
                {actualizandoTodas
                  ? "Actualizando métricas..."
                  : "Actualizar métricas de la búsqueda"}
              </button>

              {avanceActualizacion.total > 0 && (
                <p role="status">
                  {actualizandoTodas ? "Progreso" : "Última actualización solicitada"}:
                  {" "}{avanceActualizacion.completadas} de {avanceActualizacion.total}
                  {" "}consultas completadas ·
                  {" "}{avanceActualizacion.nuevas} nuevas adquisiciones ·
                  {" "}{avanceActualizacion.fallidas} fallidas.
                </p>
              )}
            </div>
          )}
          {resultado.total > 0 && (
            <div
              style={{
                display: "flex",
                gap: 12,
                flexWrap: "wrap",
                alignItems: "end",
                margin: "16px 0",
              }}
            >
              <label htmlFor="filtro-fuente-digital">
                Fuente{" "}
                <select
                  id="filtro-fuente-digital"
                  value={fuenteSeleccionada}
                  onChange={(e) => setFuenteSeleccionada(e.target.value)}
                >
                  <option value="TODAS">
                    Todas ({candidatos.length})
                  </option>
                  <option value="FACEBOOK">
                    Facebook ({conteosFuentes.FACEBOOK})
                  </option>
                  <option value="INSTAGRAM">
                    Instagram ({conteosFuentes.INSTAGRAM})
                  </option>
                  <option value="YOUTUBE">
                    YouTube ({conteosFuentes.YOUTUBE})
                  </option>
                  <option value="X">X ({conteosFuentes.X})</option>
                  <option value="WEB">Web ({conteosFuentes.WEB})</option>
                </select>
              </label>
              <label htmlFor="orden-digital">
                Orden{" "}
                <select
                  id="orden-digital"
                  value={ordenSeleccionado}
                  onChange={(e) => setOrdenSeleccionado(e.target.value)}
                >
                  <option value="INTERACCIONES">Mayor interacción</option>
                  <option value="ORIGINAL">Orden de descubrimiento</option>
                </select>
              </label>
              <label htmlFor="cantidad-digital">
                Mostrar{" "}
                <select
                  id="cantidad-digital"
                  value={limite}
                  onChange={(e) => setLimite(Number(e.target.value))}
                >
                  <option value={10}>10</option>
                  <option value={20}>20</option>
                  <option value={30}>30</option>
                  <option value={50}>50</option>
                <option value={100}>100</option>
                <option value={200}>200</option>
                  <option value={0}>Todos</option>
                </select>
              </label>
              <span role="status">
                {resultadosVisibles.length} visibles de{" "}
                {resultadosFiltrados.length} de esta fuente
              </span>
            </div>
          )}

          {consultandoRanking ? (
            <p role="status">
              Consultando el coordinador digital único; se conservan lecturas anteriores...
            </p>
          ) : resultado.total > 0 ? (
            <p>
              {ordenSeleccionado === "INTERACCIONES"
                ? "Ordenadas por interacciones disponibles; las publicaciones sin métricas aparecen al final."
                : "Se conserva el orden de descubrimiento."}
            </p>
          ) : null}

          {verInformeFlash && coordinacion && (
            <InventarioFlash
              evidencias={
                coordinacion.evidencias_indice_flash ??
                coordinacion.evidencias
              }
              evidenciasYoutubeComplementarias={
                coordinacion.evidencias_youtube_complementarias ?? []
              }
              token={token}
              revisionMetricas={revisionMetricas}
            />
          )}
          {verInformeFlash && coordinacion && (
            <InformeFlash
              resultado={resultado}
              fechaInformeFlash={fechaInformeFlash}
              descubrimientoCompleto={descubrimientoCompleto}
              operacionesPendientes={operacionesPendientes}
              metricasConsultadas={metricasConsultadas}
              lecturasNuevas={lecturasNuevas}
              lecturasGuardadas={lecturasGuardadas}
              primeraLectura={primeraLectura}
              ultimaLectura={ultimaLectura}
              coordinacion={coordinacion}
              coberturaContextual={coberturaContextual}
              metricasTecnicas={metricasTecnicas}
              ultimaActualizacionIniciada={ultimaActualizacionIniciada}
              avanceActualizacion={avanceActualizacion}
              consultandoRanking={consultandoRanking}
              cantidadConInteracciones={cantidadConInteracciones}
              totalInteracciones={totalInteracciones}
              candidatos={candidatosAdmitidosFlash}
              autoresIdentificados={candidatosAdmitidosFlash.filter((item) => Boolean(metricasAdmitidasFlash[item.url]?.autor)).length}
              totalVistas={totalVistas}
              publicacionesConVisualizaciones={publicacionesConVisualizaciones}
              totalVistasAuditado={totalVistasAuditado}
              duplicadosYoutube={duplicadosYoutube}
              metricasRanking={metricasRanking}
              cobertura={cobertura}
              publicacionesConVistas={publicacionesConVistas}
              consultasAutomaticas={consultasAutomaticas}
              facebookElegibles={facebookElegibles}
              facebookFallidas={facebookFallidas}
              publicacionesConInteracciones={publicacionesConInteracciones}
              perfilesCandidatos={perfilesCandidatos.filter((item) => urlsAdmitidasFlash.has(item.url))}
              emisoresInformados={emisoresInformados.filter((item) => urlsAdmitidasFlash.has(item.url))}
              evidenciasConMetricas={evidenciasConMetricas}
              totalMeGusta={totalMeGusta}
              totalComentarios={totalComentarios}
              totalCompartidos={totalCompartidos}
              evidenciasCoordinadas={evidenciasCoordinadas}
              registrosConTexto={registrosConTexto.filter((item) => urlsAdmitidasFlash.has(item.url))}
              erroresMetricas={erroresMetricas}
              resultadosVisibles={resultadosVisibles.filter((item) => urlsAdmitidasFlash.has(item.url))}
              fuenteDe={fuenteDe}
              numero={numero}
              historicosMetricas={historicosMetricas}
              consultandoHistoricos={consultandoHistoricos}
              errorHistoricos={errorHistoricos}
              onCargarHistoricos={() => void cargarHistoricosAdmitidos()}
            />
          )}

          {resultado.total === 0 && (
            <p>
              Esto no significa que el tema no tenga presencia digital. Podés
              probar con otras palabras.
            </p>
          )}

          {resultadosVisibles.map((item, index) => (
            <article
              key={`${item.url}-${index}`}
              style={{ padding: "16px 0", borderBottom: "1px solid #ddd" }}
            >
              {(() => {
                const m = metricasRanking[item.url];
                if (!m) return null;
                const disponibles = [m.me_gusta, m.comentarios, m.compartidos]
                  .filter((v): v is number => typeof v === "number" && Number.isFinite(v));
                if (!disponibles.length) return null;
                return (
                  <p><strong>Interacciones informadas (suma parcial): {m.me_gusta_aproximado || m.comentarios_aproximado || m.compartidos_aproximado ? "≈" : ""}{disponibles.reduce((a, b) => a + b, 0).toLocaleString("es-AR")}</strong>
                    <small style={{ display: "block" }}>Me gusta: {m.me_gusta == null ? "N/D" : numero(m.me_gusta)} · Comentarios: {m.comentarios == null ? "N/D" : numero(m.comentarios)} · Compartidos: {m.compartidos == null ? "N/D" : numero(m.compartidos)}</small>
                  </p>
                );
              })()}
              {item.encontrado_ahora === false && (
                <p><strong>Descubrimiento histórico:</strong> no encontrado nuevamente en esta búsqueda. Enlace conservado; disponibilidad actual no verificada.</p>
              )}
              <p style={{ marginBottom: 6 }}>
                <strong>{fuenteDe(item.url)}</strong>
              </p>
              <h3>
                <a href={item.url} target="_blank" rel="noopener noreferrer">
                  {item.titulo || item.url}
                </a>
              </h3>
              {item.descripcion && <p>{item.descripcion}</p>}
              {item.fuente_hallazgo && (
                <p><small>Documento de procedencia: <a href={item.fuente_hallazgo} target="_blank" rel="noopener noreferrer">{item.fuente_hallazgo}</a></small></p>
              )}

              {esPublicacionFacebook(item.url) && (
                <p
                  role="status"
                  style={{
                    fontSize: 13,
                    color: erroresMetricas[item.url] ? "#b42318" : undefined,
                  }}
                >
                  {erroresMetricas[item.url]
                    ? `Facebook: métricas no recuperadas (${erroresMetricas[item.url]})`
                    : evidenciasCoordinadas.get(item.url)?.estado_recuperacion ===
                        "PAUSADA_POR_DECISION"
                      ? "Facebook: recuperación pausada por decisión; enlace conservado"
                      : metricasRanking[item.url]?.plataforma === "FACEBOOK"
                        ? `Facebook: lectura ${
                            metricasRanking[item.url].estado_cobertura ?? "disponible"
                          }; identidad no verificada`
                        : evidenciasCoordinadas.has(item.url)
                          ? `Facebook: ${
                              evidenciasCoordinadas.get(item.url)?.estado_recuperacion ??
                              "sin estado"
                            }`
                          : "Facebook: sin recuperación coordinada todavía"}
                </p>
              )}


              {(() => {
                const datos = metricasRanking[item.url];
                if (!datos || datos.plataforma !== "FACEBOOK") return null;
                return (
                  <p>
                    Facebook · {datos.autor ?? "Página no identificada"} ·
                    Metadatos públicos recuperados · Reacciones:{" "}
                    {datos.me_gusta == null
                      ? "No disponibles"
                      : datos.me_gusta.toLocaleString("es-AR")}{" "}
                    · Comentarios:{" "}
                    {datos.comentarios == null
                      ? "No disponibles"
                      : datos.comentarios.toLocaleString("es-AR")}{" "}
                    · Compartidos:{" "}
                    {datos.compartidos == null
                      ? "No disponibles"
                      : datos.compartidos.toLocaleString("es-AR")}
                  </p>
                );
              })()}

              {(() => {
                const metricas = metricasRanking[item.url];
                if (!metricas || metricas.plataforma !== "YOUTUBE") return null;
                return (
                  <p>
                    YouTube · {metricas.autor ?? "Canal no identificado"} ·
                    Visualizaciones:{" "}
                    {metricas.visualizaciones == null
                      ? "No disponible"
                      : metricas.visualizaciones.toLocaleString("es-AR")}{" "}
                    · Me gusta:{" "}
                    {metricas.me_gusta == null
                      ? "No disponible"
                      : metricas.me_gusta.toLocaleString("es-AR")}{" "}
                    · Comentarios informados:{" "}
                    {metricas.comentarios == null
                      ? "No disponible"
                      : metricas.comentarios.toLocaleString("es-AR")}
                  </p>
                );
              })()}

              {(() => {
                try {
                  const url = new URL(item.url);
                  const esInstagram =
                    ["instagram.com", "www.instagram.com"].includes(
                      url.hostname.toLowerCase(),
                    ) && /^\/(p|reel)\/[^/]+\/?$/.test(url.pathname);
                  return esInstagram ? (
                    <SeguimientoMetricas
                      key={item.url}
                      url={item.url}
                      token={token}
                      plataforma="INSTAGRAM"
                      onMetricas={(direccion, datos) => {
                        setMetricasRanking((anterior) => ({ ...anterior, [direccion]: datos }));
                        setErroresMetricas((anterior) => {
                          const siguiente = { ...anterior };
                          delete siguiente[direccion];
                          return siguiente;
                        });
                      }}
                    />
                  ) : null;
                } catch {
                  return null;
                }
              })()}
            </article>
          ))}
        </section>
      )}
    </div>
  );
}
