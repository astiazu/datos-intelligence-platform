// frontend\src\pages\RespuestasParticipacion.tsx
import { useEffect, useState } from "react";

import type { Pregunta, PreguntaOpcion, Respuesta } from "../types";

import {
  obtenerPreguntasPorEncuesta,
  obtenerOpcionesPregunta,
} from "../api/preguntas";

import { obtenerRespuestasPorParticipacion } from "../api/respuestas";

type RespuestasParticipacionProps = {
  participacionId: string;
  encuestaId: string;
  estadoParticipacion: string;
};

export function RespuestasParticipacion({
  participacionId,
  encuestaId,
  estadoParticipacion,
}: RespuestasParticipacionProps) {
  // ======================================================
  // ESTADO
  // ======================================================

  const [preguntas, setPreguntas] = useState<Pregunta[]>([]);

  const [respuestas, setRespuestas] = useState<Respuesta[]>([]);

  const [opcionesPorPregunta, setOpcionesPorPregunta] = useState<
    Record<string, PreguntaOpcion[]>
  >({});

  const [cargando, setCargando] = useState(true);

  const [error, setError] = useState("");

  // ======================================================
  // CARGA
  // ======================================================

  useEffect(() => {
    async function cargar() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        // ==============================================
        // PREGUNTAS + RESPUESTAS
        // ==============================================

        const [preguntasData, respuestasData] = await Promise.all([
          obtenerPreguntasPorEncuesta(encuestaId, token),
          obtenerRespuestasPorParticipacion(participacionId, token),
        ]);

        preguntasData.sort((a, b) => a.orden - b.orden);

        setPreguntas(preguntasData);

        setRespuestas(respuestasData);

        // ==============================================
        // OPCIONES POR PREGUNTA
        // ==============================================

        const paresOpciones = await Promise.all(
          preguntasData.map(async (pregunta) => {
            const opciones = await obtenerOpcionesPregunta(pregunta.id, token);

            opciones.sort((a, b) => a.orden - b.orden);

            return [pregunta.id, opciones] as const;
          }),
        );

        setOpcionesPorPregunta(Object.fromEntries(paresOpciones));
      } catch {
        setError("No se pudieron cargar las respuestas.");
      } finally {
        setCargando(false);
      }
    }

    cargar();
  }, [participacionId, encuestaId]);

  // ======================================================
  // CARGANDO
  // ======================================================

  if (cargando) {
    return <p>Cargando respuestas...</p>;
  }

  // ======================================================
  // ERROR
  // ======================================================

  if (error) {
    return <p>{error}</p>;
  }

  // ======================================================
  // ESTADO OPERATIVO DE LA PARTICIPACIÓN
  // ======================================================

  const estado = estadoParticipacion.toUpperCase();

  const participacionInhabilitada = estado === "INHABILITADA";

  const participacionCompletada = estado === "COMPLETADA";

  const participacionCerradaSinCompletar = [
    "RECHAZADA",
    "NO_RESPONDE",
    "ABANDONADA",
  ].includes(estado);

  const participacionOperativa =
    !participacionInhabilitada && !participacionCerradaSinCompletar;

  // ======================================================
  // RESUMEN DE COMPLETITUD
  // ======================================================

  const totalPreguntas = preguntas.length;

  const respondidas = preguntas.filter((pregunta) =>
    respuestas.some((respuesta) => respuesta.pregunta_id === pregunta.id),
  ).length;

  const pendientes = totalPreguntas - respondidas;

  const obligatoriasPendientes = preguntas.filter(
    (pregunta) =>
      pregunta.obligatoria &&
      !respuestas.some((respuesta) => respuesta.pregunta_id === pregunta.id),
  ).length;

  const porcentajeCompletado =
    totalPreguntas > 0 ? Math.round((respondidas / totalPreguntas) * 100) : 0;

  // ======================================================
  // MENSAJE GENERAL SEGÚN ESTADO
  // ======================================================

  let tituloEstado = "Seguimiento de completitud";

  let descripcionEstado =
    "La participación se encuentra en curso. Las preguntas obligatorias pendientes requieren atención.";

  let claseResumenEstado = "cuestionario-estado-operativo";

  if (participacionCompletada) {
    tituloEstado = "Cuestionario completado";

    descripcionEstado =
      "La participación fue completada. Se muestran las respuestas registradas.";

    claseResumenEstado = "cuestionario-estado-completado";
  } else if (participacionInhabilitada) {
    tituloEstado = "Cuestionario no aplicable";

    descripcionEstado =
      "Esta participación fue inhabilitada y no requiere completar las preguntas pendientes.";

    claseResumenEstado = "cuestionario-estado-neutral";
  } else if (participacionCerradaSinCompletar) {
    tituloEstado = "Participación cerrada sin completar";

    descripcionEstado =
      "El trabajo de campo finalizó para esta participación. Las respuestas existentes se conservan como registro.";

    claseResumenEstado = "cuestionario-estado-cerrado";
  }

  // ======================================================
  // RENDER
  // ======================================================

  return (
    <section
      className="dashboard-section"
      style={{
        marginTop: "20px",
      }}
    >
      {/* ==================================================
          CABECERA
         ================================================== */}

      <div className="respuestas-header">
        <div>
          <p className="dashboard-eyebrow">Cuestionario</p>

          <h2>Estado de respuestas</h2>

          <p>Estado del cuestionario para esta participación.</p>
        </div>

        <div
          className={`
            respuestas-porcentaje
            ${
              participacionInhabilitada || participacionCerradaSinCompletar
                ? "respuestas-porcentaje-neutral"
                : participacionCompletada
                  ? "respuestas-porcentaje-ok"
                  : ""
            }
          `}
        >
          {participacionInhabilitada ? "N/A" : `${porcentajeCompletado}%`}
        </div>
      </div>

      {/* ==================================================
          MENSAJE DE ESTADO
         ================================================== */}

      <div
        className={`
          cuestionario-estado
          ${claseResumenEstado}
        `}
      >
        <strong>{tituloEstado}</strong>

        <p>{descripcionEstado}</p>
      </div>

      {/* ==================================================
          RESUMEN
         ================================================== */}

      <div className="respuestas-resumen">
        <div
          className="
            resumen-card
            resumen-total
          "
        >
          <span>Total</span>

          <strong>{totalPreguntas}</strong>

          <small>preguntas</small>
        </div>

        <div
          className="
            resumen-card
            resumen-ok
          "
        >
          <span>Respondidas</span>

          <strong>{respondidas}</strong>

          <small>registradas</small>
        </div>

        <div
          className={`resumen-card
            ${
              !participacionOperativa
                ? "resumen-neutral"
                : pendientes > 0
                  ? "resumen-pendiente"
                  : "resumen-ok"
            }
          `}
        >
          <span>Sin respuesta</span>

          <strong>{pendientes}</strong>

          <small>{pendientes > 0 ? "preguntas" : "ninguna pendiente"}</small>
        </div>

        {participacionOperativa && (
          <div
            className={`
              resumen-card
              ${
                obligatoriasPendientes > 0
                  ? "resumen-alerta"
                  : "resumen-ok"
              }
            `}
          >
            <span>Obligatorias pendientes</span>

            <strong>{obligatoriasPendientes}</strong>

            <small>
              {obligatoriasPendientes > 0
                ? "requieren atención"
                : "sin pendientes"}
            </small>
          </div>
        )}

        {!participacionOperativa && (
          <div
            className="
              resumen-card
              resumen-neutral
            "
          >
            <span>Estado operativo</span>

            <strong className="resumen-estado-texto">{estado}</strong>

            <small>no requiere completar</small>
          </div>
        )}
      </div>

      {/* ==================================================
          LISTADO DE PREGUNTAS
         ================================================== */}

      <div
        className="encuesta-secciones"
        style={{
          marginTop: "20px",
        }}
      >
        {preguntas.map((pregunta, index) => {
          // ==============================================
          // BUSCAR RESPUESTA
          // ==============================================

          const respuesta = respuestas.find(
            (item) => item.pregunta_id === pregunta.id,
          );

          const respondida = Boolean(respuesta);

          const opcionesPregunta = opcionesPorPregunta[pregunta.id] ?? [];

          // ==============================================
          // VALOR MOSTRADO
          // ==============================================

          let valorMostrado = "Sin respuesta";

          if (respuesta) {
            if (respuesta.valor_texto !== null) {
              valorMostrado = respuesta.valor_texto;
            } else if (respuesta.valor_numerico !== null) {
              valorMostrado = String(respuesta.valor_numerico);
            } else if (respuesta.valor_booleano !== null) {
              valorMostrado = respuesta.valor_booleano ? "Sí" : "No";
            } else if (respuesta.opciones.length > 0) {
              const textos = respuesta.opciones.map((respuestaOpcion) => {
                const opcion = opcionesPregunta.find(
                  (item) => item.id === respuestaOpcion.opcion_id,
                );

                return opcion ? opcion.texto : respuestaOpcion.opcion_id;
              });

              valorMostrado = textos.join(", ");
            }
          }

          // ==============================================
          // CLASE VISUAL
          // ==============================================

          let claseEstado = "respuesta-card-pendiente";

          if (respondida) {
            claseEstado = "respuesta-card-ok";
          } else if (!participacionOperativa) {
            claseEstado = "respuesta-card-neutral";
          } else if (pregunta.obligatoria) {
            claseEstado = "respuesta-card-alerta";
          }

          // ==============================================
          // TEXTO DE ESTADO
          // ==============================================

          let textoEstado = "Pendiente";

          if (respondida) {
            textoEstado = "Respondida";
          } else if (participacionInhabilitada) {
            textoEstado = "No aplica";
          } else if (participacionCerradaSinCompletar) {
            textoEstado = "Sin respuesta";
          } else if (pregunta.obligatoria) {
            textoEstado = "Obligatoria pendiente";
          }

          // ==============================================
          // RENDER PREGUNTA
          // ==============================================

          return (
            <article
              className={`
                  encuesta-seccion
                  respuesta-card
                  ${claseEstado}
                `}
              key={pregunta.id}
            >
              <div
                className="
                    encuesta-seccion-orden
                  "
              >
                {index + 1}
              </div>

              <div>
                <div
                  className="
                      respuesta-estado
                    "
                >
                  {textoEstado}
                </div>

                <h3>{pregunta.texto}</h3>

                <p>
                  <strong>Tipo:</strong> {pregunta.tipo}
                </p>

                <p>
                  <strong>Código:</strong> {pregunta.codigo ?? "Sin código"}
                </p>

                <p>
                  <strong>Obligatoria:</strong>{" "}
                  {pregunta.obligatoria ? "Sí" : "No"}
                </p>

                <div
                  className="
                      respuesta-valor
                    "
                >
                  <span>Respuesta</span>

                  <strong>{valorMostrado}</strong>
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
