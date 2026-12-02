// frontend\src\components\informes\InventarioFlash.tsx

import { useState } from "react";

import type { EvidenciaCoordinada } from "../../api/busquedaDigital";

import { EvolucionRedesFlash } from "./EvolucionRedesFlash";

type Props = {
  inventarioId?: string | null;
  evidencias: EvidenciaCoordinada[];
  evidenciasYoutubeComplementarias?: EvidenciaCoordinada[];
  token?: string;
  revisionMetricas?: number;
};
const numero = (n: number): string => n.toLocaleString("es-AR");

function texto(valor: unknown): string {
  if (typeof valor === "string") return valor.trim();
  if (typeof valor === "number" && Number.isFinite(valor)) return String(valor);
  return "";
}


function descripcionOriginal(e: EvidenciaCoordinada): string {
  const original = e.importacion_externa?.original;
  if (!original || typeof original !== "object") return "";

  for (const clave of [
    "texto_original",
    "titulo_descripcion",
    "texto",
    "contenido",
    "descripcion",
    "resumen",
    "Texto",
    "Contenido",
  ]) {
    const valor = texto(original[clave]);
    if (valor) return valor;
  }

  return "";
}


type ComentarioPublico = {
  indice?: unknown;
  etiqueta?: unknown;
  texto: string;
  es_respuesta?: unknown;
  reacciones?: unknown;
};

function objeto(valor: unknown): Record<string, unknown> | null {
  return valor !== null && typeof valor === "object" && !Array.isArray(valor)
    ? valor as Record<string, unknown>
    : null;
}

function conversacionDe(e: EvidenciaCoordinada, datos: Record<string, unknown> | null) {
  const ficha = e as unknown as Record<string, unknown>;
  const conversacion = objeto(ficha.conversacion_publica) ?? objeto(datos?.conversacion_publica);
  if (!conversacion) return null;
  const comentarios: ComentarioPublico[] = Array.isArray(conversacion.comentarios)
    ? conversacion.comentarios
        .filter((c): c is Record<string, unknown> => objeto(c) !== null)
        .filter(c => texto(c.texto).length > 0)
        .map(c => ({ ...c, texto: texto(c.texto) }))
    : [];
  const anunciado = typeof datos?.comentarios === "number" && Number.isFinite(datos.comentarios)
    ? datos.comentarios
    : null;
  return { conversacion, comentarios, anunciado };
}

