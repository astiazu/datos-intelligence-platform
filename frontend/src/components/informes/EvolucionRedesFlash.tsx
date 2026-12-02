
import { useEffect, useMemo, useState } from "react";
import {
  consultarEvolucionRedes,
  type ObservacionEvolucionInventario,
} from "../../api/busquedaDigital";

type Indicador =
  | "me_gusta"
  | "comentarios"
  | "compartidos"
  | "visualizaciones";

type Punto = {
  fecha: string;
  valor: number;
  aproximado?: boolean;
  fuente?: string | null;
  guardado_en?: string | null;
  nivel?: string | null;
};

type Series = Partial<Record<Indicador, Punto[]>>;

type Publicacion = {
  url: string;
  plataforma: string;
  series: Series;
  series_tecnicas: Series;
};


function integrarObservacionesInventario(
  publicaciones: Publicacion[],
  observaciones: ObservacionEvolucionInventario[],
): Publicacion[] {
  const porIdentidad = new Map<string, Publicacion>();

  const campos: Indicador[] = [
    "me_gusta",
    "comentarios",
    "compartidos",
    "visualizaciones",
  ];

  function agregarPunto(
    publicacion: Publicacion,
    campo: Indicador,
    punto: Punto,
    atribuible: boolean,
  ) {
    const fecha = fechaValida(punto.fecha);

    if (
      fecha === null ||
      !Number.isFinite(punto.valor) ||
      punto.valor < 0
    ) {
      return;
    }

    const destino = atribuible
      ? publicacion.series
      : publicacion.series_tecnicas;

    const lista = destino[campo] ?? [];

    // La misma medición puede estar en ambas fuentes.
    const repetida = lista.some(
      (actual) =>
        fechaValida(actual.fecha) === fecha &&
        actual.valor === punto.valor,
    );

    if (!repetida) {
      destino[campo] = [...lista, punto];
    }
  }

  function obtenerPublicacion(
    url: string,
    plataforma: string,
  ): Publicacion {
    const identidad = identidadPublicacion(url);
    const existente = porIdentidad.get(identidad);

    if (existente) return existente;

    const nueva: Publicacion = {
      url,
      plataforma,
      series: {},
      series_tecnicas: {},
    };

    porIdentidad.set(identidad, nueva);
    return nueva;
  }

  // Primero se conservan las mediciones del historial general.
  for (const original of publicaciones) {
    const destino = obtenerPublicacion(
      original.url,
      original.plataforma,
    );

    for (const campo of campos) {
      for (const punto of original.series?.[campo] ?? []) {
        agregarPunto(destino, campo, punto, true);
      }

      for (const punto of original.series_tecnicas?.[campo] ?? []) {
        agregarPunto(destino, campo, punto, false);
      }
    }
  }

  // Después se integran las observaciones del inventario.
  for (const observacion of observaciones) {
    if (!campos.includes(observacion.indicador)) continue;

    const destino = obtenerPublicacion(
      observacion.url,
      observacion.plataforma,
    );

    agregarPunto(
      destino,
      observacion.indicador,
      {
        fecha: observacion.fecha,
        valor: observacion.valor,
        fuente: observacion.fuente ?? null,
        guardado_en: observacion.guardado_en ?? null,
        nivel: observacion.metricas_atribuibles
          ? "ACREDITADA"
          : "PENDIENTE_ATRIBUCION",
      },
      observacion.metricas_atribuibles === true,
    );
  }

  // Orden cronológico estable, sin alterar las observaciones originales.
  for (const publicacion of porIdentidad.values()) {
    for (const series of [
      publicacion.series,
      publicacion.series_tecnicas,
    ]) {
      for (const campo of campos) {
        series[campo]?.sort(
          (a, b) =>
            (fechaValida(a.fecha) ?? 0) -
            (fechaValida(b.fecha) ?? 0),
        );
      }
    }
  }

  return [...porIdentidad.values()];
}


type Props = {
  urls: string[];
  token: string;
  revision?: number;
  inventarioId?: string | null;
};

