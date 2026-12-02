import { useMemo, useState } from "react";
import type { DatosNubePalabras } from "../../api/busquedaDigital";

type Modo = "ambos" | "publicaciones" | "comentarios";
type Props = { datos: DatosNubePalabras };

type Rectangulo = { izquierda: number; derecha: number; arriba: number; abajo: number };
type PalabraUbicada = {
  termino: string;
  documentos: number;
  frecuencia: number;
  publicaciones: DatosNubePalabras["terminos"][number]["publicaciones"];
  comentarios: DatosNubePalabras["terminos"][number]["comentarios"];
  x: number;
  y: number;
  tamano: number;
  color: string;
};

const ANCHO = 900;
const ALTO = 580;
const CENTRO_X = ANCHO / 2;
const CENTRO_Y = ALTO / 2;
const MARGEN = 18;
const SEPARACION = 9;
const COLORES = ["#2563eb", "#0f766e", "#7c3aed", "#b45309", "#475569"];

// Estimación conservadora de ancho para evitar depender de medidas del DOM.
// La separación extra contempla diferencias entre fuentes y navegadores.
function anchoEstimado(texto: string, tamano: number, negrita = false): number {
  let unidades = 0;
  for (const caracter of texto) {
    if (/[ilI1.,:;!'| ]/.test(caracter)) unidades += 0.32;
    else if (/[mwMW@%]/.test(caracter)) unidades += 0.95;
    else if (/[A-ZÁÉÍÓÚÑ]/.test(caracter)) unidades += 0.76;
    else unidades += 0.66;
  }
  return unidades * tamano * (negrita ? 1.13 : 1.1) + 12;
}

function caja(x: number, y: number, ancho: number, alto: number): Rectangulo {
  return {
    izquierda: x - ancho / 2,
    derecha: x + ancho / 2,
    arriba: y - alto / 2,
    abajo: y + alto / 2,
  };
}

function seCruzan(a: Rectangulo, b: Rectangulo): boolean {
  return !(
    a.derecha + SEPARACION <= b.izquierda ||
    b.derecha + SEPARACION <= a.izquierda ||
    a.abajo + SEPARACION <= b.arriba ||
    b.abajo + SEPARACION <= a.arriba
  );
}

function dentroDeLienzo(rect: Rectangulo): boolean {
  return rect.izquierda >= MARGEN && rect.derecha <= ANCHO - MARGEN &&
    rect.arriba >= MARGEN && rect.abajo <= ALTO - MARGEN;
}

export function NubePalabrasFlash({ datos }: Props) {
  const [modo, setModo] = useState<Modo>("ambos");
  const [seleccionado, setSeleccionado] = useState<string | null>(null);

  const terminos = useMemo(() => datos.terminos
    .map((item) => ({
      ...item,
      documentos: modo === "ambos" ? item.frecuencia_documental : item[modo].documentos,
      frecuencia: modo === "ambos" ? item.frecuencia : item[modo].frecuencia,
    }))
    .filter((item) => item.documentos > 0)
    .sort((a, b) => b.documentos - a.documentos || b.frecuencia - a.frecuencia ||
      a.termino.localeCompare(b.termino))
    .slice(0, 40), [datos.terminos, modo]);

  const ubicacion = useMemo(() => {
    const maximo = Math.max(1, ...terminos.map((item) => item.documentos));
    const tamanoEntidad = Math.min(36, Math.max(18, 640 / Math.max(1, datos.entidad.length)));
    const anchoEntidad = anchoEstimado(datos.entidad, tamanoEntidad, true) + 36;
    const zonaCentral = caja(CENTRO_X, CENTRO_Y, Math.min(ANCHO - 50, anchoEntidad), tamanoEntidad + 54);
    const ocupados: Rectangulo[] = [zonaCentral];
    const palabras: PalabraUbicada[] = [];

    for (const [indice, item] of terminos.entries()) {
      const tamano = 12 + 18 * Math.sqrt(item.documentos / maximo);
      const ancho = anchoEstimado(item.termino, tamano);
      const alto = tamano * 1.4;
      let encontrada: { x: number; y: number; rect: Rectangulo } | null = null;

      // Espiral de Arquímedes: se prueban posiciones hasta encontrar una libre.
      // Se alterna el punto de partida por término para evitar alineaciones rígidas.
      for (let paso = 0; paso < 2600; paso++) {
        const angulo = paso * 0.23 + indice * 2.399963229728653;
        const radio = 18 + paso * 0.27;
        const x = CENTRO_X + Math.cos(angulo) * radio * 1.28;
        const y = CENTRO_Y + Math.sin(angulo) * radio * 0.78;
        const rect = caja(x, y, ancho, alto);
        if (!dentroDeLienzo(rect)) continue;
        if (ocupados.some((anterior) => seCruzan(rect, anterior))) continue;
        encontrada = { x, y, rect };
        break;
      }

      // Si no hay lugar suficiente, se omite la palabra antes que superponerla.
      if (!encontrada) continue;
      ocupados.push(encontrada.rect);
      palabras.push({
        termino: item.termino,
        documentos: item.documentos,
        frecuencia: item.frecuencia,
        publicaciones: item.publicaciones,
        comentarios: item.comentarios,
        x: encontrada.x,
        y: encontrada.y,
        tamano,
        color: COLORES[indice % COLORES.length],
      });
    }
    return { palabras, tamanoEntidad };
  }, [terminos, datos.entidad]);

  const detalle = ubicacion.palabras.find((item) => item.termino === seleccionado);

  return (
    <section aria-label="Nube de palabras del Informe Flash" style={{ margin: "28px 0" }}>
      <h3>Nube de palabras</h3>
      <p>
        Términos de las publicaciones y comentarios recuperados. El tamaño representa
        la cantidad de documentos que contienen cada término.
      </p>
      <div role="group" aria-label="Origen de los términos" style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "16px 0" }}>
        {(["ambos", "publicaciones", "comentarios"] as const).map((opcion) => (
          <button
            key={opcion}
            type="button"
            aria-pressed={modo === opcion}
            onClick={() => { setModo(opcion); setSeleccionado(null); }}
            style={{
              padding: "8px 14px", borderRadius: 8, border: "1px solid #94a3b8",
              background: modo === opcion ? "#1d4ed8" : "transparent",
              color: modo === opcion ? "#fff" : "inherit", cursor: "pointer",
            }}
          >
            {opcion === "ambos" ? "Ambos" : opcion === "publicaciones" ? "Publicaciones" : "Comentarios"}
          </button>
        ))}
      </div>
      <div style={{ border: "1px solid #cbd5e1", borderRadius: 12, overflow: "hidden" }}>
        <svg viewBox={`0 0 ${ANCHO} ${ALTO}`} width="100%" role="img"
          aria-label={`Nube de palabras sobre ${datos.entidad}`} style={{ display: "block" }}>
          <text x={CENTRO_X} y={CENTRO_Y} textAnchor="middle" dominantBaseline="middle"
            fontSize={ubicacion.tamanoEntidad} fontWeight="700" fill="currentColor">
            {datos.entidad}
          </text>
          {ubicacion.palabras.map((item) => (
            <text key={item.termino} x={item.x} y={item.y} textAnchor="middle"
              dominantBaseline="middle" fontSize={item.tamano}
              fontWeight={seleccionado === item.termino ? 700 : 500}
              fill={item.color} onClick={() => setSeleccionado(item.termino)}
              style={{ cursor: "pointer" }}>
              <title>{item.termino}: {item.documentos} documentos</title>
              {item.termino}
            </text>
          ))}
        </svg>
      </div>
      <p style={{ fontSize: 13, color: "#64748b" }}>
        {datos.cobertura.publicaciones_analizadas} publicaciones con texto ·{" "}
        {datos.cobertura.comentarios_analizados} comentarios con contenido útil ·{" "}
        {datos.total_terminos_distintos} términos distintos.
        {ubicacion.palabras.length < terminos.length &&
          ` Se muestran ${ubicacion.palabras.length} de ${terminos.length} términos seleccionados por espacio disponible.`}
      </p>
      {detalle && (
        <div style={{ marginTop: 14, padding: 16, border: "1px solid #cbd5e1", borderRadius: 8 }}>
          <h4>{detalle.termino}</h4>
          <p>{detalle.documentos} documentos · {detalle.frecuencia} apariciones</p>
          <p>Publicaciones: {detalle.publicaciones.documentos} · Comentarios: {detalle.comentarios.documentos}</p>
          <details>
            <summary>Ver publicaciones de procedencia</summary>
            <ul>
              {[...new Set([...detalle.publicaciones.urls, ...detalle.comentarios.urls])].map((url) => (
                <li key={url}>
                  <a href={url} target="_blank" rel="noopener noreferrer">{url}</a>
                </li>
              ))}
            </ul>
          </details>
        </div>
      )}
    </section>
  );
}
