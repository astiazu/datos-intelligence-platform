// frontend\src\pages\ObservacionDigitalDetallePage.tsx

import {
  useEffect,
  useState,
} from "react";

import { InformeSocialHistorico } from "../components/InformeSocialHistorico";
import { SeguimientoLongitudinalObservacion } from "../components/SeguimientoLongitudinalObservacion";
import { InformeObservatorioCliente } from "../components/InformeObservatorioCliente";
import { API_URL } from "../api/config";

import type {
  Proyecto,
} from "../types";

import {
  crearIdentificadorObservacion,
  actualizarIdentificadorObservacion,
  obtenerIdentificadoresObservacion,
  obtenerEjecucionesObservacion,
  crearEjecucionObservacion,
  actualizarObservacionDigital,
  iniciarEjecucionObservacion,
  obtenerSugerenciasIdentidad,
  obtenerEvidenciasEjecucion,
  type EvidenciaObservacionDigital,
  type ObservacionDigital,
  type IdentificadorObservacionDigital,
  type EjecucionObservacionDigital,
  type SugerenciaIdentidadDigital,
} from "../api/observacionesDigitales";


// Consolidación reutilizable de etiquetas persistidas, sin vocabulario de entidad.
// Solo une variantes léxicas verificables; no inventa categorías temáticas.
function palabrasDestinatario(valor: string): string[] {
  return valor.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("es").replace(/[^a-z0-9\s]/g, " ")
    .split(/\s+/).filter(Boolean);
}
function etiquetaCanonica(valor: string): string {
  return palabrasDestinatario(valor).join(" ");
}
type GrupoDestinatario = { nombre: string; cantidad: number; etiquetas: string[]; contenidoIds: string[] };
function agruparDestinatarios(informes: Array<{ clasificaciones: Array<{ contenido_id: string; destinatario?: string | null }> }>): GrupoDestinatario[] {
  const registros = new Map<string, { nombre: string; ids: Set<string> }>();
  for (const informe of informes) for (const item of informe.clasificaciones || []) {
    const nombre = (item.destinatario || "").trim() || "Sin destinatario identificado";
    const clave = etiquetaCanonica(nombre);
    const registro = registros.get(clave) || { nombre, ids: new Set<string>() };
    registro.ids.add(item.contenido_id);
    if (nombre.length > registro.nombre.length) registro.nombre = nombre;
    registros.set(clave, registro);
  }
  const entradas = [...registros.values()].sort((a,b) => b.nombre.length-a.nombre.length);
  const grupos: Array<{ nombre: string; etiquetas: Set<string>; ids: Set<string>; tokens: Set<string> }> = [];
  for (const entrada of entradas) {
    const tokens = new Set(palabrasDestinatario(entrada.nombre));
    // Coincidencia estricta: misma secuencia normalizada o mismo conjunto de
    // palabras (orden distinto). No equiparar actores por una palabra común.
    const grupo = grupos.find(g => tokens.size > 0 && tokens.size === g.tokens.size && [...tokens].every(t => g.tokens.has(t)));
    if (grupo) {
      grupo.etiquetas.add(entrada.nombre);
      entrada.ids.forEach(id => grupo.ids.add(id));
    } else grupos.push({ nombre: entrada.nombre, etiquetas: new Set([entrada.nombre]), ids: new Set(entrada.ids), tokens });
  }
  return grupos.map(g => ({ nombre:g.nombre, cantidad:g.ids.size, etiquetas:[...g.etiquetas], contenidoIds:[...g.ids] }))
    .sort((a,b) => b.cantidad-a.cantidad || a.nombre.localeCompare(b.nombre,"es"));
}

type PuntoEvolucion = { mes: string; cantidad: number };

function CurvaPresenciaDocumentada({ puntos }: { puntos: PuntoEvolucion[] }) {
  const ancho = 760;
  const alto = 240;
  const margen = { izquierda: 46, derecha: 18, arriba: 18, abajo: 46 };
  const maximo = Math.max(1, ...puntos.map((p) => p.cantidad));
  const x = (i: number) => margen.izquierda +
    (puntos.length === 1 ? (ancho - margen.izquierda - margen.derecha) / 2 :
      i * (ancho - margen.izquierda - margen.derecha) / (puntos.length - 1));
  const y = (n: number) => alto - margen.abajo -
    n * (alto - margen.arriba - margen.abajo) / maximo;
  const trazo = puntos.map((p, i) => `${i === 0 ? "M" : "L"} ${x(i)} ${y(p.cantidad)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${ancho} ${alto}`} role="img"
      aria-label="Evolución mensual de publicaciones documentadas con fecha verificable"
      style={{ width: "100%", maxWidth: "900px", height: "auto", display: "block" }}>
      <line x1={margen.izquierda} y1={y(0)} x2={ancho - margen.derecha} y2={y(0)} stroke="currentColor" opacity="0.35" />
      <text x={margen.izquierda - 10} y={y(0) + 4} textAnchor="end" fontSize="12" fill="currentColor">0</text>
      <text x={margen.izquierda - 10} y={y(maximo) + 4} textAnchor="end" fontSize="12" fill="currentColor">{maximo}</text>
      {puntos.length > 1 && <path d={trazo} fill="none" stroke="#2563eb" strokeWidth="3" strokeLinejoin="round" />}
      {puntos.map((p, i) => (
        <g key={p.mes}>
          <circle cx={x(i)} cy={y(p.cantidad)} r="5" fill="#2563eb">
            <title>{p.mes}: {p.cantidad} publicación(es)</title>
          </circle>
          {(puntos.length <= 12 || i % Math.ceil(puntos.length / 12) === 0 || i === puntos.length - 1) &&
            <text x={x(i)} y={alto - 17} textAnchor="middle" fontSize="11" fill="currentColor">{p.mes}</text>}
        </g>
      ))}
    </svg>
  );
}

type ObservacionDigitalDetallePageProps = {
  proyecto: Proyecto;
  observacion: ObservacionDigital;
  onVolver: () => void;
};