const INDICADORES: { clave: Indicador; nombre: string }[] = [
  { clave: "me_gusta", nombre: "Me gusta" },
  { clave: "comentarios", nombre: "Comentarios" },
  { clave: "compartidos", nombre: "Compartidos" },
  { clave: "visualizaciones", nombre: "Visualizaciones" },
];

const ANCHO = 800;
const ALTO = 260;
const IZQUIERDA = 70;
const DERECHA = 24;
const ARRIBA = 24;
const ABAJO = 48;

const COLORES = [
  "#2563eb",
  "#059669",
  "#9333ea",
  "#ea580c",
  "#0891b2",
  "#be185d",
  "#4f46e5",
  "#65a30d",
];

const numero = (valor: number) =>
  valor.toLocaleString("es-AR", {
    maximumFractionDigits: 0,
  });

function fechaValida(valor: string): number | null {
  const fecha = Date.parse(valor);
  return Number.isFinite(fecha) ? fecha : null;
}


function identidadPublicacion(url: string): string {
  const original = url.trim();

  try {
    const parsed = new URL(original);

    const host = parsed.hostname.toLowerCase().replace(/^www\./, "");
    const path = parsed.pathname.replace(/\/+$/, "") || "/";
    if (
      host === "instagram.com" &&
      parsed.protocol === "https:" &&
      !parsed.username &&
      !parsed.password &&
      (!parsed.port || parsed.port === "443")
    ) {
      const coincidencia = path.match(
        /^\/(?:p|reel|reels|tv)\/([A-Za-z0-9_-]+)$/
      );

      if (coincidencia) {
        return `INSTAGRAM:${coincidencia[1]}`;
      }
    }
    // No se eliminan parámetros arbitrariamente:
    // algunos identifican la publicación.
    const parametros = [...parsed.searchParams.entries()]
      .sort(([a, av], [b, bv]) =>
        a.localeCompare(b) || av.localeCompare(bv),
      );

    const query = new URLSearchParams(parametros).toString();

    return `${host}${path}${query ? `?${query}` : ""}`;
  } catch {
    return original.replace(/\/+$/, "");
  }
}


function fechaCorta(valor: number): string {
  return new Date(valor).toLocaleDateString("es-AR", {
    day: "2-digit",
    month: "2-digit",
    year: "2-digit",
    timeZone: "UTC",
  });
}

type Linea = {
  id: string;
  url: string;
  plataforma: string;
  tecnica: boolean;
  color: string;
  puntos: Array<Punto & { tiempo: number }>;
};

type IndicadorUnificado = "interacciones" | "visualizaciones";
type PuntoUnificado = { tiempo: number; valor: number; cobertura: number };
type ComponenteHistorico = { clave: string; puntos: Array<{ tiempo: number; valor: number }> };

