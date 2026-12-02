import type { EvidenciaCoordinada } from "../../api/busquedaDigital";

type Props = {
  evidencias: EvidenciaCoordinada[];
  evidenciasYoutubeComplementarias?: EvidenciaCoordinada[];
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

export function InventarioFlash({ evidencias, evidenciasYoutubeComplementarias = [] }: Props) {
  const acreditadas = evidencias.filter(e => e.estado_acreditacion_flash === "ACREDITADO_CONTEXTUAL" || e.admision_informe_flash?.admitido_preliminarmente === true).length;
  return (
    <section aria-label="Publicaciones del índice en Informe Flash">
      <h2>Publicaciones del índice y evidencia recuperada</h2>
      <p>{evidencias.length} registros conservados · {acreditadas} con acreditación contextual preliminar · {evidencias.length - acreditadas} sin acreditación contextual confirmada.</p>
      <p>Se muestran todas las unidades, incluso las que no tienen URL recuperable o fecha verificada. Los datos importados no son evidencia documental verificada. Las métricas no se suman sin atribución comprobada.</p>
      {evidencias.map((e, i) => {
        const datos = e.datos as (Record<string, unknown> | null);
        const verificacion = e.verificacion_url;
        const conversacion = e.plataforma === "FACEBOOK" ? conversacionDe(e, datos) : null;
        const original = descripcionOriginal(e);
        const fecha = texto((datos || {})["publicado_en"]) || texto(e["publicado_en" as keyof EvidenciaCoordinada]);
        const fuenteFecha = texto(e["fuente_fecha_publicacion" as keyof EvidenciaCoordinada]);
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

        const coberturaInstagram =
          texto(ficha.cobertura_documental) ||
          texto(instagram?.cobertura_documental);        
        const descripcionInstagram = texto(instagram?.descripcion);
        const autorInstagram = texto(instagram?.autor_identificador) || texto(instagram?.autor);
        const identificadorInstagram = texto(instagram?.identificador_tecnico);
        const imagenInstagram = texto(instagram?.imagen_url);
        const imagenInstagramValida = /^https:\/\/[^\s]+$/i.test(imagenInstagram);
        const fuenteInstagram = texto(instagram?.fuente) || texto(e.procedencia_recuperacion);
        const metricas = ["me_gusta", "comentarios", "compartidos", "visualizaciones"]
          .filter(k => typeof datos?.[k] === "number")
          .map(k => `${k}: ${datos?.[k]} (candidato técnico)`);
        return (
          <article key={e.unidad_id || `${i}:${e.url}`} style={{ borderTop: "1px solid #aaa", padding: "12px 0" }}>
            <h3>{i + 1}. {e.titulo_inventario || e.plataforma || "Registro indexado"}</h3>
            <p><strong>Estado EMM:</strong> {e.estado_acreditacion_flash || (e.admision_informe_flash?.admitido_preliminarmente ? "Acreditación preliminar" : "No acreditado o pendiente")}</p>
            <p><strong>Recuperación:</strong> {e.estado_recuperacion || "Pendiente"} · <strong>Fuente:</strong> {e.fuente_hallazgo || "Inventario"}</p>
            {e.url ? <p><a href={e.url} target="_blank" rel="noopener noreferrer">Abrir publicación original</a></p> : <p>Sin URL específica recuperable.</p>}
            {e.descripcion_inventario && <p><strong>Descripción indexada:</strong> {e.descripcion_inventario}</p>}
            {original && <p><strong>Texto importado (no verificado):</strong> {original}</p>}
            {instagram && (
              <section aria-label="Información pública recuperada de Instagram" style={{ margin: "12px 0" }}>
                <h4>Información pública recuperada de Instagram</h4>
                <p><strong>Autor de la publicación:</strong> {autorInstagram || "No recuperado"}</p>
                {identificadorInstagram && <p><strong>Identificador técnico:</strong> {identificadorInstagram}</p>}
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
                {fuenteInstagram && <p><strong>Procedencia de los datos:</strong> {fuenteInstagram}</p>}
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
                    <strong>Cobertura:</strong>{" "}
                    {coberturaInstagram || "No informada"}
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
                          const procedencia = texto(comentario.procedencia);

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

                              <small>
                                ID: {identificador}
                                {procedencia && <> · {procedencia}</>}
                              </small>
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
            {verificacion && <details><summary>Evidencia de recuperación URL</summary><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{JSON.stringify(verificacion, null, 2)}</pre></details>}
            {datos && Object.keys(datos).length > 0 && <details><summary>Datos recuperados de plataforma y procedencia</summary><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{JSON.stringify({ procedencia: e.procedencia_recuperacion, datos }, null, 2)}</pre></details>}
            {conversacion && (
              <section aria-label="Comentarios públicos recuperados" style={{ margin: "12px 0" }}>
                <h4>Comentarios públicos recuperados</h4>
                <p>
                  <strong>Textos recuperados:</strong> {conversacion.comentarios.length}
                  {conversacion.anunciado !== null && <> · <strong>Comentarios anunciados:</strong> {conversacion.anunciado} (contador técnico)</>}
                </p>
                <p>Lectura pública parcial: los textos recuperados no representan necesariamente todos los comentarios anunciados ni sus respuestas.</p>
                <p><strong>Procedencia:</strong> {texto(conversacion.conversacion.fuente) || "No especificada"}
                  {conversacion.conversacion.conservada_de_lectura_anterior === true ? " · Conservados de una lectura anterior" : ""}
                  {texto(conversacion.conversacion.guardado_en_anterior) ? ` · Lectura anterior: ${texto(conversacion.conversacion.guardado_en_anterior)}` : ""}
                </p>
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
            <p><strong>Fecha documental:</strong> {fecha || "No acreditada"}{fuenteFecha ? ` (${fuenteFecha})` : ""}</p>
            <p><strong>Métricas disponibles:</strong> {metricas.length ? metricas.join(" · ") : "No recuperadas"}</p>
            {e.fuentes_evidencia_flash?.length ? <p><strong>Fuentes:</strong> {e.fuentes_evidencia_flash.map(f => `${f.tipo} (${f.procedencia || "sin detalle"})`).join(" · ")}</p> : null}
            {e.importacion_externa && <details><summary>Registro original y trazabilidad de importación</summary><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{JSON.stringify(e.importacion_externa, null, 2)}</pre></details>}
          </article>
        );
      })}
      {evidenciasYoutubeComplementarias.length > 0 && (
        <section aria-label="Videos YouTube complementarios" style={{ marginTop: 24, borderTop: "2px solid #888", paddingTop: 16 }}>
          <h2>Videos YouTube descubiertos en actualizaciones</h2>
          <p>
            {evidenciasYoutubeComplementarias.length} videos complementarios, separados de las {evidencias.length} unidades del índice original.
            La acreditación contextual no implica identidad de la cuenta ni atribución personal de las métricas.
          </p>
          {evidenciasYoutubeComplementarias.map((video, indice) => {
            const ficha = video as unknown as Record<string, unknown>;
            const datos = objeto(video.datos);
            const interacciones = (
              Array.isArray(ficha.interacciones_recuperadas)
                ? ficha.interacciones_recuperadas
                : Array.isArray(datos?.interacciones_recuperadas)
                  ? datos.interacciones_recuperadas
                  : []
            ).map(objeto).filter((c): c is Record<string, unknown> => c !== null)
              .filter(c => texto(c.identificador) && texto(c.texto));
            const id = texto(ficha.identificador_tecnico);
            const fecha = texto(datos?.publicado_en) || texto(ficha.publicado_en);
            const cobertura = objeto(datos?.cobertura_documental);
            const admitido = video.admision_informe_flash?.admitido_preliminarmente === true;
            const contador = typeof datos?.comentarios === "number" && Number.isFinite(datos.comentarios)
              ? numero(datos.comentarios) : "N/D";
            const metricas = (["visualizaciones", "me_gusta", "comentarios"] as const)
              .filter(campo => typeof datos?.[campo] === "number" && Number.isFinite(datos[campo] as number))
              .map(campo => `${campo}: ${numero(datos?.[campo] as number)}`);
            return (
              <article key={id || `${indice}:${video.url}`} style={{ borderTop: "1px solid #aaa", padding: "12px 0" }}>
                <h3>{indice + 1}. {texto(datos?.titulo) || video.titulo_inventario || "Video YouTube"}</h3>
                <p><strong>EMM:</strong> {admitido ? "Acreditado contextualmente" : "No acreditado o pendiente"} · <strong>Temporalidad:</strong> {texto(ficha.estado_temporal) || "No determinada"}</p>
                <p><strong>Canal:</strong> {texto(datos?.autor) || "No recuperado"} · <strong>Publicado:</strong> {fecha || "No acreditada"}</p>
                {id && <p><strong>ID técnico:</strong> {id}</p>}
                {video.url && <p><a href={video.url} target="_blank" rel="noopener noreferrer">Abrir video original</a></p>}
                {texto(datos?.descripcion) && <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}><strong>Descripción:</strong> {texto(datos?.descripcion)}</p>}
                <p><strong>Métricas técnicas:</strong> {metricas.length ? metricas.join(" · ") : "No recuperadas"}</p>
                <p><strong>Textos de comentarios y respuestas:</strong> {interacciones.length} · <strong>Comentarios informados por YouTube:</strong> {contador}</p>
                <p><strong>Procedencia:</strong> {texto(ficha.procedencia_recuperacion) || "No informada"}. Los textos recuperados pueden ser parciales y no equivalen al contador total.</p>
                {cobertura && <details><summary>Cobertura de recuperación de comentarios</summary><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{JSON.stringify(cobertura, null, 2)}</pre></details>}
                {texto(datos?.error_comentarios) && <p><strong>Limitación de comentarios:</strong> {texto(datos?.error_comentarios)}</p>}
                {interacciones.length > 0 ? (
                  <details>
                    <summary>Leer {interacciones.length} comentarios y respuestas recuperados</summary>
                    <ol>
                      {interacciones.map((comentario, j) => (
                        <li key={texto(comentario.identificador) || j} style={{ marginBottom: 14 }}>
                          <p><strong>{texto(comentario.autor) || "Autor no recuperado"}</strong>
                            {texto(comentario.fecha_hora_original) && <> · {texto(comentario.fecha_hora_original)}</>}
                            {texto(comentario.tipo) && <> · {texto(comentario.tipo)}</>}
                          </p>
                          <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{texto(comentario.texto)}</p>
                          <small>ID: {texto(comentario.identificador)} · {texto(comentario.procedencia) || "YOUTUBE_DATA_API_V3"}</small>
                        </li>
                      ))}
                    </ol>
                  </details>
                ) : <p>No hay textos de comentarios recuperados.</p>}
              </article>
            );
          })}
        </section>
      )}
    </section>
  );
}