export function ObservacionDigitalDetallePage({
  proyecto,
  observacion,
  onVolver,
}: ObservacionDigitalDetallePageProps) {
  const [
    identificadores,
    setIdentificadores,
  ] = useState<IdentificadorObservacionDigital[]>([]);

  const [
    ejecuciones,
    setEjecuciones,
  ] = useState<EjecucionObservacionDigital[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [mostrarNuevoIdentificador, setMostrarNuevoIdentificador] =
    useState(false);

  const [tipoIdentificador, setTipoIdentificador] =
    useState("NOMBRE");

  const [valorIdentificador, setValorIdentificador] =
    useState("");

  const [plataformaIdentificador, setPlataformaIdentificador] =
    useState("");

  const [guardandoIdentificador, setGuardandoIdentificador] =
    useState(false);

  const [actualizandoIdentificadorId, setActualizandoIdentificadorId] =
    useState<string | null>(null);

  const [sugerencias, setSugerencias] =
    useState<SugerenciaIdentidadDigital[]>([]);

  const [buscandoSugerencias, setBuscandoSugerencias] =
    useState(false);

  const [sugerenciasConsultadas, setSugerenciasConsultadas] =
    useState(false);

  const [incorporandoSugerencia, setIncorporandoSugerencia] =
    useState<string | null>(null);

  const [mostrarNuevoCorte, setMostrarNuevoCorte] =
    useState(false);

  const [fechaDesdeCorte, setFechaDesdeCorte] =
    useState("");

  const [fechaHastaCorte, setFechaHastaCorte] =
    useState("");

  const [creandoCorte, setCreandoCorte] =
    useState(false);

  const [iniciandoEjecucionId, setIniciandoEjecucionId] =
    useState<string | null>(null);

  const [marcoActual, setMarcoActual] =
    useState(observacion.marco_observacion);

  const [editandoMarco, setEditandoMarco] =
    useState(false);

  const [marcoEdicion, setMarcoEdicion] =
    useState(observacion.marco_observacion);

  const [guardandoMarco, setGuardandoMarco] =
    useState(false);
    
  type InformeHistorico = {
    tipo?: string;
    estado?: string;
    plan_informe?: { tipo_principal?: string; alcance?: string; advertencia?: string; componentes?: Array<{ tipo: string; prioridad: number }> };
    captura_id: string;
    ejecucion_referencia: string;
    marco_analisis: string;
    identidad?: string;
    fecha_publicacion?: string | null;
    origen_fecha_publicacion?: string;
    compatibilidad_temporal?: string;
    incorporacion_documental?: boolean;
    incorporacion_postgresql?: boolean;
    plataforma?: string;
    total_analizados: number;
    distribucion: Record<string, number>;
    advertencia: string;
    clasificaciones: Array<{ contenido_id: string; valoracion_dirigida?: string; destinatario?: string | null; fundamento_valoracion?: string }>;
    referencias_por_contenido_id: Record<string, { autor_publico?: string; fecha_comentario?: string; posicion_captura?: number }>;
    evidencias_originales?: Record<string, { texto?: string; autor?: string; fecha?: string }>;
    resultado_semantico?: {
      metodo_consolidacion?: string;
      hallazgos?: Record<string, Array<{ _hallazgo_id?: string; etiqueta?: string; cantidad_evidencias?: number; evidencias?: Array<{ contenido_id: string }>; descripciones_observadas?: string[]; variantes_etiqueta?: string[] }>>;
      relaciones_semanticas?: Record<string, Array<{ tipo?: string }>>;
      lectura_analitica?: { sintesis_general?: string; conclusiones?: Array<{ titulo?: string; conclusion?: string; contenido_ids?: string[] }>; advertencias?: string[] };
    };
  };
  type NivelInteraccion = { intervenciones?: number; con_contador?: number; sin_contador?: number; reacciones_observadas?: number };
  type CapturaInforme = {
    captura_id: string;
    identidad_publicacion?: string | null;
    fecha_publicacion_rectificada?: string;
    incorporacion_documental_metricas?: boolean;
    ejecucion_vinculada?: string;
    origen_fecha_publicacion?: string;
    plataforma?: string;
    recibida_en?: string;
    ejecucion_referencia?: string;
    analisis_disponible?: boolean;
    informe?: { ejecucion_referencia?: string; tipo?: string } | null;
    metricas_interaccion?: {
      fecha_captura?: string;
      fecha_publicacion?: string | null;
      interacciones_por_nivel?: Record<string, NivelInteraccion>;
      metricas?: Record<string, { valor?: number | null; estado?: string }>;
    } | null;
  };
  const [informesHistoricos, setInformesHistoricos] = useState<InformeHistorico[]>([]);
  const [capturasInforme, setCapturasInforme] = useState<CapturaInforme[]>([]);
  const [incorporandoCaptura, setIncorporandoCaptura] = useState<string | null>(null);
  const [resultadoIncorporacion, setResultadoIncorporacion] = useState<string | null>(null);
  async function incorporarCaptura(capturaId: string) {
    const token = localStorage.getItem("access_token");
    if (!token) { setResultadoIncorporacion("No hay sesión activa."); return; }
    setIncorporandoCaptura(capturaId);
    setResultadoIncorporacion(null);
    try {
      const r = await fetch(`${API_URL}/observaciones-digitales-sociales/observacion/${observacion.id}/capturas/${capturaId}/incorporar-al-corte`, {
        method: "POST", headers: { Authorization: `Bearer ${token}` },
      });
      const data = await r.json();
      if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${r.status}`);
      setResultadoIncorporacion(`Incorporación confirmada: ${data.incorporadas} nuevas; ${data.ya_existentes} existentes. Corte ${data.estado_corte}.`);
      await cargarInformesHistoricos();
    } catch (e) { setResultadoIncorporacion(e instanceof Error ? e.message : "No se pudo incorporar."); }
    finally { setIncorporandoCaptura(null); }
  }
  const [cargandoInformes, setCargandoInformes] = useState(false);
  const [errorInformes, setErrorInformes] = useState<string | null>(null);
  const [advertenciasInformes, setAdvertenciasInformes] = useState<string[]>([]);

  async function cargarInformesHistoricos() {
    setInformesHistoricos([]);
    setCapturasInforme([]);
    setAdvertenciasInformes([]);
    setErrorInformes(null);
    const token = localStorage.getItem("access_token");
    if (!token) { setErrorInformes("No hay sesión activa."); return; }
    setCargandoInformes(true);
    try {
      const url = `${API_URL}/observaciones-digitales-sociales/observacion/${observacion.id}/capturas`;
      const respuesta = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      if (!respuesta.ok) throw new Error(`Error consultando capturas (${respuesta.status}).`);
      const datos: { capturas?: CapturaInforme[] } = await respuesta.json();
      const todas = datos.capturas ?? [];
      setCapturasInforme(todas);
      const analizables = todas.filter(c => c.analisis_disponible || c.informe?.tipo === "CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA");
      const resultados = await Promise.allSettled(analizables.map(async c => {
        const ruta = c.analisis_disponible ? "informe-desde-analisis" : "informe-contextual";
        const r = await fetch(`${url}/${c.captura_id}/${ruta}`, { headers: { Authorization: `Bearer ${token}` } });
        if (!r.ok) throw new Error(`Captura ${c.captura_id.slice(0, 10)}: HTTP ${r.status}`);
        return await r.json() as InformeHistorico;
      }));
      const correctos: InformeHistorico[] = [];
      const fallos: string[] = [];
      resultados.forEach((r, i) => {
        if (r.status === "fulfilled") correctos.push(r.value);
        else fallos.push(`${analizables[i].captura_id.slice(0, 10)}: ${String(r.reason)}`);
      });
      // La asociación al corte se decide en la presentación, no se inventa al recuperar antecedentes.
      setInformesHistoricos(correctos);
      setAdvertenciasInformes(fallos);
    } catch (e) {
      setErrorInformes(e instanceof Error ? e.message : "No se pudieron recuperar los informes.");
    } finally { setCargandoInformes(false); }
  }

  const [corteSeleccionadoId, setCorteSeleccionadoId] = useState<string | null>(null);
  const [vistaCorte, setVistaCorte] = useState<
    "informe" | "evidencias" | "cliente" | null
  >(null);

  const gruposCapturas = Object.entries(capturasInforme.reduce<Record<string, CapturaInforme[]>>((grupos, c) => {
    // Sin identidad verificable no se agrupan capturas por nombre ni por plataforma.
    const identidad = c.identidad_publicacion?.trim();
    const clave = identidad && !["DESCONOCIDA", "NO_DETERMINADA", "UNKNOWN"].includes(identidad.toUpperCase()) ? identidad : `CAPTURA:${c.captura_id}`;
    (grupos[clave] ??= []).push(c);
    return grupos;
  }, {})).map(([identidad, capturas]) => ({
    identidad,
    capturas: [...capturas].sort((a, b) =>
      (a.metricas_interaccion?.fecha_captura || a.recibida_en || "").localeCompare(b.metricas_interaccion?.fecha_captura || b.recibida_en || "")),
  }));

  const corteActual = ejecuciones.find(e => e.id === corteSeleccionadoId);
  const informeCorte = informesHistoricos.filter(i => i.ejecucion_referencia === corteSeleccionadoId && i.incorporacion_postgresql === true);
  const informesComplementarios = informesHistoricos.filter(i => !informeCorte.includes(i));
  const informeParaMostrar = [...informeCorte, ...informesComplementarios];
  const distribucionInforme = (informes: InformeHistorico[]) => informes.reduce<Record<string, number>>((total, informe) => {
    for (const [clave, valor] of Object.entries(informe.distribucion || {})) total[clave] = (total[clave] || 0) + valor;
    return total;
  }, {});
  const totalClasificado = (informes: InformeHistorico[]) => informes.reduce((n, i) => n + i.total_analizados, 0);
  const formatearFechaCaptura = (c: CapturaInforme) => {
    const valor = c.metricas_interaccion?.fecha_captura || c.recibida_en;
    return valor && !Number.isNaN(new Date(valor).getTime()) ? new Date(valor).toLocaleString("es-AR") : "Fecha no disponible";
  };
  const datoNivel = (c: CapturaInforme, nivel: string, campo: keyof NivelInteraccion): number | null => {
    const valor = c.metricas_interaccion?.interacciones_por_nivel?.[nivel]?.[campo];
    return typeof valor === "number" && Number.isFinite(valor) ? valor : null;
  };
  const datoPublicacion = (c: CapturaInforme, campo: string): number | null => {
    const indicador = c.metricas_interaccion?.metricas?.[campo];
    return indicador?.estado === "OBSERVADO" && typeof indicador.valor === "number" ? indicador.valor : null;
  };
  const mostrarNumero = (n: number | null) => n === null ? "No recuperado" : n.toLocaleString("es-AR");
  const variacion = (a: number | null, b: number | null) => a === null || b === null ? "No comparable" : `${b - a >= 0 ? "+" : ""}${(b - a).toLocaleString("es-AR")}`;

  // P4.8.9 / Paso 2: dashboard derivado de los contratos existentes, sin nuevas consultas.
  // Los snapshots de una misma publicación no se suman entre sí.
  const informesDashboard = informeCorte;
  const totalDashboard = totalClasificado(informesDashboard);
  const destinatariosDashboard = agruparDestinatarios(informesDashboard);
  const maxDestinatarioDashboard = Math.max(1, ...destinatariosDashboard.map(g => g.cantidad));
  // Usar la consolidación semántica YA persistida y validada por el backend.
  // No se suman snapshots ni se inventan equivalencias entre etiquetas.
  const temasDashboard = informesDashboard.flatMap(informe =>
    (informe.resultado_semantico?.hallazgos?.temas || []).map(tema => ({ ...tema, captura_id: informe.captura_id }))
  ).sort((a, b) => (b.evidencias?.length || 0) - (a.evidencias?.length || 0));
  const maxTemaDashboard = Math.max(1, ...temasDashboard.map(t => t.evidencias?.length || 0));
  const lecturasDashboard = informesDashboard.filter(i => i.resultado_semantico?.lectura_analitica);
  const relacionesDashboard = informesDashboard.reduce((n, i) => n +
    Object.values(i.resultado_semantico?.relaciones_semanticas || {}).reduce((a: number, v: Array<{ tipo?: string }>) => a + v.length, 0), 0);

  const resumenDashboard = gruposCapturas.map(grupo => {
    const medibles = grupo.capturas.filter(c => c.metricas_interaccion?.interacciones_por_nivel);
    const ultima = medibles[medibles.length - 1];
    const primero = medibles[0];
    const nivel = (c: CapturaInforme | undefined, tipo: string, campo: keyof NivelInteraccion) => c ? datoNivel(c, tipo, campo) : null;
    const totalReacciones = (c: CapturaInforme | undefined) => {
      const comentarios = nivel(c, "COMENTARIO", "reacciones_observadas");
      const respuestas = nivel(c, "RESPUESTA", "reacciones_observadas");
      return comentarios === null || respuestas === null ? null : comentarios + respuestas;
    };
    return { ...grupo, primero, ultima, comentarios: nivel(ultima, "COMENTARIO", "intervenciones"),
      respuestas: nivel(ultima, "RESPUESTA", "intervenciones"), reacciones: totalReacciones(ultima),
      reaccionesPrimera: totalReacciones(primero),
      fechaPublicacion: grupo.capturas.find(c => c.fecha_publicacion_rectificada)?.fecha_publicacion_rectificada || null,
      clasificada: grupo.capturas.some(c => informesDashboard.some(i => i.captura_id === c.captura_id)),
    };
  });
  const tarjetasDashboard: Array<{ titulo: string; valor: string; nota: string }> = [
    { titulo: "Publicaciones", valor: String(gruposCapturas.length), nota: "Identidades diferenciadas" },
    { titulo: "Capturas", valor: String(capturasInforme.length), nota: "Momentos de observación" },
    { titulo: "Publicaciones con análisis", valor: String(resumenDashboard.filter(g => g.clasificada).length), nota: `De ${gruposCapturas.length} publicaciones` },
    { titulo: "Intervenciones clasificadas", valor: totalDashboard.toLocaleString("es-AR"), nota: "Sin duplicar snapshots" },
  ];
  const barraDashboard = (valor: number, maximo: number) => ({
    background: "#2563eb", height: 12, borderRadius: 6,
    width: `${Math.max(0, Math.min(100, 100 * valor / Math.max(1, maximo)))}%`,
  });

  const [evidenciasCorte, setEvidenciasCorte] = useState<EvidenciaObservacionDigital[]>([]);
  const [cargandoEvidencias, setCargandoEvidencias] = useState(false);
  const [errorEvidencias, setErrorEvidencias] = useState<string | null>(null);

  const [puntosEvolucion, setPuntosEvolucion] = useState<PuntoEvolucion[]>([]);
  const [cargandoEvolucion, setCargandoEvolucion] = useState(false);
  const [evolucionConsultada, setEvolucionConsultada] = useState(false);
  const [errorEvolucion, setErrorEvolucion] = useState<string | null>(null);
  const [sinFecha, setSinFecha] = useState(0);
  const [documentosUnicos, setDocumentosUnicos] = useState(0);

  async function cargarEvolucion() {
    const token = localStorage.getItem("access_token");
    if (!token) { setErrorEvolucion("No hay una sesión activa."); return; }
    setCargandoEvolucion(true);
    setErrorEvolucion(null);
    setEvolucionConsultada(false);
    try {
      const cortes = ejecuciones.filter((c) => c.estado === "FINALIZADA" || c.estado === "PARCIAL");
      // Los cortes pueden contener nuevas versiones de una misma publicación.
      // Se cuenta una sola vez cada URL; nunca se suman snapshots como menciones nuevas.
      const unicos = new Map<string, EvidenciaObservacionDigital>();
      let fallos = 0;
      for (let inicio = 0; inicio < cortes.length; inicio += 4) {
        const grupo = await Promise.allSettled(cortes.slice(inicio, inicio + 4).map((c) =>
          obtenerEvidenciasEjecucion(c.id, token)
        ));
        grupo.forEach((resultado) => {
          if (resultado.status === "rejected") { fallos += 1; return; }
          resultado.value.evidencias.forEach((e) => {
            const clave = (e.url || "").trim().toLowerCase() || e.evidencia_id;
            const previa = unicos.get(clave);
            // Priorizar la versión con fecha identificada si la hubiera.
            if (!previa || (previa.temporalidad !== "FECHA_IDENTIFICADA" && e.temporalidad === "FECHA_IDENTIFICADA")) {
              unicos.set(clave, e);
            }
          });
        });
      }
      if (fallos) throw new Error(`No se pudieron consultar ${fallos} corte(s). No se muestra una curva incompleta.`);
      const conteo = new Map<string, number>();
      let excluidas = 0;
      unicos.forEach((e) => {
        if (e.temporalidad !== "FECHA_IDENTIFICADA" || !e.publicado_en) { excluidas++; return; }
        const fecha = new Date(e.publicado_en);
        if (Number.isNaN(fecha.getTime())) { excluidas++; return; }
        const mes = `${fecha.getUTCFullYear()}-${String(fecha.getUTCMonth() + 1).padStart(2, "0")}`;
        conteo.set(mes, (conteo.get(mes) || 0) + 1);
      });
      setPuntosEvolucion([...conteo.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([mes, cantidad]) => ({ mes, cantidad })));
      setDocumentosUnicos(unicos.size);
      setSinFecha(excluidas);
      setEvolucionConsultada(true);
    } catch (err) {
      setPuntosEvolucion([]);
      setErrorEvolucion(err instanceof Error ? err.message : "No se pudo calcular la evolución.");
    } finally { setCargandoEvolucion(false); }
  }

  useEffect(() => {
    void cargarDatos();
  }, [observacion.id]);


  // Consultar el estado persistido mientras exista un corte en ejecución.
  // No se relanza el motor ni se modifica ninguna evidencia.
  const hayCortesEnProceso = ejecuciones.some((c) => c.estado === "EN_PROCESO");
  const [errorSeguimiento, setErrorSeguimiento] = useState<string | null>(null);

  useEffect(() => {
    if (!hayCortesEnProceso) return;
    let activo = true;
    let consultando = false;
    const consultar = async () => {
      if (consultando || !activo) return;
      const token = localStorage.getItem("access_token");
      if (!token) {
        if (activo) setErrorSeguimiento("Sesión no disponible para consultar el estado.");
        return;
      }
      consultando = true;
      try {
        const cortes = await obtenerEjecucionesObservacion(observacion.id, token);
        if (activo) {
          setEjecuciones(cortes);
          setErrorSeguimiento(null);
        }
      } catch (err) {
        if (activo) setErrorSeguimiento(err instanceof Error ? err.message : "No se pudo actualizar el estado.");
      } finally {
        consultando = false;
      }
    };
    const intervalo = window.setInterval(() => { void consultar(); }, 5000);
    return () => { activo = false; window.clearInterval(intervalo); };
  }, [observacion.id, hayCortesEnProceso]);

  async function cargarDatos() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      setCargando(false);
      return;
    }

    setCargando(true);
    setError(null);

    try {
      const [
        identificadoresData,
        ejecucionesData,
      ] = await Promise.all([
        obtenerIdentificadoresObservacion(
          observacion.id,
          token
        ),
        obtenerEjecucionesObservacion(
          observacion.id,
          token
        ),
      ]);

      setIdentificadores(identificadoresData);
      setEjecuciones(ejecucionesData);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo cargar la observación digital."
      );
    } finally {
      setCargando(false);
    }
  }

  function abrirInforme(ejecucionId: string) {
    setCorteSeleccionadoId(ejecucionId);
    setVistaCorte("informe");
    void cargarInformesHistoricos();

    window.setTimeout(() => {
      document.getElementById("resultado-observatorio")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 100);
  }  

  function abrirInformeCliente(ejecucionId: string) {
    setCorteSeleccionadoId(ejecucionId);
    setVistaCorte("cliente");
    void cargarInformesHistoricos();

    window.setTimeout(() => {
      document.getElementById("resultado-observatorio")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 100);
  }

  async function seleccionarCorte(ejecucionId: string) {
    setCorteSeleccionadoId(ejecucionId);

    setVistaCorte("evidencias");

    window.setTimeout(() => {
      document.getElementById("resultado-observatorio")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 100);    

    setEvidenciasCorte([]);
    setErrorEvidencias(null);
    const token = localStorage.getItem("access_token");
    if (!token) {
      setErrorEvidencias("No hay una sesión activa.");
      return;
    }
    setCargandoEvidencias(true);
    try {
      const resultado = await obtenerEvidenciasEjecucion(ejecucionId, token);
      setEvidenciasCorte(resultado.evidencias);
    } catch (error) {
      setErrorEvidencias(error instanceof Error ? error.message : "No se pudieron recuperar las evidencias.");
    } finally {
      setCargandoEvidencias(false);
    }
  }

  async function guardarIdentificador() {
    const valorLimpio =
      valorIdentificador.trim();

    if (!valorLimpio) {
      setError(
        "Ingresá el valor del identificador."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setGuardandoIdentificador(true);
    setError(null);

    try {
      const nuevo =
        await crearIdentificadorObservacion(
          {
            observacion_digital_id:
              observacion.id,
            tipo: tipoIdentificador,
            valor: valorLimpio,
            plataforma:
              plataformaIdentificador.trim() ||
              null,
            origen: "MANUAL",
            verificado: false,
            activo: true,
          },
          token
        );

      setIdentificadores((actuales) => [
        ...actuales,
        nuevo,
      ]);

      setTipoIdentificador("NOMBRE");
      setValorIdentificador("");
      setPlataformaIdentificador("");
      setMostrarNuevoIdentificador(false);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo agregar el identificador."
      );
    } finally {
      setGuardandoIdentificador(false);
    }
  }


  async function cambiarEstadoIdentificador(
    identificador: IdentificadorObservacionDigital
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setActualizandoIdentificadorId(
      identificador.id
    );
    setError(null);

    try {
      const actualizado =
        await actualizarIdentificadorObservacion(
          identificador.id,
          {
            activo: !identificador.activo,
          },
          token
        );

      setIdentificadores((actuales) =>
        actuales.map((item) =>
          item.id === actualizado.id
            ? actualizado
            : item
        )
      );
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo actualizar el identificador."
      );
    } finally {
      setActualizandoIdentificadorId(null);
    }
  }

  async function buscarSugerenciasIdentidad() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setBuscandoSugerencias(true);
    setSugerenciasConsultadas(false);
    setError(null);

    try {
      const resultado =
        await obtenerSugerenciasIdentidad(
          observacion.id,
          token
        );

      setSugerencias(resultado);
      setSugerenciasConsultadas(true);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudieron obtener sugerencias de identidad."
      );
    } finally {
      setBuscandoSugerencias(false);
    }
  }

  async function incorporarSugerencia(
    sugerencia: SugerenciaIdentidadDigital
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    const clave =
      `${sugerencia.tipo}:${sugerencia.valor}`;

    setIncorporandoSugerencia(clave);
    setError(null);

    try {
      const nuevo =
        await crearIdentificadorObservacion(
          {
            observacion_digital_id:
              observacion.id,
            tipo: sugerencia.tipo,
            valor: sugerencia.valor,
            plataforma: sugerencia.plataforma,
            origen: "SUGERIDO_DATOS",
            verificado: false,
            activo: true,
          },
          token
        );

      setIdentificadores((actuales) => [
        ...actuales,
        nuevo,
      ]);

      setSugerencias((actuales) =>
        actuales.filter(
          (item) =>
            !(
              item.tipo === sugerencia.tipo &&
              item.valor === sugerencia.valor
            )
        )
      );
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo incorporar la sugerencia."
      );
    } finally {
      setIncorporandoSugerencia(null);
    }
  }

  async function guardarMarco() {
    const marcoLimpio = marcoEdicion.trim();

    if (!marcoLimpio) {
      setError("El Marco de Observación no puede quedar vacío.");
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setGuardandoMarco(true);
    setError(null);

    try {
      const actualizada =
        await actualizarObservacionDigital(
          observacion.id,
          {
            marco_observacion: marcoLimpio,
          },
          token
        );

      setMarcoActual(actualizada.marco_observacion);
      setMarcoEdicion(actualizada.marco_observacion);
      setEditandoMarco(false);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo actualizar el Marco de Observación."
      );
    } finally {
      setGuardandoMarco(false);
    }
  }  
  async function crearNuevoCorte() {
    if (!fechaDesdeCorte || !fechaHastaCorte) {
      setError("Seleccioná las fechas desde y hasta del corte.");
      return;
    }

    if (fechaHastaCorte < fechaDesdeCorte) {
      setError(
        "La fecha hasta no puede ser anterior a la fecha desde."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setCreandoCorte(true);
    setError(null);

    try {
      const nuevaEjecucion =
        await crearEjecucionObservacion(
          observacion.id,
          {
            fecha_desde: `${fechaDesdeCorte}:00-03:00`,
            fecha_hasta: `${fechaHastaCorte}:00-03:00`,
          },
          token
        );

      setEjecuciones((actuales) =>
        [...actuales, nuevaEjecucion].sort(
          (a, b) =>
            a.numero_corte - b.numero_corte
        )
      );

      setFechaDesdeCorte("");
      setFechaHastaCorte("");
      setMostrarNuevoCorte(false);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo crear el corte de observación."
      );
    } finally {
      setCreandoCorte(false);
    }
  }

  async function iniciarEjecucion(
    ejecucionId: string
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setIniciandoEjecucionId(ejecucionId);
    setError(null);

    try {
      const actualizada =
        await iniciarEjecucionObservacion(
          ejecucionId,
          token
        );

      setEjecuciones((actuales) =>
        actuales.map((ejecucion) =>
          ejecucion.id === actualizada.id
            ? actualizada
            : ejecucion
        )
      );
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo iniciar la observación."
      );
    } finally {
      setIniciandoEjecucionId(null);
    }
  }

  return (
    <div>
      <style>{`@keyframes datos-observacion-giro { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
      <button
        type="button"
        onClick={onVolver}
        style={{
          marginBottom: "20px",
          padding: "8px 12px",
          cursor: "pointer",
        }}
      >
        ← Volver al proyecto
      </button>


      <section className="dashboard-section">
        <p
          style={{
            margin: 0,
            fontSize: "0.8rem",
            fontWeight: 700,
            textTransform: "uppercase",
            opacity: 0.7,
          }}
        >
          Observación digital
        </p>

        <h1>{observacion.nombre}</h1>

        <p>
          <strong>Proyecto:</strong>{" "}
          {proyecto.nombre}
        </p>

        {observacion.descripcion && (
          <p>{observacion.descripcion}</p>
        )}

        <p>
          <strong>Estado:</strong>{" "}
          {observacion.estado}
        </p>
      </section>


      <SeguimientoLongitudinalObservacion observacionId={observacion.id} />


      <section className="dashboard-section" style={{ marginTop: "24px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
          <div>
            <h2>Evolución de presencia digital documentada</h2>
            <p>Publicaciones únicas con fecha verificable, agrupadas por mes de publicación.</p>
          </div>
          <button type="button" onClick={() => void cargarEvolucion()}
            disabled={cargandoEvolucion || cargando || ejecuciones.length === 0}
            style={{ padding: "10px 14px", cursor: "pointer" }}>
            {cargandoEvolucion ? "Consultando cortes..." : evolucionConsultada ? "Actualizar evolución" : "Ver evolución"}
          </button>
        </div>
        {errorEvolucion && <p role="alert">{errorEvolucion}</p>}
        {evolucionConsultada && (
          <>
            <p><strong>{documentosUnicos}</strong> publicaciones documentadas únicas; <strong>{sinFecha}</strong> sin fecha verificable, excluidas de la curva.</p>
            {puntosEvolucion.length > 0 ? <CurvaPresenciaDocumentada puntos={puntosEvolucion} /> :
              <p>No hay publicaciones con fecha verificable para construir una curva temporal.</p>}
            <p style={{ fontSize: "0.9rem", opacity: 0.8 }}>
              Fuente: evidencias persistidas en cortes finalizados o parciales. Los meses sin documentos no se representan como ausencia de presencia.
              Esta curva mide publicaciones documentadas, no sentimiento ni reputación. Reinspecciones de una misma URL no suman nuevas publicaciones.
            </p>
          </>
        )}
      </section>

      <InformeSocialHistorico observacionId={observacion.id} />

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "16px",
          }}
        >
          <div>
            <h2>Marco de Observación</h2>

            <p>
              Define qué debe observar DATOS y los límites
              con los que debe interpretarse la evidencia.
            </p>
          </div>

          {!editandoMarco && (
            <button
              type="button"
              onClick={() => {
                setMarcoEdicion(marcoActual);
                setEditandoMarco(true);
                setError(null);
              }}
              style={{
                padding: "10px 14px",
                cursor: "pointer",
              }}
            >
              Editar marco
            </button>
          )}
        </div>

        {editandoMarco ? (
          <div style={{ marginTop: "16px" }}>
            <textarea
              value={marcoEdicion}
              onChange={(event) =>
                setMarcoEdicion(event.target.value)
              }
              rows={12}
              style={{
                display: "block",
                width: "100%",
                boxSizing: "border-box",
                padding: "12px",
                resize: "vertical",
              }}
            />

            <div
              style={{
                display: "flex",
                gap: "10px",
                marginTop: "12px",
              }}
            >
              <button
                type="button"
                onClick={() => void guardarMarco()}
                disabled={guardandoMarco}
                style={{
                  padding: "10px 14px",
                  cursor: guardandoMarco
                    ? "default"
                    : "pointer",
                }}
              >
                {guardandoMarco
                  ? "Guardando..."
                  : "Guardar marco"}
              </button>

              <button
                type="button"
                onClick={() => {
                  setMarcoEdicion(marcoActual);
                  setEditandoMarco(false);
                  setError(null);
                }}
                disabled={guardandoMarco}
                style={{
                  padding: "10px 14px",
                  cursor: "pointer",
                }}
              >
                Cancelar
              </button>
            </div>
          </div>
        ) : (
          <div
            style={{
              marginTop: "16px",
              padding: "16px",
              border: "1px solid #ddd",
              borderRadius: "8px",
              whiteSpace: "pre-wrap",
            }}
          >
            {marcoActual}
          </div>
        )}
      </section>


      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "16px",
          }}
        >
          <div>
            <h2>Identidad de búsqueda</h2>

            <p>
              Identificadores utilizados para reconocer
              al objeto de análisis en las fuentes observadas.
            </p>
          </div>
          <button
            type="button"
            onClick={() =>
              void buscarSugerenciasIdentidad()
            }
            disabled={buscandoSugerencias}
            style={{
              padding: "10px 14px",
              cursor: buscandoSugerencias
                ? "default"
                : "pointer",
            }}
          >
            {buscandoSugerencias
              ? "Buscando..."
              : "Sugerir identificadores"}
          </button>
          <button
            type="button"
            onClick={() => {
              setMostrarNuevoIdentificador(
                (actual) => !actual
              );
              setError(null);
            }}
            style={{
              padding: "10px 14px",
              cursor: "pointer",
            }}
          >
            {mostrarNuevoIdentificador
              ? "Cancelar"
              : "+ Agregar identificador"}
          </button>
        </div>


        {sugerenciasConsultadas &&
          sugerencias.length === 0 && (
            <p style={{ marginTop: "16px" }}>
              DATOS no encontró nuevos identificadores sugeridos.
            </p>
          )}

        {sugerencias.length > 0 && (
          <div
            className="dashboard-cards"
            style={{ marginTop: "16px" }}
          >
            {sugerencias.map((sugerencia) => {
              const clave =
                `${sugerencia.tipo}:${sugerencia.valor}`;

              return (
                <article
                  key={clave}
                  className="dashboard-card"
                >
                  <h3>{sugerencia.valor}</h3>

                  <p>
                    <strong>Tipo:</strong>{" "}
                    {sugerencia.tipo}
                  </p>

                  {sugerencia.plataforma && (
                    <p>
                      <strong>Plataforma:</strong>{" "}
                      {sugerencia.plataforma}
                    </p>
                  )}

                  <p>
                    <strong>Origen:</strong>{" "}
                    {sugerencia.origen}
                  </p>

                  <p>{sugerencia.motivo}</p>

                  <button
                    type="button"
                    onClick={() =>
                      void incorporarSugerencia(
                        sugerencia
                      )
                    }
                    disabled={
                      incorporandoSugerencia === clave
                    }
                    style={{
                      padding: "8px 12px",
                      cursor:
                        incorporandoSugerencia === clave
                          ? "default"
                          : "pointer",
                    }}
                  >
                    {incorporandoSugerencia === clave
                      ? "Incorporando..."
                      : "Incorporar"}
                  </button>
                </article>
              );
            })}
          </div>
        )}

        {mostrarNuevoIdentificador && (
          <div
            style={{
              marginTop: "16px",
              padding: "16px",
              border: "1px solid #ddd",
              borderRadius: "8px",
            }}
          >
            <h3>Nuevo identificador</h3>

            <div style={{ marginTop: "12px" }}>
              <label>
                Tipo
                <select
                  value={tipoIdentificador}
                  onChange={(event) =>
                    setTipoIdentificador(
                      event.target.value
                    )
                  }
                  style={{
                    display: "block",
                    width: "100%",
                    marginTop: "6px",
                    padding: "10px",
                  }}
                >
                  <option value="NOMBRE">
                    Nombre
                  </option>
                  <option value="VARIANTE">
                    Variante
                  </option>
                  <option value="USUARIO">
                    Usuario / cuenta
                  </option>
                  <option value="HASHTAG">
                    Hashtag
                  </option>
                  <option value="OTRO">
                    Otro
                  </option>
                </select>
              </label>
            </div>

            <div style={{ marginTop: "12px" }}>
              <label>
                Valor
                <input
                  type="text"
                  value={valorIdentificador}
                  onChange={(event) =>
                    setValorIdentificador(
                      event.target.value
                    )
                  }
                  style={{
                    display: "block",
                    width: "100%",
                    boxSizing: "border-box",
                    marginTop: "6px",
                    padding: "10px",
                  }}
                />
              </label>
            </div>

            <div style={{ marginTop: "12px" }}>
              <label>
                Plataforma (opcional)
                <input
                  type="text"
                  value={
                    plataformaIdentificador
                  }
                  onChange={(event) =>
                    setPlataformaIdentificador(
                      event.target.value
                    )
                  }
                  placeholder="Ej.: Instagram, Facebook, YouTube"
                  style={{
                    display: "block",
                    width: "100%",
                    boxSizing: "border-box",
                    marginTop: "6px",
                    padding: "10px",
                  }}
                />
              </label>
            </div>

            <button
              type="button"
              onClick={guardarIdentificador}
              disabled={guardandoIdentificador}
              style={{
                marginTop: "16px",
                padding: "10px 14px",
                cursor: guardandoIdentificador
                  ? "default"
                  : "pointer",
              }}
            >
              {guardandoIdentificador
                ? "Guardando..."
                : "Agregar identificador"}
            </button>
          </div>
        )}


        {cargando ? (
          <p>Cargando identidad...</p>
        ) : identificadores.length === 0 ? (
          <p>
            Todavía no hay identificadores registrados.
          </p>
        ) : (
          <div
            className="dashboard-cards"
            style={{ marginTop: "16px" }}
          >
            {identificadores.map(
              (identificador) => (
                <article
                  key={identificador.id}
                  className="dashboard-card"
                >
                  <h3>{identificador.valor}</h3>

                  <p>
                    <strong>Tipo:</strong>{" "}
                    {identificador.tipo}
                  </p>

                  {identificador.plataforma && (
                    <p>
                      <strong>Plataforma:</strong>{" "}
                      {identificador.plataforma}
                    </p>
                  )}

                  <p>
                    <strong>Origen:</strong>{" "}
                    {identificador.origen}
                  </p>

                  <p>
                    <strong>Verificado:</strong>{" "}
                    {identificador.verificado
                      ? "Sí"
                      : "No"}
                  </p>

                  <p>
                    <strong>Activo:</strong>{" "}
                    {identificador.activo
                      ? "Sí"
                      : "No"}
                  </p>

                  <button
                    type="button"
                    onClick={() =>
                      void cambiarEstadoIdentificador(
                        identificador
                      )
                    }
                    disabled={
                      actualizandoIdentificadorId ===
                      identificador.id
                    }
                    style={{
                      marginTop: "10px",
                      padding: "8px 12px",
                      cursor:
                        actualizandoIdentificadorId ===
                        identificador.id
                          ? "default"
                          : "pointer",
                    }}
                  >
                    {actualizandoIdentificadorId ===
                    identificador.id
                      ? "Actualizando..."
                      : identificador.activo
                        ? "Desactivar"
                        : "Activar"}
                  </button>
                </article>
              )
            )}
          </div>
        )}
      </section>


      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "16px",
          }}
        >
          <div>
            <h2>Cortes de observación</h2>

            <p>
              Cada corte conserva el Marco y la identidad
              utilizados en el momento de su creación.
            </p>
          </div>

          <button
            type="button"
            onClick={() => {
              setMostrarNuevoCorte(
                (actual) => !actual
              );
              setError(null);
            }}
            style={{
              padding: "10px 14px",
              cursor: "pointer",
            }}
          >
            {mostrarNuevoCorte
              ? "Cancelar"
              : "+ Nuevo corte"}
          </button>
        </div>

        {mostrarNuevoCorte && (
          <div
            style={{
              marginTop: "16px",
              padding: "16px",
              border: "1px solid #ddd",
              borderRadius: "8px",
            }}
          >
            <h3>Nuevo corte de observación</h3>

            <p>
              Al crear el corte, DATOS congelará el Marco
              y los identificadores activos actuales.
            </p>

            <div
              style={{
                display: "grid",
                gridTemplateColumns:
                  "repeat(auto-fit, minmax(220px, 1fr))",
                gap: "16px",
                marginTop: "12px",
              }}
            >
              <label>
                Desde
                <input
                  type="datetime-local"
                  value={fechaDesdeCorte}
                  onChange={(event) =>
                    setFechaDesdeCorte(
                      event.target.value
                    )
                  }
                  style={{
                    display: "block",
                    width: "100%",
                    boxSizing: "border-box",
                    marginTop: "6px",
                    padding: "10px",
                  }}
                />
              </label>

              <label>
                Hasta
                <input
                  type="datetime-local"
                  value={fechaHastaCorte}
                  onChange={(event) =>
                    setFechaHastaCorte(
                      event.target.value
                    )
                  }
                  style={{
                    display: "block",
                    width: "100%",
                    boxSizing: "border-box",
                    marginTop: "6px",
                    padding: "10px",
                  }}
                />
              </label>
            </div>

            <button
              type="button"
              onClick={() =>
                void crearNuevoCorte()
              }
              disabled={creandoCorte}
              style={{
                marginTop: "16px",
                padding: "10px 14px",
                cursor: creandoCorte
                  ? "default"
                  : "pointer",
              }}
            >
              {creandoCorte
                ? "Creando..."
                : "Crear corte"}
            </button>
          </div>
        )}

        {cargando ? (
          <p>Cargando cortes...</p>
        ) : ejecuciones.length === 0 ? (
          <p>
            Todavía no hay cortes de observación.
          </p>
        ) : (
          <div
            className="dashboard-cards"
            style={{ marginTop: "16px" }}
          >
            {ejecuciones.map((ejecucion) => (
              <article
                key={ejecucion.id}
                className="dashboard-card"
              >
                <h3>
                  O{ejecucion.numero_corte}
                </h3>

                <p>
                  <strong>Estado:</strong>{" "}
                  {ejecucion.estado}
                </p>

                {ejecucion.estado === "EN_PROCESO" && (
                  <div role="status" aria-live="polite" style={{ marginTop: "10px", padding: "12px", border: "1px solid #cbd5e1", borderRadius: "8px" }}>
                    <span aria-hidden="true" style={{ display: "inline-block", marginRight: "8px", animation: "datos-observacion-giro 1s linear infinite" }}>◌</span>
                    <strong>Procesando observación O{ejecucion.numero_corte}…</strong>
                    <p style={{ margin: "6px 0 0" }}>El estado se consulta automáticamente cada 5 segundos. No es necesario actualizar la página.</p>
                    {errorSeguimiento && <p role="alert">No se pudo consultar el estado: {errorSeguimiento}</p>}
                  </div>
                )}
                {ejecucion.estado === "PARCIAL" && (
                  <p role="status">La ejecución terminó parcialmente. Consultá las evidencias para conocer lo recuperado.</p>
                )}
                {ejecucion.estado === "FINALIZADA" && (
                  <p role="status">La ejecución finalizó. Podés consultar las evidencias registradas.</p>
                )}

                <p>
                  <strong>Desde:</strong>{" "}
                  {new Date(
                    ejecucion.fecha_desde
                  ).toLocaleString("es-AR")}
                </p>

                <p>
                  <strong>Hasta:</strong>{" "}
                  {new Date(
                    ejecucion.fecha_hasta
                  ).toLocaleString("es-AR")}
                </p>

                <p>
                  <strong>
                    Identificadores congelados:
                  </strong>{" "}
                  {ejecucion.identidad_snapshot.length}
                </p>
                {ejecucion.estado === "PENDIENTE" && (
                  <button
                    type="button"
                    onClick={() =>
                      void iniciarEjecucion(ejecucion.id)
                    }
                    disabled={
                      iniciandoEjecucionId === ejecucion.id
                    }
                    style={{
                      marginTop: "10px",
                      padding: "8px 12px",
                      cursor:
                        iniciandoEjecucionId === ejecucion.id
                          ? "default"
                          : "pointer",
                    }}
                  >
                    {iniciandoEjecucionId === ejecucion.id
                      ? "Iniciando..."
                      : "Ejecutar observación"}
                  </button>
                )}                
                {(
                  <button
                    type="button"
                    onClick={() => abrirInforme(ejecucion.id)}
                    style={{
                      marginTop: "10px",
                      marginLeft: "8px",
                      padding: "8px 12px",
                      cursor: "pointer",
                      fontWeight: 700,
                    }}
                  >
                    Consultar análisis del corte
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => abrirInformeCliente(ejecucion.id)}
                  style={{
                    marginTop: "10px",
                    marginLeft: "8px",
                    padding: "8px 14px",
                    cursor: "pointer",
                    fontWeight: 700,
                    backgroundColor: "#1d4ed8",
                    color: "#ffffff",
                    border: "1px solid #1d4ed8",
                    borderRadius: "6px",
                  }}
                >
                  Ver informe
                </button>                

                <button
                  type="button"
                  onClick={() => void seleccionarCorte(ejecucion.id)}
                  style={{
                    marginTop: "10px",
                    marginLeft: "8px",
                    padding: "8px 12px",
                    cursor: "pointer",
                  }}
                >
                  {corteSeleccionadoId === ejecucion.id && vistaCorte === "evidencias"
                    ? "Actualizar evidencias"
                    : "Ver evidencias"}
                </button>
              </article>
            ))}
          </div>
        )}
      </section>


      {vistaCorte === "informe" && corteSeleccionadoId && (
        <section id="resultado-observatorio" className="dashboard-section" style={{ marginTop: 24 }}>
          <h2>Informe de observación digital · O{corteActual?.numero_corte}</h2>
          <p><strong>Estado del corte:</strong> {corteActual?.estado || "No disponible"}. <strong>Período:</strong> {corteActual ? `${new Date(corteActual.fecha_desde).toLocaleDateString("es-AR")} al ${new Date(corteActual.fecha_hasta).toLocaleDateString("es-AR")}` : "No disponible"}.</p>
          <p>Este informe distingue los resultados incorporados al corte de los antecedentes sociales disponibles. Una captura histórica no acredita por sí sola actividad dentro del período observado.</p>
          {cargandoInformes && <p role="status">Recuperando análisis y métricas persistidas…</p>}
          {resultadoIncorporacion && <p role="status">{resultadoIncorporacion}</p>}
          {informesHistoricos.filter(i => i.ejecucion_referencia === corteSeleccionadoId && !i.incorporacion_postgresql && i.estado !== "HISTORICO_FUERA_DEL_CORTE" && i.fecha_publicacion).map(i => (
            <button key={i.captura_id} type="button" disabled={incorporandoCaptura !== null}
              onClick={() => void incorporarCaptura(i.captura_id)}>
              {incorporandoCaptura === i.captura_id ? "Incorporando…" : `Incorporar captura ${i.captura_id.slice(0, 10)} al corte`}
            </button>
          ))}
          {errorInformes && <p role="alert">{errorInformes}</p>}
          {!cargandoInformes && !errorInformes && <>
            {capturasInforme.some(c => c.fecha_publicacion_rectificada === '2026-10-07') && <p role="status"><strong>Rectificación temporal:</strong> las capturas identificadas de la publicación FACEBOOK:1116439044269844 corresponden al <strong>07/10/2026</strong> (fecha declarada por operador, no recuperada del MHTML). Están dentro del período de O{corteActual?.numero_corte}; su incorporación documental se muestra cuando existe una vinculación validada.</p>}
            <h3>1. Síntesis de evidencia disponible</h3>
            <p><strong>{informeCorte.length}</strong> análisis atribuibles al corte; <strong>{informesComplementarios.length}</strong> análisis complementarios; <strong>{capturasInforme.length}</strong> capturas sociales registradas; <strong>{gruposCapturas.length}</strong> identidades de publicación diferenciadas (sin fusionar capturas de identidad desconocida).</p>
            {corteActual?.estado === "PENDIENTE" && <p role="status"><strong>O{corteActual.numero_corte} no fue ejecutado.</strong> La incorporación documental de evidencia social no implica haber ejecutado O{corteActual.numero_corte}.</p>}
            {advertenciasInformes.length > 0 && <div role="alert"><strong>Informes no recuperados ({advertenciasInformes.length}):</strong><ul>{advertenciasInformes.map((a, i) => <li key={i}>{a}</li>)}</ul></div>}
            <h3>Panel de indicadores del corte</h3>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 12, marginBottom: 18 }}>
              {tarjetasDashboard.map(t => <div key={t.titulo} style={{ border: "1px solid #dbe1e8", borderRadius: 10, padding: 14 }}>
                <div style={{ fontSize: 13 }}>{t.titulo}</div>
                <div style={{ fontSize: 27, fontWeight: 750 }}>{t.valor}</div>
                <div style={{ fontSize: 12, color: "#64748b" }}>{t.nota}</div>
              </div>)}
            </div>
            <h4>Actividad por publicación · último snapshot disponible</h4>
            <p style={{ fontSize: 13 }}>Cada publicación se representa una sola vez, utilizando su última captura medible. Los valores son intervenciones y reacciones visibles, no personas únicas. No se suman capturas repetidas.</p>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 12, marginBottom: 16 }}>
              {resumenDashboard.map(g => <article key={g.identidad} style={{ border: "1px solid #dbe1e8", borderRadius: 10, padding: 14, minWidth: 0 }}>
                <strong style={{ overflowWrap: "anywhere" }}>{g.identidad.startsWith("CAPTURA:") ? "Publicación de identidad pendiente" : g.identidad}</strong>
                <p style={{ fontSize: 12 }}>Publicada: {g.fechaPublicacion || "Fecha no recuperada"} · {g.capturas.length} captura(s) · {g.clasificada ? "Con clasificación semántica" : "Sin clasificación semántica propia"}</p>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                  <div><strong>{mostrarNumero(g.comentarios)}</strong><div style={{ fontSize: 12 }}>Comentarios visibles</div></div>
                  <div><strong>{mostrarNumero(g.respuestas)}</strong><div style={{ fontSize: 12 }}>Respuestas visibles</div></div>
                  <div><strong>{mostrarNumero(g.reacciones)}</strong><div style={{ fontSize: 12 }}>Reacciones observadas en comentarios y respuestas</div></div>
                  <div><strong>{g.capturas.length}</strong><div style={{ fontSize: 12 }}>Snapshots</div></div>
                </div>
              </article>)}
            </div>
            <h4>Lectura interpretativa del análisis persistido</h4>
            {lecturasDashboard.length === 0 ? <p>No hay síntesis semántica persistida para las publicaciones clasificadas.</p> : lecturasDashboard.map(informe => {
              const lectura = informe.resultado_semantico?.lectura_analitica;
              return <article key={informe.captura_id} style={{ border: "1px solid #dbe1e8", borderRadius: 10, padding: 14, marginBottom: 14 }}>
                <p style={{ fontSize: 12 }}>Publicación: {informe.identidad || informe.captura_id} · Síntesis producida por el motor y guardada con el análisis</p>
                <p>{lectura?.sintesis_general || "Sin síntesis general disponible."}</p>
                {(lectura?.conclusiones || []).map((c, i) => <details key={i} style={{ marginTop: 8 }}>
                  <summary><strong>{c.titulo || `Conclusión ${i + 1}`}</strong> · {(c.contenido_ids || []).length} referencias</summary>
                  <p>{c.conclusion}</p>
                  <p style={{ fontSize: 12 }}>IDs de evidencia: {(c.contenido_ids || []).join(" · ") || "Sin referencias"}</p>
                </details>)}
              </article>;
            })}
            <h4>Temas detectados por el motor semántico</h4>
            <p style={{ fontSize: 13 }}>Se muestran los principales hallazgos persistidos, ordenados por evidencias únicas dentro de cada tema. Una intervención puede sustentar varios temas: las cantidades no deben sumarse como si fueran personas o respuestas excluyentes.</p>
            {temasDashboard.length === 0 ? <p>No hay temas semánticos consolidados disponibles.</p> : <>
              <div style={{ display: "grid", gap: 10, marginBottom: 12 }}>
                {temasDashboard.slice(0, 8).map((tema, i) => <div key={`${tema.captura_id}:${tema._hallazgo_id || i}`}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize: 13 }}><span>{tema.etiqueta}</span><strong>{(tema.evidencias?.length || 0).toLocaleString("es-AR")}</strong></div>
                  <div style={{ background: "#e2e8f0", borderRadius: 6, height: 12 }}><div style={barraDashboard(tema.evidencias?.length || 0, maxTemaDashboard)} /></div>
                  <details style={{ fontSize: 12, marginTop: 4 }}><summary>Descripción y trazabilidad</summary>
                    <p>{(tema.descripciones_observadas || []).join(" · ")}</p>
                    <p>Variantes: {(tema.variantes_etiqueta || []).join(" · ")}</p>
                    <p>Referencias: {(tema.evidencias || []).map(e => e.contenido_id).join(" · ")}</p>
                  </details>
                </div>)}
              </div>
              {temasDashboard.length > 8 && <details style={{ marginBottom: 18 }}><summary>Ver los otros {temasDashboard.length - 8} hallazgos temáticos originales</summary>
                <div style={{ maxHeight: 380, overflowY: "auto", fontSize: 13 }}>
                  {temasDashboard.slice(8).map((t, i) => <details key={`${t.captura_id}:${t._hallazgo_id || i}`} style={{ padding: 5 }}>
                    <summary>{t.etiqueta} · {(t.evidencias || []).length} evidencias</summary>
                    <p>{(t.descripciones_observadas || []).join(" · ")}</p>
                    <p>IDs: {(t.evidencias || []).map(e => e.contenido_id).join(" · ")}</p>
                  </details>)}
                </div>
              </details>}
            </>}
            <p style={{ fontSize: 12, color: "#92400e" }}>Relaciones semánticas explícitas persistidas: {relacionesDashboard}. {relacionesDashboard === 0 ? "No hay equivalencias semánticas certificadas entre rótulos: el sistema no debe fusionar temas o destinatarios parecidos por suposición." : "Solo las equivalencias certificadas permiten fusionar hallazgos."}</p>
            <h4>Destinatarios de las valoraciones</h4>
            <p style={{ fontSize: 13 }}>Dimensión diferente de los temas. Se destacan los ocho destinatarios más frecuentes; el detalle completo se conserva sin inventar fusiones semánticas.</p>
            {destinatariosDashboard.length === 0 ? <p>No hay destinatarios clasificados disponibles.</p> : <>
              <div style={{ display: "grid", gap: 9, marginBottom: 12 }}>
                {destinatariosDashboard.slice(0, 8).map(grupo => <div key={grupo.nombre}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize: 13 }}><span>{grupo.nombre}</span><strong>{grupo.cantidad.toLocaleString("es-AR")}</strong></div>
                  <div style={{ background: "#e2e8f0", borderRadius: 6, height: 12 }}><div style={barraDashboard(grupo.cantidad, maxDestinatarioDashboard)} /></div>
                </div>)}
              </div>
              {destinatariosDashboard.length > 8 && <details style={{ marginBottom: 16 }}><summary>Consultar los otros {destinatariosDashboard.length - 8} destinatarios y sus evidencias</summary>
                <div style={{ maxHeight: 380, overflowY: "auto", fontSize: 13 }}>
                  {destinatariosDashboard.slice(8).map(g => <details key={g.nombre} style={{ padding: 5 }}>
                    <summary>{g.nombre} · {g.cantidad}</summary>
                    <p>Etiquetas: {g.etiquetas.join(" · ")}</p><p>IDs: {g.contenidoIds.join(" · ")}</p>
                  </details>)}
                </div>
              </details>}
            </>}
            <p style={{ fontSize: 12 }}>Cobertura semántica: {resumenDashboard.filter(g => g.clasificada).length} de {resumenDashboard.length} publicaciones. Las interacciones sin clasificación propia no se interpretan como clasificadas.</p>
            <h4>Línea de tiempo de las capturas</h4>
            <p style={{ fontSize: 13 }}>Orden cronológico real, con horas y minutos. La fecha de captura no reemplaza la fecha de publicación; las comparaciones son válidas únicamente dentro de una misma publicación.</p>
            <div style={{ display: "grid", gap: 12, marginBottom: 20 }}>
              {resumenDashboard.map(g => <article key={g.identidad} style={{ border: "1px solid #dbe1e8", borderRadius: 10, padding: 14 }}>
                <strong style={{ overflowWrap: "anywhere" }}>{g.identidad}</strong>
                <div style={{ display: "grid", gap: 8, marginTop: 10, borderLeft: "3px solid #94a3b8", paddingLeft: 12 }}>
                  {g.capturas.map((c, index) => {
                    const anterior = index > 0 ? g.capturas[index - 1] : null;
                    const rActualC = datoNivel(c, "COMENTARIO", "reacciones_observadas");
                    const rActualR = datoNivel(c, "RESPUESTA", "reacciones_observadas");
                    const rPrevC = anterior ? datoNivel(anterior, "COMENTARIO", "reacciones_observadas") : null;
                    const rPrevR = anterior ? datoNivel(anterior, "RESPUESTA", "reacciones_observadas") : null;
                    const rActual = rActualC === null || rActualR === null ? null : rActualC + rActualR;
                    const rPrev = rPrevC === null || rPrevR === null ? null : rPrevC + rPrevR;
                    return <div key={c.captura_id} style={{ fontSize: 13 }}>
                      <strong>{formatearFechaCaptura(c)}</strong> · Comentarios {mostrarNumero(datoNivel(c,"COMENTARIO","intervenciones"))} · Respuestas {mostrarNumero(datoNivel(c,"RESPUESTA","intervenciones"))} · Reacciones observadas {mostrarNumero(rActual)}
                      {anterior && <div style={{ fontSize: 12, color: "#475569" }}>Respecto del snapshot anterior: comentarios {variacion(datoNivel(anterior,"COMENTARIO","intervenciones"),datoNivel(c,"COMENTARIO","intervenciones"))}; respuestas {variacion(datoNivel(anterior,"RESPUESTA","intervenciones"),datoNivel(c,"RESPUESTA","intervenciones"))}; reacciones {variacion(rPrev,rActual)}.</div>}
                    </div>;
                  })}
                </div>
              </article>)}
            </div>
            <p style={{ fontSize: 12 }}>La comparación registra diferencias entre observaciones, no altas o bajas individuales verificadas. Los contadores no recuperados no equivalen a cero.</p>
            <h3>2. Valoraciones dirigidas conforme al Marco</h3>
            {([ { titulo: "Resultados incorporados al corte", informes: informeCorte }, { titulo: "Antecedentes sociales complementarios (no atribuidos al corte)", informes: informesComplementarios } ]).map(seccion => {
              const distribucion = distribucionInforme(seccion.informes);
              const total = totalClasificado(seccion.informes);
              return <div key={seccion.titulo} style={{ padding: 14, border: "1px solid #dbe1e8", borderRadius: 8, marginBottom: 12 }}>
                <h4>{seccion.titulo}</h4>
                {total === 0 ? <p>No hay clasificaciones persistidas disponibles en este ámbito.</p> : <>
                  <p><strong>{total.toLocaleString("es-AR")}</strong> intervenciones clasificadas en {seccion.informes.length} informe(s). Los porcentajes se refieren solamente a esas clasificaciones; no a toda la población ni a todas las capturas.</p>
                  <div style={{ display: "grid", gap: 10 }}>
                    {Object.entries(distribucion).sort((a,b) => b[1]-a[1]).map(([categoria, cantidad]) => <div key={categoria}>
                      <div><strong>{categoria}</strong>: {cantidad} ({(100*cantidad/total).toFixed(1)}%)</div>
                      <div style={{ background: "#e2e8f0", height: 10, borderRadius: 5 }}><div style={{ background: "#2563eb", height: 10, borderRadius: 5, width: `${100*cantidad/total}%` }} /></div>
                    </div>)}
                  </div>
                </>}
              </div>;
            })}
            <p>La valoración dirigida expresa una clasificación contextual; no equivale automáticamente a tono general, satisfacción, reputación o apoyo. INDETERMINABLE no significa NEUTRO.</p>
            <h3>3. Conversación e interacciones observadas</h3>
            {gruposCapturas.length === 0 && <p>No hay capturas sociales registradas.</p>}
            {gruposCapturas.map(grupo => {
              const medibles = grupo.capturas.filter(c => c.metricas_interaccion?.interacciones_por_nivel);
              const primera = medibles[0]; const ultima = medibles[medibles.length - 1];
              return <article key={grupo.identidad} style={{ padding: 14, border: "1px solid #dbe1e8", borderRadius: 8, marginBottom: 16 }}>
                <h4>Publicación: {grupo.identidad.startsWith("CAPTURA:") ? "Identidad no determinada" : grupo.identidad}</h4>
                {grupo.capturas.some(c => c.fecha_publicacion_rectificada) && <p><strong>Fecha de publicación:</strong> {grupo.capturas.find(c => c.fecha_publicacion_rectificada)?.fecha_publicacion_rectificada} · Declarada por operador, no extraída del MHTML. {grupo.capturas.some(c => c.incorporacion_documental_metricas && c.ejecucion_vinculada === corteSeleccionadoId) ? 'Captura y métricas vinculadas documentalmente a este corte; sin clasificación semántica propia.' : ''}</p>}
                <p>{grupo.capturas.length} captura(s); {medibles.length} con métricas por nivel. Las fechas siguientes corresponden a la <strong>captura</strong>, no necesariamente a la publicación.</p>
                <div style={{ overflowX: "auto" }}><table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead><tr><th>Capturada</th><th>Comentarios visibles</th><th>Respuestas visibles</th><th>Reacciones a comentarios</th><th>Reacciones a respuestas</th><th>Reacciones publicación</th><th>Compartidos</th></tr></thead>
                  <tbody>{grupo.capturas.map(c => <tr key={c.captura_id}>
                    <td>{formatearFechaCaptura(c)}</td>
                    <td>{mostrarNumero(datoNivel(c, "COMENTARIO", "intervenciones"))}</td>
                    <td>{mostrarNumero(datoNivel(c, "RESPUESTA", "intervenciones"))}</td>
                    <td>{mostrarNumero(datoNivel(c, "COMENTARIO", "reacciones_observadas"))}</td>
                    <td>{mostrarNumero(datoNivel(c, "RESPUESTA", "reacciones_observadas"))}</td>
                    <td>{mostrarNumero(datoPublicacion(c, "reacciones"))}</td>
                    <td>{mostrarNumero(datoPublicacion(c, "compartidos"))}</td>
                  </tr>)}</tbody>
                </table></div>
                {primera && ultima && primera.captura_id !== ultima.captura_id && <p><strong>Diferencia entre primera y última captura medible:</strong> comentarios {variacion(datoNivel(primera,"COMENTARIO","intervenciones"),datoNivel(ultima,"COMENTARIO","intervenciones"))}; respuestas {variacion(datoNivel(primera,"RESPUESTA","intervenciones"),datoNivel(ultima,"RESPUESTA","intervenciones"))}; reacciones observadas en comentarios {variacion(datoNivel(primera,"COMENTARIO","reacciones_observadas"),datoNivel(ultima,"COMENTARIO","reacciones_observadas"))}; en respuestas {variacion(datoNivel(primera,"RESPUESTA","reacciones_observadas"),datoNivel(ultima,"RESPUESTA","reacciones_observadas"))}.</p>}
                <p style={{ fontSize: 13 }}>Las diferencias son cambios entre registros observados, no altas o bajas individuales certificadas. No se suman contadores de snapshots como si fueran personas o interacciones únicas. La ausencia de un contador no equivale a cero.</p>
              </article>;
            })}
            <h3>4. Lectura y conclusiones verificables</h3>
            {informeParaMostrar.length === 0 ? <p>No hay análisis semánticos consultables para formular conclusiones sobre las valoraciones. Las métricas de interacción, por sí solas, no permiten inferir sentimiento.</p> : <>
              <p>Las distribuciones anteriores describen únicamente las intervenciones clasificadas en los análisis persistidos. Para conocer los motivos y destinatarios concretos, consultá las evidencias individuales de la sección siguiente. Sin una síntesis temática consolidada y validada, no corresponde atribuir temas dominantes ni conclusiones generales sobre el destino.</p>
              <p>La evolución de reacciones mide actividad visible en distintos momentos de captura, no una evolución demostrada del posicionamiento público. Las fechas declaradas por operador se identifican como tales; no equivalen a fechas extraídas de la plataforma.</p>
            </>}
            <h3>5. Evidencias y trazabilidad</h3>
            {informeParaMostrar.map(informe => <article key={informe.captura_id} style={{ marginBottom: 18, border: "1px solid #dbe1e8", borderRadius: 8, padding: 14 }}>
              <h4>{informe.plataforma || "Red social"} · {informe.fecha_publicacion || "Publicación sin fecha verificable"}</h4>
              {informe.origen_fecha_publicacion === 'DECLARADA_OPERADOR' && <p><strong>Origen de fecha:</strong> declarada por operador · <strong>Compatibilidad temporal:</strong> {informe.compatibilidad_temporal === 'DENTRO_DEL_PERIODO' ? 'Dentro del período del corte' : 'Fuera del período'}</p>}
              <p><strong>Alcance:</strong> {informeCorte.includes(informe) ? "Evidencia social incorporada en PostgreSQL" : "Antecedente complementario; no incorporado al corte"}. <strong>Captura:</strong> {informe.captura_id.slice(0, 16)}…</p>
              <p>{informe.advertencia}</p>
              <details><summary>Marco congelado utilizado</summary><p style={{ whiteSpace: "pre-wrap" }}>{informe.marco_analisis}</p></details>
              <details><summary>Consultar {informe.total_analizados} clasificaciones y referencias originales</summary>
                <div style={{ overflowX: "auto" }}><table><thead><tr><th>Posición</th><th>Autor</th><th>Fecha</th><th>Texto original</th><th>Valoración</th><th>Destinatario</th><th>Fundamento</th></tr></thead>
                  <tbody>{informe.clasificaciones.map(c => { const ref = informe.referencias_por_contenido_id?.[c.contenido_id] || {};
                    return <tr key={c.contenido_id}><td>{ref.posicion_captura ?? "—"}</td><td>{ref.autor_publico || "—"}</td><td>{ref.fecha_comentario || "—"}</td><td>{informe.evidencias_originales?.[c.contenido_id]?.texto || "Texto no incluido en este contrato; consultar referencia original"}</td><td>{c.valoracion_dirigida || "—"}</td><td>{c.destinatario || "—"}</td><td>{c.fundamento_valoracion || "—"}</td></tr>;
                  })}</tbody></table></div>
              </details>
            </article>)}
            <p><strong>Limitaciones:</strong> capturas de acceso parcial, fechas no verificadas, contadores no recuperados e identificadores individuales no estables. Este informe no extrapola resultados a toda la conversación digital ni reemplaza una investigación representativa.</p>
          </>}
        </section>
      )}