function construirEvolucionUnificada(
  publicaciones: Publicacion[],
  indicador: IndicadorUnificado,
  incluirTecnicas: boolean,
  desde: string,
  hasta: string,
) {
  const campos: Indicador[] = indicador === "visualizaciones"
    ? ["visualizaciones"]
    : ["me_gusta", "comentarios", "compartidos"];
  const componentes: ComponenteHistorico[] = [];
  const redes = new Set<string>();
  const urlsConDatos = new Set<string>();

  publicaciones.forEach((pub) => {
    let tieneDatos = false;
    campos.forEach((campo) => {
    const lecturas = [
      ...(pub.series?.[campo] ?? []),
      ...(pub.series_tecnicas?.[campo] ?? []).filter(
        (p) =>
          p.nivel === "HISTORICA_ASOCIADA" ||
          incluirTecnicas
      ),
    ]
      .map((p) => ({
        tiempo: fechaValida(p.fecha),
        valor: p.valor,
      }))
      .filter((p): p is { tiempo: number; valor: number } =>
        p.tiempo !== null &&
        Number.isFinite(p.valor) &&
        p.valor >= 0,
      )
      .sort((a, b) => a.tiempo - b.tiempo);

    const porFecha = new Map<number, { tiempo: number; valor: number }>();

    for (const lectura of lecturas) {
      if (!porFecha.has(lectura.tiempo)) {
        porFecha.set(lectura.tiempo, lectura);
      }
    }

    const observaciones = [...porFecha.values()];
      if (!observaciones.length) return;
      tieneDatos = true;
      componentes.push({ clave: `${pub.url}|${campo}`, puntos: observaciones });
    });
    if (tieneDatos) {
      urlsConDatos.add(pub.url);
      redes.add((pub.plataforma || "SIN CLASIFICAR").toUpperCase());
    }
  });

  if (!componentes.length) {
    return { puntos: [] as PuntoUnificado[], publicaciones: 0, redes: 0,
      indicadores: 0, primeraFecha: null as number | null,
      ultimaFecha: null as number | null };
  }

  // Primer registro real, no la fecha en que el panel ya está completo.
  const primeraFecha = Math.min(...componentes.map((c) => c.puntos[0].tiempo));
  const ultimaFecha = Math.max(...componentes.map((c) => c.puntos[c.puntos.length - 1].tiempo));
  const desdeMs = desde ? Date.parse(`${desde}T00:00:00Z`) : primeraFecha;
  const hastaMs = hasta ? Date.parse(`${hasta}T23:59:59.999Z`) : ultimaFecha;
  if (!Number.isFinite(desdeMs) || !Number.isFinite(hastaMs) || desdeMs > hastaMs) {
    return { puntos: [] as PuntoUnificado[], publicaciones: urlsConDatos.size,
      redes: redes.size, indicadores: componentes.length, primeraFecha, ultimaFecha };
  }

  // Un valor se incorpora en su primera lectura y se mantiene hasta una
  // nueva observación. No se inventan mediciones ni interpolaciones diarias.
  const fechas = [...new Set([
    desdeMs,
    ...componentes.flatMap((c) => c.puntos.map((p) => p.tiempo))
      .filter((t) => t >= desdeMs && t <= hastaMs),
    hastaMs,
  ])].sort((a, b) => a - b);

  const puntos = fechas.map((tiempo) => {
    let cobertura = 0;
    const valor = componentes.reduce((total, componente) => {
      const anterior = [...componente.puntos].reverse().find((p) => p.tiempo <= tiempo);
      if (anterior) cobertura += 1;
      return total + (anterior?.valor ?? 0);
    }, 0);
    return { tiempo, valor, cobertura };
  });

  return { puntos, publicaciones: urlsConDatos.size, redes: redes.size,
    indicadores: componentes.length, primeraFecha, ultimaFecha };
}

