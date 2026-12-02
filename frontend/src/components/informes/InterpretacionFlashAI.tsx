
import { useEffect, useState } from "react";
import {
  interpretarInformeFlash,
  type RespuestaInterpretacionFlash,
} from "../../api/busquedaDigital";

type Props = {
  inventarioId: string;
  ejecucionId: string | null;
  token: string;
  interpretacionDesactualizada?: boolean;
  indicadores: {
    titulo: string;
    periodo: string;
    publicaciones: number;
    publicacionesConMetricas: number;
    reacciones: number | null;
    comentarios: number | null;
    compartidos: number | null;
    visualizaciones: number | null;
  };
};

type InformeEditable = {
  sintesis: string;
  temas: string[];
  narrativas: string[];
  hallazgos: string[];
  limitaciones: string[];
};

function crearBorrador(
  respuesta: RespuestaInterpretacionFlash,
): InformeEditable {
  const contenido = respuesta.interpretacion;

  return {
    sintesis: contenido.sintesis_ejecutiva,
    temas: contenido.temas.map(
      (tema) => `${tema.tema}\n${tema.descripcion}`,
    ),
    narrativas: contenido.narrativas.map(
      (item) => item.afirmacion,
    ),
    hallazgos: contenido.hallazgos.map(
      (item) => item.afirmacion,
    ),
    limitaciones: [...contenido.limitaciones],
  };
}