{vistaCorte === "cliente" && corteSeleccionadoId && (
        <section id="resultado-observatorio" className="dashboard-section" style={{ marginTop: 24 }}>
          <InformeObservatorioCliente
            nombreObservacion={observacion.nombre}
            corte={corteActual}
            informes={informeCorte}
            capturas={capturasInforme}
            cargando={cargandoInformes}
            error={errorInformes}
          />
        </section>
      )}

      {vistaCorte === "evidencias" && corteSeleccionadoId && (
            <section
              id="resultado-observatorio"
              className="dashboard-section"
              style={{ marginTop: "24px" }}
            >
          <h2>
            Evidencias de O{ejecuciones.find((item) => item.id === corteSeleccionadoId)?.numero_corte}
          </h2>
          {cargandoEvidencias ? (
            <p>Cargando evidencias...</p>
          ) : errorEvidencias ? (
            <p role="alert">{errorEvidencias}</p>
          ) : evidenciasCorte.length === 0 ? (
            <p>No hay evidencias persistidas para este corte. Esto no demuestra ausencia de presencia digital.</p>
          ) : (
            <>
              <p>{evidenciasCorte.length} evidencia(s) registradas.</p>
              <div className="dashboard-cards">
                {evidenciasCorte.map((evidencia) => {
                  const contenido = evidencia.contenido ?? "";
                  const navegacion = /Acerca de[\s\S]*Derechos de autor[\s\S]*Privacidad/i.test(contenido);
                  const fechaValida = Boolean(evidencia.publicado_en) && evidencia.temporalidad === "FECHA_IDENTIFICADA";
                  return (
                    <article key={evidencia.evidencia_id} className="dashboard-card">
                      <h3>{evidencia.titulo || "Publicación sin título"}</h3>
                      <p><strong>Aparición:</strong> {evidencia.tipo_aparicion || "No clasificada"}</p>
                      <p><strong>Fecha de publicación:</strong> {fechaValida ? new Date(evidencia.publicado_en!).toLocaleString("es-AR") : "No determinada"}</p>
                      <p><strong>Temporalidad:</strong> {evidencia.temporalidad}</p>
                      <p><strong>Incorporada:</strong> {new Date(evidencia.incorporado_en).toLocaleString("es-AR")}</p>
                      {!fechaValida && <p>Sin fecha verificable: excluida de la evolución temporal.</p>}
                      {navegacion && (
                        <p style={{ color: "#a16207" }}>
                          Contenido documental insuficiente: se recuperó principalmente navegación de la plataforma.
                          No utilizar para conclusiones sobre la publicación ni para interpretar su evolución.
                        </p>
                      )}
                      <div style={{ whiteSpace: "pre-wrap", maxHeight: "220px", overflowY: "auto", padding: "12px", border: "1px solid #ddd", borderRadius: "8px", marginTop: "12px" }}>
                        {contenido || "Sin contenido textual recuperado."}
                      </div>
                      {evidencia.url && (
                        <p style={{ marginTop: "16px" }}>
                          <a href={evidencia.url} target="_blank" rel="noopener noreferrer">Consultar publicación original ↗</a>
                        </p>
                      )}
                    </article>
                  );
                })}
              </div>
            </>
          )}
        </section>
      )}

      {error && (
        <p style={{ marginTop: "20px" }}>
          {error}
        </p>
      )}
    </div>
  );
}