function CurvaUnificada({ publicaciones }: { publicaciones: Publicacion[] }) {
  const [indicador, setIndicador] = useState<IndicadorUnificado>("interacciones");
  const [incluirTecnicas, setIncluirTecnicas] = useState(false);
  const [periodo, setPeriodo] = useState("completo");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [modalidad, setModalidad] = useState("acumulado");
  const [red, setRed] = useState("TODAS");
  const [cursor, setCursor] = useState<number | null>(null);
  const seleccion = useMemo(() => publicaciones.filter(p => red === "TODAS" || p.plataforma.toUpperCase() === red), [publicaciones, red]);
  const completos = useMemo(() => ({
    interacciones: construirEvolucionUnificada(seleccion, "interacciones", incluirTecnicas, "", ""),
    visualizaciones: construirEvolucionUnificada(seleccion, "visualizaciones", incluirTecnicas, "", ""),
  }), [seleccion, incluirTecnicas]);
  const fin = completos[indicador].ultimaFecha;
  const dia = 86400000;
  const fechaISO = (t: number) => new Date(t).toISOString().slice(0, 10);
  const inicioFiltro = periodo === "personalizado" ? desde : periodo !== "completo" && fin !== null ? fechaISO(fin - (Number(periodo) - 1) * dia) : "";
  const finFiltro = periodo === "personalizado" ? hasta : "";
  const resultados = useMemo(() => ({
    interacciones: construirEvolucionUnificada(seleccion, "interacciones", incluirTecnicas, inicioFiltro, finFiltro),
    visualizaciones: construirEvolucionUnificada(seleccion, "visualizaciones", incluirTecnicas, inicioFiltro, finFiltro),
  }), [seleccion, incluirTecnicas, inicioFiltro, finFiltro]);
  const resultado = resultados[indicador];
  const puntos = resultado.puntos;
  const primero = puntos[0], ultimo = puntos[puntos.length - 1];
  const variacion = primero && ultimo ? ultimo.valor - primero.valor : null;
  const diarios = new Map<string, PuntoUnificado>();
  // Solo fechas con lecturas reales; los extremos sintéticos del filtro no son mediciones.
  const reales = completos[indicador].puntos;
  for (let i = 1; i < reales.length; i++) {
    const p = reales[i], anterior = reales[i - 1];
    const clave = fechaISO(p.tiempo);
    const previo = diarios.get(clave);
    diarios.set(clave, { tiempo: p.tiempo, valor: (previo?.valor ?? 0) + p.valor - anterior.valor, cobertura: p.cobertura });
  }
  const visibles = modalidad === "acumulado" ? puntos : [...diarios.values()].filter(p => primero && ultimo && p.tiempo >= primero.tiempo && p.tiempo <= ultimo.tiempo);
  const ancho = 800, alto = 270, izquierda = 72, derecha = 24, arriba = 20, base = alto - 42;
  const minimoX = primero?.tiempo ?? 0, maximoX = ultimo?.tiempo ?? 0;
  const minimoY = Math.min(0, ...visibles.map(p => p.valor));
  const maximoY = Math.max(1, ...visibles.map(p => p.valor));
  const x = (t: number) => maximoX === minimoX ? (izquierda + ancho - derecha) / 2 : izquierda + (t - minimoX) / (maximoX - minimoX) * (ancho - izquierda - derecha);
  const y = (v: number) => base - (v - minimoY) / (maximoY - minimoY) * (base - arriba);
  const coords = visibles.map(p => ({ ...p, x: x(p.tiempo), y: y(p.valor) }));
  const linea = coords.map((p, i) => i === 0 ? `M ${p.x} ${p.y}` : modalidad === "acumulado" ? `H ${p.x} V ${p.y}` : `L ${p.x} ${p.y}`).join(" ");
  const area = coords.length > 1 ? `${linea} L ${coords[coords.length - 1].x} ${y(0)} L ${coords[0].x} ${y(0)} Z` : "";
  const activo = cursor === null ? undefined : coords.reduce<typeof coords[number] | undefined>((mejor, p) => !mejor || Math.abs(p.x - cursor) < Math.abs(mejor.x - cursor) ? p : mejor, undefined);
  const control = { padding: 8, border: "1px solid #d1d5db", borderRadius: 7, background: "transparent", color: "inherit" };
  return (
    <div style={{ marginTop: 26, paddingTop: 20, borderTop: "1px solid #e5e7eb" }}>
      <h2 style={{ marginTop: 0 }}>Evolución digital unificada</h2>
      <p style={{ color: "#64748b" }}>Estadísticas de las publicaciones observadas</p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 12, marginBottom: 16 }}>
        <select aria-label="Plataforma" value={red} onChange={e => { setRed(e.target.value); setCursor(null); }} style={control}>
          <option value="TODAS">Todas las redes</option>
          {[...new Set(publicaciones.map(p => p.plataforma.toUpperCase()))].sort().map(r => <option key={r}>{r}</option>)}
        </select>
        <select aria-label="Período" value={periodo} onChange={e => { setPeriodo(e.target.value); setCursor(null); }} style={control}>
          <option value="completo">Histórico completo</option>
          {[7,14,28,90].map(n => <option key={n} value={n}>Últimos {n} días observados</option>)}
          <option value="personalizado">Entre fechas</option>
        </select>
        <select aria-label="Modalidad" value={modalidad} onChange={e => { setModalidad(e.target.value); setCursor(null); }} style={control}>
          <option value="acumulado">Acumulado observado</option><option value="diario">Variación diaria observada</option>
        </select>
        {periodo === "personalizado" && <><label>Desde <input type="date" value={desde} onChange={e => setDesde(e.target.value)} style={control}/></label><label>Hasta <input type="date" value={hasta} onChange={e => setHasta(e.target.value)} style={control}/></label></>}
      </div>
      <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 13 }}><input type="checkbox" checked={incluirTecnicas} onChange={e => setIncluirTecnicas(e.target.checked)}/>Incluir otras métricas pendientes de verificación</label>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12, margin: "18px 0" }}>
        {(["interacciones", "visualizaciones"] as const).map(clave => {
          const ps = resultados[clave].puntos;
          const final = ps[ps.length - 1];
          return <button key={clave} type="button" aria-pressed={indicador === clave} onClick={() => { setIndicador(clave); setCursor(null); }} style={{ textAlign: "left", cursor: "pointer", padding: 16, borderRadius: 9, border: `1px solid ${indicador === clave ? "#1877f2" : "#d1d5db"}`, background: "transparent", color: "inherit" }}>
            <div style={{ fontSize: 13 }}>{clave === "interacciones" ? "Interacciones totales" : "Visualizaciones"}</div><div style={{ fontSize: 26, fontWeight: 700 }}>{final ? numero(final.valor) : "—"}</div><small>Acumulado al final del período</small>
          </button>;
        })}
      </div>
      {!puntos.length ? <p>No hay observaciones para esta selección o el rango es inválido.</p> : <>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 24, fontSize: 13 }}><span>Acumulado al inicio: <strong>{numero(primero.valor)}</strong></span><span>Variación del acumulado: <strong>{variacion !== null ? `${variacion > 0 ? "+" : ""}${numero(variacion)}` : "—"}</strong></span></div>
        {!coords.length ? <p>No hay variaciones entre lecturas disponibles en este período.</p> : <div style={{ overflowX: "auto", marginTop: 12 }}>
          <svg viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={`Evolución de ${indicador}`} style={{ width: "100%", minWidth: 420, display: "block" }} onPointerMove={e => { const matriz = e.currentTarget.getScreenCTM(); if (!matriz) return; const p = e.currentTarget.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; setCursor(p.matrixTransform(matriz.inverse()).x); }} onPointerLeave={() => setCursor(null)}>
            {[0,.25,.5,.75,1].map(f => { const v = minimoY + (maximoY-minimoY)*f; return <g key={f}><line x1={izquierda} x2={ancho-derecha} y1={y(v)} y2={y(v)} stroke="currentColor" opacity={.12}/><text x={izquierda-9} y={y(v)+4} textAnchor="end" fontSize={11} fill="currentColor">{numero(v)}</text></g>; })}
            {area && <path d={area} fill="#1877f2" opacity={.10}/>}
            <path d={linea} fill="none" stroke="#1877f2" strokeWidth={1.8} strokeLinejoin="round"/>
            {coords.length === 1 && <circle cx={coords[0].x} cy={coords[0].y} r={3} fill="#1877f2"/>}
            {(minimoX === maximoX ? [0] : [0,.25,.5,.75,1]).map(f => <text key={f} x={x(minimoX+(maximoX-minimoX)*f)} y={alto-12} textAnchor={f===0?"start":f===1?"end":"middle"} fontSize={11} fill="currentColor">{fechaCorta(minimoX+(maximoX-minimoX)*f)}</text>)}
            {activo && <g pointerEvents="none"><line x1={activo.x} x2={activo.x} y1={arriba} y2={base} stroke="#94a3b8" strokeDasharray="3 4"/><circle cx={activo.x} cy={activo.y} r={4} fill="#1877f2" stroke="white" strokeWidth={1.5}/><rect x={Math.min(ancho-190, Math.max(izquierda, activo.x+8))} y={arriba} width={165} height={48} rx={6} fill="white" stroke="#d1d5db"/><text x={Math.min(ancho-190, Math.max(izquierda, activo.x+8))+10} y={arriba+17} fontSize={11} fill="#475569">{fechaCorta(activo.tiempo)} · UTC</text><text x={Math.min(ancho-190, Math.max(izquierda, activo.x+8))+10} y={arriba+36} fontSize={15} fontWeight={700} fill="#172033">{numero(activo.valor)}</text></g>}
          </svg>
        </div>}
        <p style={{ fontSize: 13 }}>{resultado.publicaciones} publicaciones · {resultado.redes} redes · {resultado.indicadores} series de indicadores con datos.</p>
        <p style={{ fontSize: 12, color: "#64748b" }}>Se conserva el último contador conocido. La variación diaria agrupa cambios detectados entre lecturas por fecha UTC; no representa actividad efectiva del día. Los días sin lecturas no se consideran cero. La primera lectura no se considera crecimiento diario. Las nuevas publicaciones medidas pueden aumentar el acumulado. Las interacciones suman me gusta o reacciones conciliadas, comentarios y compartidos; no representan personas únicas. Las lecturas históricas asociadas pueden carecer de verificación técnica.</p>
      </>}
    </div>
  );
}