export function InterpretacionFlashAI({
  inventarioId,
  ejecucionId,
  token,
  interpretacionDesactualizada = false,
  indicadores,
}: Props) {
  const [respuesta, setRespuesta] =
    useState<RespuestaInterpretacionFlash | null>(null);

  const [borrador, setBorrador] =
    useState<InformeEditable | null>(null);

  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aprobado, setAprobado] = useState(false);

  useEffect(() => {
    setRespuesta(null);
    setBorrador(null);
    setAprobado(false);
    setError(null);
  }, [inventarioId, ejecucionId]);

  async function interpretar() {
    if (!inventarioId || !ejecucionId || cargando) return;

    setCargando(true);
    setError(null);
    setAprobado(false);
    setRespuesta(null);
    setBorrador(null);

    try {
      const datos = await interpretarInformeFlash(
        inventarioId,
        ejecucionId,
        token,
      );

      setRespuesta(datos);
      setBorrador(crearBorrador(datos));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo interpretar el informe.",
      );
    } finally {
      setCargando(false);
    }
  }

  function modificarTexto(
    campo: keyof InformeEditable,
    valor: string,
    indice?: number,
  ) {
    setBorrador((actual) => {
      if (!actual) return actual;

      if (campo === "sintesis") {
        return { ...actual, sintesis: valor };
      }

      if (indice === undefined) return actual;

      const elementos = [...actual[campo]];
      elementos[indice] = valor;

      return { ...actual, [campo]: elementos };
    });

    setAprobado(false);
  }

  function editorLista(
    titulo: string,
    campo: Exclude<keyof InformeEditable, "sintesis">,
  ) {
    if (!borrador) return null;

    return (
      <section className="informe-flash__seccion">
        <h3>{titulo}</h3>

        {borrador[campo].length === 0 && (
          <p>No se identificaron elementos en esta sección.</p>
        )}

        {borrador[campo].map((texto, indice) => (
          <textarea
            key={`${campo}-${indice}`}
            aria-label={`${titulo} ${indice + 1}`}
            value={texto}
            rows={4}
            onChange={(event) =>
              modificarTexto(
                campo,
                event.target.value,
                indice,
              )
            }
            style={{
              display: "block",
              width: "100%",
              boxSizing: "border-box",
              marginBottom: 12,
              padding: 12,
              fontFamily: "inherit",
            }}
          />
        ))}
      </section>
    );
  }
  const estilosImpresion = `
    @media print {
      @page {
        size: A4;
        margin: 15mm;
      }

      body * {
        visibility: hidden !important;
      }

      #datos-informe-flash-imprimible,
      #datos-informe-flash-imprimible * {
        visibility: visible !important;
      }

      #datos-informe-flash-imprimible {
        position: absolute !important;
        left: 0 !important;
        top: 0 !important;
        width: 100% !important;
        max-width: none !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        box-shadow: none !important;
        background: white !important;
        color: black !important;
      }

      #datos-informe-flash-imprimible details {
        display: none !important;
      }

      #datos-informe-flash-imprimible h2,
      #datos-informe-flash-imprimible h3 {
        break-after: avoid;
      }

      #datos-informe-flash-imprimible p {
        orphans: 3;
        widows: 3;
      }
    }
  `;
  return (
    <section
      className="informe-flash__seccion"
      aria-label="Interpretación DATOS AI"
    >
      <style>{estilosImpresion}</style>
      
      <h2>DATOS AI — Interpretación e Informe</h2>

      {interpretacionDesactualizada && (
        <p role="status" style={{ border: "1px solid #d97706", background: "#fffbeb", padding: 10 }}>
          La interpretación DATOS AI corresponde a una versión anterior del corpus y está desactualizada.
        </p>
      )}

      <p>
        Interpretación del corpus documental de la investigación.
      </p>

      <div className="informe-flash__acciones">
        <button
          type="button"
          onClick={() => void interpretar()}
          disabled={!ejecucionId || cargando}
        >
          {cargando
          ? "Generando Informe Flash..."
          : "Informe Flash"}
        </button>
      </div>

      {!ejecucionId && (
        <p role="status">
          Se necesita una ejecución identificada para interpretar
          esta investigación.
        </p>
      )}

      {error && <p role="alert">{error}</p>}

      {respuesta && borrador && (
        <div className="informe-flash__panel">
          <article
            id="datos-informe-flash-imprimible"
            aria-label="Informe Flash ejecutivo"
            style={{
              padding: 24,
              marginBottom: 28,
              background: "#ffffff",
              border: "1px solid #dbe3eb",
              borderRadius: 8,
              lineHeight: 1.65,
            }}
          >
            <p style={{ fontSize: 12, fontWeight: 700, color: "#475569" }}>
              DATOS CONSULTORA · INTELLIGENCE PLATFORM
            </p>

            <h2 style={{ textTransform: "uppercase" }}>
              {indicadores.titulo}
            </h2>

            <h3>Informe Flash by DATOS</h3>

            <p>
              <strong>Actualización:</strong> {indicadores.periodo}
            </p>

            <div style={{ margin: "24px 0" }}>
              <p>
                ➕ <strong>
                  {indicadores.reacciones === null
                    ? "N/D"
                    : indicadores.reacciones.toLocaleString("es-AR")}
                </strong> me gusta / reacciones observadas.
              </p>

              <p>
                📲 <strong>
                  {indicadores.publicaciones.toLocaleString("es-AR")}
                </strong> publicaciones registradas.
              </p>

              <p>
                💬 <strong>
                  {indicadores.comentarios === null
                    ? "N/D"
                    : indicadores.comentarios.toLocaleString("es-AR")}
                </strong> comentarios contabilizados.
              </p>

              <p>
                🔁 <strong>
                  {indicadores.compartidos === null
                    ? "N/D"
                    : indicadores.compartidos.toLocaleString("es-AR")}
                </strong> compartidos contabilizados.
              </p>

              <p>
                👁️ <strong>
                  {indicadores.visualizaciones === null
                    ? "N/D"
                    : indicadores.visualizaciones.toLocaleString("es-AR")}
                </strong> visualizaciones observadas.
              </p>
            </div>

            <h3>🚦 SENTIMENT</h3>
            <p>
              No se dispone todavía de una clasificación cuantitativa
              de sentimiento con cobertura suficiente para publicar porcentajes.
            </p>

            <h3>👤 AUDIENCIA</h3>
            <p>
              No se dispone todavía de datos demográficos verificables
              para caracterizar la audiencia.
            </p>

            <h3>🔍 INSIGHTS</h3>

            {borrador.sintesis.trim() && (
              <p>{borrador.sintesis}</p>
            )}

            {borrador.hallazgos.map((hallazgo, indice) => (
              <p key={`hallazgo-${indice}`}>
                • {hallazgo}
              </p>
            ))}

            {borrador.narrativas.map((narrativa, indice) => (
              <p key={`narrativa-${indice}`}>
                • {narrativa}
              </p>
            ))}

            {borrador.hallazgos.length === 0 &&
              borrador.narrativas.length === 0 && (
                <p>No se identificaron hallazgos adicionales.</p>
              )}

            <details style={{ marginTop: 20 }}>
              <summary>Alcance y limitaciones del informe</summary>

              <p>
                {indicadores.publicacionesConMetricas} de{" "}
                {indicadores.publicaciones} publicaciones cuentan
                con al menos una métrica disponible.
              </p>

              <p>
                Las cifras representan contadores observados en las
                publicaciones disponibles. No equivalen a audiencia
                única, alcance total ni actividad diaria.
              </p>

              {borrador.limitaciones.map((limitacion, indice) => (
                <p key={indice}>• {limitacion}</p>
              ))}
            </details>
          </article> 
          <div
            className="informe-flash__acciones"
            style={{ marginBottom: 24 }}
          >
            <button
              type="button"
              onClick={() => window.print()}
              disabled={!aprobado}
            >
              Imprimir / Guardar PDF
            </button>
          </div>        
          <p>
            <strong>Proveedor:</strong> {respuesta.proveedor}
            {" · "}
            <strong>Modelo:</strong> {respuesta.modelo}
            {" · "}
            <strong>Origen:</strong> {respuesta.origen_datos}
          </p>

          <p style={{ fontSize: 12 }}>
            Huella documental: {respuesta.huella_corpus_sha256}
          </p>

          <h3>Síntesis ejecutiva</h3>

          <textarea
            aria-label="Síntesis ejecutiva"
            value={borrador.sintesis}
            rows={8}
            onChange={(event) =>
              modificarTexto("sintesis", event.target.value)
            }
            style={{
              width: "100%",
              boxSizing: "border-box",
              padding: 12,
              fontFamily: "inherit",
            }}
          />

          {editorLista("Temas principales", "temas")}
          {editorLista("Narrativas", "narrativas")}
          {editorLista("Hallazgos", "hallazgos")}
          {editorLista("Limitaciones", "limitaciones")}

          <details>
            <summary>Referencias documentales de Gemini</summary>

            {(
              [
                ["Temas", respuesta.interpretacion.temas],
                ["Narrativas", respuesta.interpretacion.narrativas],
                ["Hallazgos", respuesta.interpretacion.hallazgos],
              ] as const
            ).map(([titulo, elementos]) => (
              <div key={titulo}>
                <h4>{titulo}</h4>

                {elementos.map((elemento, indice) => (
                  <p key={indice}>
                    <strong>Elemento {indice + 1}:</strong>{" "}
                    Evidencias:{" "}
                    {elemento.ids_evidencia.join(", ") || "N/D"}
                    {" · "}
                    Comentarios:{" "}
                    {elemento.ids_comentario.join(", ") || "N/D"}
                  </p>
                ))}
              </div>
            ))}
          </details>

          {respuesta.advertencias.length > 0 && (
            <section>
              <h3>Advertencias de interpretación</h3>
              <ul>
                {respuesta.advertencias.map((texto, indice) => (
                  <li key={indice}>{texto}</li>
                ))}
              </ul>
            </section>
          )}

          <label style={{ display: "block", marginTop: 20 }}>
            <input
              type="checkbox"
              checked={aprobado}
              onChange={(event) =>
                setAprobado(event.target.checked)
              }
            />{" "}
            He revisado y apruebo el contenido cualitativo.
          </label>

          <p role="status">
            {aprobado
              ? "Contenido cualitativo aprobado en esta sesión."
              : "Contenido pendiente de aprobación."}
          </p>

          <p style={{ fontSize: 12 }}>
            Esta aprobación es local. Las modificaciones editoriales
            todavía no se guardan en el servidor ni habilitan
            la exportación PDF integral.
          </p>
        </div>
      )}
    </section>
  );
}