export function InventarioFlash({
  inventarioId = null,
  evidencias,
  evidenciasYoutubeComplementarias = [],
  token,
  revisionMetricas = 0,
}: Props) {
  const [plataformaSeleccionada, setPlataformaSeleccionada] =
    useState("TODAS");

  const urlsIndice = new Set(
    evidencias
      .map((e) => e.url?.trim().replace(/\/+$/, "").toLowerCase())
      .filter(Boolean),
  );

  const youtubeSeleccionados = evidenciasYoutubeComplementarias.filter(
    (video, indice, todos) => {
      if (
        video.origen_evidencia !== "DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO" ||
        !(
          video.estado_acreditacion_flash === "ACREDITADO_CONTEXTUAL" ||
          video.estado_acreditacion_flash === "ADMITIDO_CONTEXTUAL" ||
          (video.clasificacion_documental === "CANDIDATO_DOCUMENTAL" &&
            video.estado_temporal === "DENTRO_PERIODO")
        )
      ) {
        return false;
      }

      const url = video.url?.trim().replace(/\/+$/, "").toLowerCase();
      return Boolean(url) &&
        !urlsIndice.has(url) &&
        todos.findIndex(
          (otro) =>
            otro.url?.trim().replace(/\/+$/, "").toLowerCase() === url,
        ) === indice;
    },
  );

  const plataformaDe = (e: EvidenciaCoordinada) =>
    (e.plataforma || "SIN CLASIFICAR").trim().toUpperCase();

  const totalPublicaciones =
    evidencias.length + youtubeSeleccionados.length;

  const plataformas = Array.from(
    new Set([
      ...evidencias.map(plataformaDe),
      ...youtubeSeleccionados.map(() => "YOUTUBE"),
    ]),
  ).sort();

  const cantidadPorPlataforma = (plataforma: string) =>
    evidencias.filter((e) => plataformaDe(e) === plataforma).length +
    (plataforma === "YOUTUBE" ? youtubeSeleccionados.length : 0);

  const evidenciasVisibles = evidencias.filter(
    (e) =>
      plataformaSeleccionada === "TODAS" ||
      plataformaDe(e) === plataformaSeleccionada,
  );

  const mostrarYoutube =
    plataformaSeleccionada === "TODAS" ||
    plataformaSeleccionada === "YOUTUBE";
  const urlsEvolucion = [
    ...new Set(
      [...evidencias, ...youtubeSeleccionados]
        .map((e) => e.url?.trim())
        .filter((url): url is string => Boolean(url))
    ),
  ];    
    return (
    <section
      aria-label="Consultar publicaciones del Informe Flash"
      style={{ marginTop: 24 }}
    >
      {token && urlsEvolucion.length > 0 && (
        <EvolucionRedesFlash
          inventarioId={inventarioId}
          urls={urlsEvolucion}
          token={token}
          revision={revisionMetricas}
        />
      )}
      <details>
        <summary
          style={{
            cursor: "pointer",
            fontSize: 16,
            fontWeight: 600,
            padding: "12px 0",
          }}
        >
          Consultar publicaciones ({totalPublicaciones})
        </summary>

        <div style={{ margin: "16px 0" }}>
          <label htmlFor="filtro-plataforma-flash">
            <strong>Plataforma</strong>
          </label>

          <select
            id="filtro-plataforma-flash"
            value={plataformaSeleccionada}
            onChange={(e) => setPlataformaSeleccionada(e.target.value)}
            style={{
              display: "block",
              marginTop: 8,
              padding: 8,
              minWidth: 220,
              maxWidth: "100%",
            }}
          >
            <option value="TODAS">
              Todas ({totalPublicaciones})
            </option>

            {plataformas.map((plataforma) => (
              <option key={plataforma} value={plataforma}>
                {plataforma} ({cantidadPorPlataforma(plataforma)})
              </option>
            ))}
          </select>
        </div>

        <section aria-label="Publicaciones del índice en Informe Flash">
          <h2>Publicaciones consultadas</h2>
          <p>
            {evidenciasVisibles.length +
              (mostrarYoutube ? youtubeSeleccionados.length : 0)}
            {" "}publicaciones de la selección.
          </p>
      {evidenciasVisibles.map((e, i) => {
        const datos = e.datos as (Record<string, unknown> | null);
        const conversacion = e.plataforma === "FACEBOOK" ? conversacionDe(e, datos) : null;
        const original = descripcionOriginal(e);
        const fecha = texto((datos || {})["publicado_en"]) || texto(e["publicado_en" as keyof EvidenciaCoordinada]);
        const instagram = e.plataforma === "INSTAGRAM" ? datos : null;
        const ficha = e as unknown as Record<string, unknown>;

        const interaccionesInstagram =
          e.plataforma === "INSTAGRAM"
            ? (
                Array.isArray(ficha.interacciones_recuperadas)
                  ? ficha.interacciones_recuperadas
                  : Array.isArray(datos?.interacciones_recuperadas)
                    ? datos.interacciones_recuperadas
                    : []
              )
                .map(objeto)
                .filter((c): c is Record<string, unknown> => c !== null)
                .filter(c => texto(c.identificador) && texto(c.texto))
            : [];

        const comentariosTotalesInstagram =
          typeof instagram?.comentarios === "number" &&
          Number.isFinite(instagram.comentarios)
            ? instagram.comentarios
            : null;        
        const descripcionInstagram = texto(instagram?.descripcion);
        const autorInstagram = texto(instagram?.autor_identificador) || texto(instagram?.autor);
        const imagenInstagram = texto(instagram?.imagen_url);
        const imagenInstagramValida = /^https:\/\/[^\s]+$/i.test(imagenInstagram);
        const metricas = ["me_gusta", "comentarios", "compartidos", "visualizaciones"]
          .filter(k => typeof datos?.[k] === "number")
          .map(k => `${k.replaceAll("_", " ")}: ${numero(Number(datos?.[k]))}`);
        return (
          <article key={e.unidad_id || `${i}:${e.url}`} style={{ borderTop: "1px solid #aaa", padding: "12px 0" }}>
            <h3>{i + 1}. {e.titulo_inventario || e.plataforma || "Registro indexado"}</h3>
            <p><strong>Plataforma:</strong> {e.plataforma || "No registrada"} · <strong>Origen:</strong> {e.origen_evidencia || "No registrado"}</p>
            {e.url ? <p><a href={e.url} target="_blank" rel="noopener noreferrer">Abrir publicación original</a></p> : <p>Sin URL específica recuperable.</p>}
            {e.descripcion_inventario && <p><strong>Descripción indexada:</strong> {e.descripcion_inventario}</p>}
            {original && <p><strong>Texto importado (no verificado):</strong> {original}</p>}
            {instagram && (
              <section aria-label="Información pública recuperada de Instagram" style={{ margin: "12px 0" }}>
                <h4>Información pública recuperada de Instagram</h4>
                <p><strong>Autor de la publicación:</strong> {autorInstagram || "No recuperado"}</p>
                <p><strong>Texto de la publicación:</strong></p>
                {descripcionInstagram
                  ? <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{descripcionInstagram}</p>
                  : <p>No recuperado.</p>}
                {imagenInstagramValida && (
                  <figure style={{ margin: "12px 0" }}>
                    <img src={imagenInstagram} alt="Portada pública de la publicación de Instagram" loading="lazy" referrerPolicy="no-referrer" style={{ maxWidth: "100%", maxHeight: "320px", objectFit: "contain" }} />
                    <figcaption>Imagen de portada recuperada; su disponibilidad depende del servidor de origen.</figcaption>
                  </figure>
                )}
                <p>Las métricas pertenecen a esta publicación; no acreditan por sí solas la titularidad de la cuenta investigada.</p>
                <p>El contador de comentarios no representa textos individuales recuperados.</p>
                <section
                  aria-label="Comentarios documentados de Instagram"
                  style={{ marginTop: 12 }}
                >
                  <h5>Comentarios públicos documentados</h5>

                  <p>
                    <strong>Comentarios recuperados:</strong>{" "}
                    {interaccionesInstagram.length}
                    {" · "}
                    <strong>Comentarios totales informados:</strong>{" "}
                    {comentariosTotalesInstagram === null
                      ? "N/D"
                      : numero(comentariosTotalesInstagram)}
                  </p>

                  <p>
                    Los comentarios recuperados corresponden a lecturas públicas
                    parciales. No representan necesariamente la totalidad de
                    comentarios de la publicación.
                  </p>

                  {interaccionesInstagram.length > 0 ? (
                    <details>
                      <summary>
                        Leer {interaccionesInstagram.length} comentarios recuperados
                      </summary>

                      <ol>
                        {interaccionesInstagram.map((comentario, indice) => {
                          const identificador = texto(comentario.identificador);
                          const autor = texto(comentario.autor);
                          const fecha = texto(comentario.fecha_hora_original);
                          const contenido = texto(comentario.texto);
                          const urlComentario = texto(comentario.url);

                          return (
                            <li
                              key={identificador || indice}
                              style={{ marginBottom: 16 }}
                            >
                              <p>
                                <strong>{autor || "Autor no recuperado"}</strong>
                                {fecha && <> · {fecha}</>}
                              </p>

                              <p style={{
                                whiteSpace: "pre-wrap",
                                overflowWrap: "anywhere"
                              }}>
                                {contenido}
                              </p>

                              {/^https:\/\/[^\s]+$/i.test(urlComentario) && (
                                <p>
                                  <a
                                    href={urlComentario}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                  >
                                    Abrir comentario original
                                  </a>
                                </p>
                              )}
                            </li>
                          );
                        })}
                      </ol>
                    </details>
                  ) : (
                    <p>No hay textos de comentarios recuperados.</p>
                  )}
                </section>                
              </section>
            )}
            {conversacion && (
              <section aria-label="Comentarios públicos recuperados" style={{ margin: "12px 0" }}>
                <h4>Comentarios públicos recuperados</h4>
                <p>
                  <strong>Textos recuperados:</strong> {conversacion.comentarios.length}
                  {conversacion.anunciado !== null && <> · <strong>Comentarios anunciados:</strong> {conversacion.anunciado} (contador técnico)</>}
                </p>
                <p>Lectura pública parcial: los textos recuperados no representan necesariamente todos los comentarios anunciados ni sus respuestas.</p>
                {conversacion.comentarios.length > 0 ? (
                  <details>
                    <summary>Leer {conversacion.comentarios.length} textos recuperados</summary>
                    <ol>
                      {conversacion.comentarios.map((comentario, j) => (
                        <li key={`${j}:${texto(comentario.indice)}`} style={{ marginBottom: "10px" }}>
                          {texto(comentario.etiqueta) && <strong>{texto(comentario.etiqueta)}: </strong>}
                          <span style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{comentario.texto}</span>
                          {comentario.es_respuesta === true && <span> (respuesta)</span>}
                          {comentario.reacciones !== null && comentario.reacciones !== undefined && texto(comentario.reacciones) && <span> · Reacciones: {texto(comentario.reacciones)}</span>}
                        </li>
                      ))}
                    </ol>
                  </details>
                ) : <p>No se recuperaron textos de comentarios para esta publicación.</p>}
              </section>
            )}
            <p><strong>Fecha documental:</strong> {fecha || "No disponible"}</p>
            <p><strong>Métricas disponibles:</strong> {metricas.length ? metricas.join(" · ") : "No recuperadas"}</p>
          </article>
        );
      })}
    </section>

    {mostrarYoutube && youtubeSeleccionados.length > 0 && (
      <section style={{ marginTop: 28 }}>
        <h2>YouTube · Resultados de búsqueda complementaria</h2>
        <p>{youtubeSeleccionados.length} publicaciones complementarias de YouTube.</p>

        {youtubeSeleccionados.map((video, i) => {
          const datos = video.datos;
          const youtube = datos as
            | (typeof datos & {
                titulo?: string | null;
                descripcion?: string | null;
                video_id?: string | null;
              })
            | null;

          const videoId =
            youtube?.video_id ||
            video.identificador_tecnico ||
            "";

          const miniatura = /^[a-zA-Z0-9_-]{11}$/.test(videoId)
            ? `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`
            : null;

          const fecha = datos?.publicado_en ?? null;

          const metricas = [
            ["Visualizaciones", datos?.visualizaciones],
            ["Me gusta", datos?.me_gusta],
            ["Comentarios", datos?.comentarios],
          ].filter(
            (item) =>
              typeof item[1] === "number" &&
              Number.isFinite(item[1])
          );

          return (
            <article
              key={video.identificador_tecnico || video.url || i}
              style={{
                padding: 16,
                marginTop: 14,
                border: "1px solid #d1d5db",
                borderRadius: 10,
              }}
            >
              <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
                {miniatura && (
                  <a href={video.url} target="_blank" rel="noopener noreferrer">
                    <img
                      src={miniatura}
                      alt={`Miniatura del video ${i + 1}`}
                      loading="lazy"
                      style={{
                        width: 240,
                        maxWidth: "100%",
                        aspectRatio: "16 / 9",
                        objectFit: "cover",
                        borderRadius: 8,
                      }}
                    />
                  </a>
                )}

                <div style={{ flex: "1 1 300px", minWidth: 0 }}>
                  <h3>
                    {youtube?.titulo ||
                      video.titulo_inventario ||
                      `Video complementario ${i + 1}`}
                  </h3>

                  <p>
                    <strong>Canal:</strong>{" "}
                    {youtube?.autor || "No recuperado"}
                  </p>

                  <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
                    <strong>Descripción:</strong>{" "}
                    {youtube?.descripcion ||
                      video.descripcion_inventario ||
                      "No recuperada"}
                  </p>
                </div>
              </div>

              <p>
                <strong>URL:</strong>{" "}
                <a
                  href={video.url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {video.url}
                </a>
              </p>

              <p>
                <strong>Fecha de publicación:</strong>{" "}
                {fecha || "No recuperada"}
              </p>

              <p>
                <strong>Métricas disponibles:</strong>{" "}
                {metricas.length
                  ? metricas
                      .map(
                        ([nombre, valor]) =>
                          `${nombre}: ${Number(valor).toLocaleString("es-AR")}`
                      )
                      .join(" · ")
                  : "No recuperadas"}
              </p>
            </article>
          );
        })}
      </section>
    )}
      </details>
    </section>
  );
}
