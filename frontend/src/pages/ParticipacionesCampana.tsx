// frontend/src/pages/ParticipacionesCampana.tsx

import {
  useEffect,
  useState,
} from "react";

import type {
  ParticipacionResumen,
} from "../types";

import {
  obtenerParticipacionesPorCampana,
} from "../api/participaciones";

import {
  ParticipacionDetalle,
} from "./ParticipacionDetalle";


type ParticipacionesCampanaProps = {
  campanaId: string;
  encuestaId: string;
};


export function ParticipacionesCampana({
  campanaId,
  encuestaId,
}: ParticipacionesCampanaProps) {

  // ======================================================
  // ESTADO
  // ======================================================

  const [
    participaciones,
    setParticipaciones,
  ] = useState<ParticipacionResumen[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    participacionSeleccionada,
    setParticipacionSeleccionada,
  ] = useState<ParticipacionResumen | null>(
    null
  );


  // ======================================================
  // CARGA
  // ======================================================

  useEffect(() => {

    async function cargar() {

      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError(
          "No se encontró la sesión."
        );
        setCargando(false);
        return;
      }

      try {

        const data =
          await obtenerParticipacionesPorCampana(
            campanaId,
            token
          );

        setParticipaciones(data);

      } catch {

        setError(
          "No se pudieron cargar las participaciones."
        );

      } finally {

        setCargando(false);

      }

    }

    cargar();

  }, [campanaId]);


  // ======================================================
  // RESUMEN POR ESTADO
  // ======================================================

  const resumenEstados =
    participaciones.reduce<
      Record<string, number>
    >(
      (
        acumulador,
        participacion
      ) => {

        const estado =
          participacion.estado.toUpperCase();

        acumulador[estado] =
          (acumulador[estado] ?? 0) + 1;

        return acumulador;

      },
      {}
    );


  // ======================================================
  // HELPERS
  // ======================================================

  function textoEstado(
    estado: string
  ) {

    const valor =
      estado.toUpperCase();

    if (valor === "COMPLETADA") {
      return "Completada";
    }

    if (valor === "INICIADA") {
      return "En curso";
    }

    if (valor === "CONTACTADA") {
      return "Contactada";
    }

    if (valor === "PENDIENTE") {
      return "Pendiente";
    }

    if (valor === "RECHAZADA") {
      return "Rechazada";
    }

    if (valor === "NO_RESPONDE") {
      return "No responde";
    }

    if (valor === "ABANDONADA") {
      return "Abandonada";
    }

    if (valor === "INHABILITADA") {
      return "Inhabilitada";
    }

    return valor.replaceAll(
      "_",
      " "
    );

  }


  function claseEstado(
    estado: string
  ) {

    const valor =
      estado.toUpperCase();

    if (valor === "COMPLETADA") {
      return "participaciones-estado-ok";
    }

    if (
      valor === "INICIADA" ||
      valor === "CONTACTADA"
    ) {
      return "participaciones-estado-progreso";
    }

    if (valor === "PENDIENTE") {
      return "participaciones-estado-pendiente";
    }

    if (
      valor === "RECHAZADA" ||
      valor === "NO_RESPONDE" ||
      valor === "ABANDONADA"
    ) {
      return "participaciones-estado-cierre";
    }

    if (valor === "INHABILITADA") {
      return "participaciones-estado-neutral";
    }

    return "participaciones-estado-neutral";

  }


  function formatearFecha(
    fecha: string | null
  ) {

    if (!fecha) {
      return null;
    }

    return new Date(
      fecha
    ).toLocaleString("es-AR");

  }


  function obtenerSituacion(
    participacion: ParticipacionResumen
  ) {

    const estado =
      participacion.estado.toUpperCase();

    if (
      estado === "COMPLETADA" &&
      participacion.fecha_finalizacion
    ) {
      return {
        etiqueta: "Finalizada",
        valor: formatearFecha(
          participacion.fecha_finalizacion
        ),
      };
    }

    if (
      estado === "INHABILITADA" &&
      participacion.fecha_finalizacion
    ) {
      return {
        etiqueta: "Cierre",
        valor: formatearFecha(
          participacion.fecha_finalizacion
        ),
      };
    }

    if (
      participacion.fecha_inicio
    ) {
      return {
        etiqueta: "Inicio",
        valor: formatearFecha(
          participacion.fecha_inicio
        ),
      };
    }

    if (
      participacion.fecha_primer_contacto
    ) {
      return {
        etiqueta: "Primer contacto",
        valor: formatearFecha(
          participacion.fecha_primer_contacto
        ),
      };
    }

    return {
      etiqueta: "Actividad",
      valor: "Sin actividad registrada",
    };

  }


  // ======================================================
  // ESTADOS DE PANTALLA
  // ======================================================

  if (cargando) {
    return (
      <p>
        Cargando participaciones...
      </p>
    );
  }


  if (error) {
    return (
      <p>
        {error}
      </p>
    );
  }


  if (participacionSeleccionada) {
    return (
      <ParticipacionDetalle
        participacion={
          participacionSeleccionada
        }
        encuestaId={encuestaId}
        onVolver={() =>
          setParticipacionSeleccionada(
            null
          )
        }
      />
    );
  }


  // ======================================================
  // RENDER
  // ======================================================

  return (

    <section className="participaciones-panel">


      {/* ==================================================
          CABECERA
         ================================================== */}

      <div className="participaciones-header">

        <div>

          <p className="dashboard-eyebrow">
            Trabajo de campo
          </p>

          <h2>
            Participaciones
          </h2>

          <p>
            Situación de los casos incluidos
            en esta campaña.
          </p>

        </div>


        <div className="participaciones-total">

          <strong>
            {participaciones.length}
          </strong>

          <span>
            {participaciones.length === 1
              ? "participación"
              : "participaciones"}
          </span>

        </div>

      </div>


      {participaciones.length === 0 ? (

        <div className="participaciones-vacio">

          <strong>
            Sin participaciones
          </strong>

          <p>
            Esta campaña todavía no tiene
            casos registrados para trabajo
            de campo.
          </p>

        </div>

      ) : (

        <>


          {/* ==============================================
              RESUMEN DE CAMPO
             ============================================== */}

          <div className="participaciones-resumen">

            {Object.entries(
              resumenEstados
            ).map(
              ([estado, cantidad]) => {

                const porcentaje =
                  participaciones.length > 0
                    ? Math.round(
                        (
                          cantidad /
                          participaciones.length
                        ) * 100
                      )
                    : 0;

                return (

                  <article
                    className={`
                      participaciones-resumen-card
                      ${claseEstado(estado)}
                    `}
                    key={estado}
                  >

                    <span>
                      {textoEstado(estado)}
                    </span>

                    <div className="participaciones-resumen-dato">

                      <strong>
                        {cantidad}
                      </strong>

                      <small>
                        {porcentaje}%
                      </small>

                    </div>

                  </article>

                );

              }
            )}

          </div>


          {/* ==============================================
              DISTRIBUCIÓN
             ============================================== */}

          <div className="participaciones-distribucion">

            <div className="participaciones-distribucion-header">

              <strong>
                Distribución de estados
              </strong>

              <span>
                {participaciones.length} casos
              </span>

            </div>


            <div className="participaciones-barra">

              {Object.entries(
                resumenEstados
              ).map(
                ([estado, cantidad]) => {

                  const porcentaje =
                    (
                      cantidad /
                      participaciones.length
                    ) * 100;

                  return (

                    <div
                      key={estado}
                      className={`
                        participaciones-barra-segmento
                        ${claseEstado(estado)}
                      `}
                      style={{
                        width: `${porcentaje}%`,
                      }}
                      title={`${textoEstado(
                        estado
                      )}: ${cantidad}`}
                    />

                  );

                }
              )}

            </div>

          </div>


          {/* ==============================================
              CASOS
             ============================================== */}

          <div className="participaciones-casos-header">

            <div>

              <p className="dashboard-eyebrow">
                Casos
              </p>

              <h3>
                Detalle de participaciones
              </h3>

            </div>

          </div>


          <div className="participaciones-lista">

            {participaciones.map(
              (
                participacion,
                index
              ) => {

                const situacion =
                  obtenerSituacion(
                    participacion
                  );

                return (

                  <article
                    className="participacion-fila"
                    key={participacion.id}
                  >


                    {/* NÚMERO */}

                    <div className="participacion-fila-numero">
                      {index + 1}
                    </div>


                    {/* ESTADO */}

                    <div className="participacion-fila-estado">

                      <span
                        className={`
                          participacion-estado-badge
                          ${claseEstado(
                            participacion.estado
                          )}
                        `}
                      >
                        {textoEstado(
                          participacion.estado
                        )}
                      </span>

                    </div>


                    {/* CONTACTO */}

                    <div className="participacion-fila-dato">

                      <span>
                        Intentos
                      </span>

                      <strong>
                        {
                          participacion.intentos_contacto
                        }
                      </strong>

                    </div>


                    {/* SITUACIÓN */}

                    <div className="participacion-fila-situacion">

                      <span>
                        {situacion.etiqueta}
                      </span>

                      <strong>
                        {situacion.valor}
                      </strong>

                    </div>


                    {/* TÉCNICO */}

                    <div className="participacion-fila-id">

                      <span>
                        Caso de muestra
                      </span>

                      <small>
                        {
                          participacion.muestra_miembro_id
                        }
                      </small>

                    </div>


                    {/* ACCIÓN */}

                    <button
                      type="button"
                      className="participacion-abrir-button"
                      onClick={() =>
                        setParticipacionSeleccionada(
                          participacion
                        )
                      }
                    >
                      Ver detalle
                      <span>
                        →
                      </span>
                    </button>


                  </article>

                );

              }
            )}

          </div>

        </>

      )}

    </section>

  );
}