export function EvolucionRedesFlash({
  urls,
  token,
  revision,
  inventarioId = null,
}: Props) {
  const [publicaciones, setPublicaciones] = useState<Publicacion[]>([]);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [plataforma, setPlataforma] = useState("TODAS");
  const [indicador, setIndicador] = useState<Indicador>("me_gusta");
  const [mostrarTecnicas, setMostrarTecnicas] = useState(false);
  const [erroresParciales, setErroresParciales] = useState(0);

  const urlsUnicas = useMemo(
    () => [...new Set(urls.map((u) => u.trim()).filter(Boolean))],
    [urls],
  );

  const claveUrls = JSON.stringify(urlsUnicas);

  useEffect(() => {
    let cancelado = false;

    if (!token || urlsUnicas.length === 0) {
      setPublicaciones([]);
      setError("");
      setErroresParciales(0);
      return;
    }

    async function cargar() {
      setCargando(true);
      setError("");

      try {
        const respuesta = await consultarEvolucionRedes(
          urlsUnicas,
          token,
          inventarioId,
        );

        if (cancelado) return;

        const publicacionesBase = Array.isArray(respuesta.publicaciones)
          ? respuesta.publicaciones
          : [];

        const observacionesInventario =
          respuesta.evolucion_inventario?.observaciones ?? [];

        const publicacionesIntegradas = integrarObservacionesInventario(
          publicacionesBase,
          observacionesInventario,
        );

        setPublicaciones(publicacionesIntegradas);
        setErroresParciales(respuesta.errores?.length ?? 0);
      } catch (exc) {
        if (cancelado) return;

        setError(
          exc instanceof Error
            ? exc.message
            : "No se pudo consultar el historial.",
        );
      } finally {
        if (!cancelado) setCargando(false);
      }
    }

    void cargar();

    return () => {
      cancelado = true;
    };
    // La clave identifica el conjunto de URL del informe.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claveUrls, token, revision, inventarioId]);

  const plataformas = useMemo(
    () =>
      [...new Set(
        publicaciones
          .map((p) => p.plataforma?.trim().toUpperCase())
          .filter(Boolean),
      )].sort(),
    [publicaciones],
  );

  const lineas = useMemo(() => {
    const resultado: Linea[] = [];

    publicaciones.forEach((publicacion, indice) => {
      const red = (publicacion.plataforma || "SIN CLASIFICAR")
        .trim()
        .toUpperCase();

      if (plataforma !== "TODAS" && plataforma !== red) return;

      const color = COLORES[indice % COLORES.length];

      const agregar = (tecnica: boolean) => {
        const origen = tecnica
          ? publicacion.series_tecnicas
          : publicacion.series;

        const puntos = (origen?.[indicador] ?? [])
          .filter(
            (p) =>
              typeof p.valor === "number" &&
              Number.isFinite(p.valor) &&
              p.valor >= 0 &&
              fechaValida(p.fecha) !== null,
          )
          .map((p) => ({
            ...p,
            tiempo: fechaValida(p.fecha) as number,
          }))
          .sort((a, b) => a.tiempo - b.tiempo);

        if (puntos.length === 0) return;

        resultado.push({
          id: `${indice}-${tecnica ? "tecnica" : "atribuida"}`,
          url: publicacion.url,
          plataforma: red,
          tecnica,
          color,
          puntos,
        });
      };



      agregar(false);

      if (mostrarTecnicas) {
        agregar(true);
      }
    });

    return resultado;
  }, [publicaciones, plataforma, indicador, mostrarTecnicas]);

  const todosLosPuntos = lineas.flatMap((l) => l.puntos);
  const tiempos = todosLosPuntos.map((p) => p.tiempo);
  const valores = todosLosPuntos.map((p) => p.valor);

  const tiempoMin = tiempos.length ? Math.min(...tiempos) : 0;
  const tiempoMax = tiempos.length ? Math.max(...tiempos) : 0;
  const valorMax = valores.length ? Math.max(...valores) : 0;

  const rangoTiempo = Math.max(1, tiempoMax - tiempoMin);
  const rangoValor = Math.max(1, valorMax);

  const anchoUtil = ANCHO - IZQUIERDA - DERECHA;
  const altoUtil = ALTO - ARRIBA - ABAJO;

  const posicionX = (tiempo: number) =>
    IZQUIERDA + ((tiempo - tiempoMin) / rangoTiempo) * anchoUtil;

  const posicionY = (valor: number) =>
    ARRIBA + altoUtil - (valor / rangoValor) * altoUtil;

  const fechasDistintas = tiempoMin !== tiempoMax;

  return (
    <section
      aria-label="Evolución histórica de métricas digitales"
      style={{
        marginBottom: 24,
        padding: 18,
        border: "1px solid #d1d5db",
        borderRadius: 12,
      }}
    >
      <h2 style={{ marginTop: 0 }}>
        Evolución histórica de métricas
      </h2>

      <p>
        Mediciones conservadas por publicación. No se suman
        contadores de publicaciones con coberturas diferentes.
      </p>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 16,
          alignItems: "end",
          marginBottom: 18,
        }}
      >
        <label>
          Plataforma
          <select
            value={plataforma}
            onChange={(e) => setPlataforma(e.target.value)}
            style={{ display: "block", padding: 8, marginTop: 6 }}
          >
            <option value="TODAS">Todas</option>
            {plataformas.map((red) => (
              <option key={red} value={red}>
                {red}
              </option>
            ))}
          </select>
        </label>

        <label>
          Indicador
          <select
            value={indicador}
            onChange={(e) =>
              setIndicador(e.target.value as Indicador)
            }
            style={{ display: "block", padding: 8, marginTop: 6 }}
          >
            {INDICADORES.map((item) => (
              <option key={item.clave} value={item.clave}>
                {item.nombre}
              </option>
            ))}
          </select>
        </label>

        <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <input
            type="checkbox"
            checked={mostrarTecnicas}
            onChange={(e) => setMostrarTecnicas(e.target.checked)}
          />
          Incluir métricas pendientes de verificación
        </label>
      </div>

      {cargando && <p>Consultando historial guardado…</p>}

      {error && (
        <p role="alert" style={{ color: "#b91c1c" }}>
          {error}
        </p>
      )}

      {!cargando && !error && (
        <>
          {lineas.length === 0 ? (
            <p>
              No hay mediciones históricas disponibles para
              el indicador y la plataforma seleccionados.
            </p>
          ) : (
            <>
              <div style={{ overflowX: "auto" }}>
                <svg
                  viewBox={`0 0 ${ANCHO} ${ALTO}`}
                  role="img"
                  aria-label={`Evolución de ${indicador} en ${plataforma}`}
                  style={{ display: "block", width: "100%", minWidth: 420 }}
                >
                  {[0, 0.25, 0.5, 0.75, 1].map((fraccion) => {
                    const valor = valorMax * fraccion;
                    const y = posicionY(valor);

                    return (
                      <g key={fraccion}>
                        <line
                          x1={IZQUIERDA}
                          x2={ANCHO - DERECHA}
                          y1={y}
                          y2={y}
                          stroke="currentColor"
                          opacity={0.12}
                        />
                        <text
                          x={IZQUIERDA - 10}
                          y={y + 4}
                          fontSize={12}
                          textAnchor="end"
                          fill="currentColor"
                        >
                          {numero(valor)}
                        </text>
                      </g>
                    );
                  })}

                  <line
                    x1={IZQUIERDA}
                    x2={ANCHO - DERECHA}
                    y1={ALTO - ABAJO}
                    y2={ALTO - ABAJO}
                    stroke="currentColor"
                    opacity={0.5}
                  />

                  <text
                    x={IZQUIERDA}
                    y={ALTO - 12}
                    fontSize={12}
                    fill="currentColor"
                  >
                    {fechaCorta(tiempoMin)}
                  </text>

                  {fechasDistintas && (
                    <text
                      x={ANCHO - DERECHA}
                      y={ALTO - 12}
                      fontSize={12}
                      textAnchor="end"
                      fill="currentColor"
                    >
                      {fechaCorta(tiempoMax)}
                    </text>
                  )}

                  {lineas.map((linea) => {
                    const puntos = linea.puntos.map((p) => ({
                      ...p,
                      x: fechasDistintas
                        ? posicionX(p.tiempo)
                        : IZQUIERDA + anchoUtil / 2,
                      y: posicionY(p.valor),
                    }));

                    const recorrido = puntos
                      .map(
                        (p, i) =>
                          `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`,
                      )
                      .join(" ");

                    return (
                      <g key={linea.id}>
                        {puntos.length > 1 && (
                          <path
                            d={recorrido}
                            fill="none"
                            stroke={linea.color}
                            strokeWidth={1.6}
                            strokeDasharray={
                              linea.tecnica ? "6 5" : undefined
                            }
                          />
                        )}

                        {puntos.map((p, i) => (
                          <circle
                            key={`${p.fecha}-${i}`}
                            cx={p.x}
                            cy={p.y}
                            r={p.aproximado ? 3 : 2}
                            fill={linea.color}
                            stroke={linea.tecnica ? "currentColor" : "none"}
                            strokeWidth={linea.tecnica ? 1 : 0}
                          >
                            <title>
                              {`${linea.plataforma}
                                ${linea.tecnica ? "Lectura pendiente de verificación" : "Medición verificada"}
                                ${fechaCorta(p.tiempo)}
                                ${numero(p.valor)}${p.aproximado ? " (aproximado)" : ""}
                                ${linea.url}`}
                            </title>
                          </circle>
                        ))}
                      </g>
                    );
                  })}
                </svg>
              </div>

              <p style={{ fontSize: 13 }}>
                {lineas.length} series ·{" "}
                {new Set(lineas.map((l) => l.url)).size} publicaciones
                con mediciones.
              </p>

              <details>
                <summary style={{ cursor: "pointer" }}>
                  Identificar las series del gráfico
                </summary>
                <ul style={{ paddingLeft: 20 }}>
                  {lineas.map((linea) => (
                    <li key={linea.id} style={{ marginBottom: 8 }}>
                      <span
                        style={{
                          display: "inline-block",
                          width: 14,
                          height: 3,
                          background: linea.color,
                          verticalAlign: "middle",
                          marginRight: 8,
                        }}
                      />
                      {linea.plataforma}
                      {linea.tecnica ? " · pendiente de verificación" : ""}
                      {" · "}
                      <a
                        href={linea.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Publicación original
                      </a>
                    </li>
                  ))}
                </ul>
              </details>
            </>
          )}

          {erroresParciales > 0 && (
            <p style={{ fontSize: 13 }}>
              {erroresParciales} publicaciones no pudieron
              incorporarse a la consulta histórica.
            </p>
          )}
        </>
      )}

      {!cargando && !error && (
        <CurvaUnificada publicaciones={publicaciones} />
      )}

      <p style={{ fontSize: 12, opacity: 0.75 }}>
        Las líneas representan publicaciones individuales, no
        crecimiento agregado de una red. Los valores heredados
        no constituyen nuevas mediciones. Las lecturas técnicas
        se muestran únicamente al activarlas.
      </p>
    </section>
  );
}
