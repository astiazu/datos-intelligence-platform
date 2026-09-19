// frontend\src\pages\ParticipacionDetalle.tsx
import {
  useEffect,
  useState,
} from "react";

import type {
  ParticipacionResumen,
  ParticipacionDetalle as ParticipacionDetalleType,
} from "../types";

import {
  obtenerParticipacion,
} from "../api/participaciones";

import {
  RespuestasParticipacion,
} from "./RespuestasParticipacion";


type ParticipacionDetalleProps = {
  participacion: ParticipacionResumen;
  encuestaId: string;
  onVolver: () => void;
};


export function ParticipacionDetalle({
  participacion,
  encuestaId,
  onVolver,
}: ParticipacionDetalleProps) {

  // ======================================================
  // ESTADO
  // ======================================================

  const [
    detalle,
    setDetalle,
  ] = useState<ParticipacionDetalleType | null>(
    null
  );

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");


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
          await obtenerParticipacion(
            participacion.id,
            token
          );

        setDetalle(data);

      } catch {

        setError(
          "No se pudo cargar la participación."
        );

      } finally {

        setCargando(false);

      }

    }

    cargar();

  }, [participacion.id]);


  // ======================================================
  // CARGANDO
  // ======================================================

  if (cargando) {
    return (
      <section className="dashboard-section">
        <p>
          Cargando participación...
        </p>
      </section>
    );
  }


  // ======================================================
  // ERROR
  // ======================================================

  if (error || !detalle) {
    return (
      <section className="dashboard-section">

        <p>
          {error ||
            "No se encontró la participación."}
        </p>

        <button
          type="button"
          className="secondary-button"
          onClick={onVolver}
        >
          ← Volver a participaciones
        </button>

      </section>
    );
  }


  // ======================================================
  // ESTADO VISUAL
  // ======================================================

  const estado =
    detalle.estado.toUpperCase();


  let claseEstado =
    "participacion-badge-neutral";


  let tituloEstado =
    "Participación";


  let descripcionEstado =
    "Estado operativo de la participación.";


  if (estado === "INICIADA") {

    claseEstado =
      "participacion-badge-progreso";

    tituloEstado =
      "Participación en curso";

    descripcionEstado =
      "El contacto fue iniciado y el cuestionario todavía puede requerir respuestas.";

  } else if (estado === "COMPLETADA") {

    claseEstado =
      "participacion-badge-ok";

    tituloEstado =
      "Participación completada";

    descripcionEstado =
      "El trabajo de campo de esta participación fue completado.";

  } else if (estado === "INHABILITADA") {

    claseEstado =
      "participacion-badge-neutral";

    tituloEstado =
      "Participación inhabilitada";

    descripcionEstado =
      "El caso fue retirado del trabajo de campo y no requiere completar el cuestionario.";

  } else if (
    estado === "RECHAZADA"
  ) {

    claseEstado =
      "participacion-badge-cerrada";

    tituloEstado =
      "Participación rechazada";

    descripcionEstado =
      "La persona rechazó participar y el caso quedó cerrado.";

  } else if (
    estado === "NO_RESPONDE"
  ) {

    claseEstado =
      "participacion-badge-cerrada";

    tituloEstado =
      "Sin respuesta";

    descripcionEstado =
      "El contacto no respondió y el caso quedó cerrado operativamente.";

  } else if (
    estado === "ABANDONADA"
  ) {

    claseEstado =
      "participacion-badge-cerrada";

    tituloEstado =
      "Participación abandonada";

    descripcionEstado =
      "La participación fue iniciada pero no llegó a completarse.";

  }


  // ======================================================
  // FORMATEO FECHAS
  // ======================================================

  function formatearFecha(
    valor: string | null,
    textoVacio: string
  ) {

    if (!valor) {
      return textoVacio;
    }

    return new Date(
      valor
    ).toLocaleString("es-AR");
  }


  // ======================================================
  // RENDER
  // ======================================================

  return (
    <section className="dashboard-section">


      {/* ==================================================
          CABECERA
         ================================================== */}

      <div className="participacion-header">

        <div>

          <p className="dashboard-eyebrow">
            Trabajo de campo
          </p>

          <h2>
            {tituloEstado}
          </h2>

          <p className="participacion-subtitulo">
            {descripcionEstado}
          </p>

        </div>


        <div className="participacion-header-actions">

          <span
            className={`
              participacion-badge
              ${claseEstado}
            `}
          >
            {detalle.estado}
          </span>

          <button
            type="button"
            className="secondary-button"
            onClick={onVolver}
          >
            ← Volver a participaciones
          </button>

        </div>

      </div>


      {/* ==================================================
          RESUMEN OPERATIVO
         ================================================== */}

      <div className="participacion-resumen">

        <div className="participacion-resumen-card">

          <span>
            Estado
          </span>

          <strong>
            {detalle.estado}
          </strong>

          <small>
            situación actual
          </small>

        </div>


        <div className="participacion-resumen-card">

          <span>
            Intentos de contacto
          </span>

          <strong>
            {detalle.intentos_contacto}
          </strong>

          <small>
            registrados
          </small>

        </div>


        <div className="participacion-resumen-card">

          <span>
            Participación activa
          </span>

          <strong>
            {detalle.activo
              ? "Sí"
              : "No"}
          </strong>

          <small>
            registro vigente
          </small>

        </div>


        <div className="participacion-resumen-card">

          <span>
            Finalización
          </span>

          <strong className="participacion-fecha-resumen">
            {detalle.fecha_finalizacion
              ? new Date(
                  detalle.fecha_finalizacion
                ).toLocaleDateString("es-AR")
              : "Pendiente"}
          </strong>

          <small>
            estado temporal
          </small>

        </div>

      </div>


      {/* ==================================================
          MOTIVO / CONTEXTO
         ================================================== */}

      {detalle.motivo_estado && (

        <div className="participacion-contexto">

          <span>
            Motivo o contexto
          </span>

          <p>
            {detalle.motivo_estado}
          </p>

        </div>

      )}


      {/* ==================================================
          TRAZABILIDAD
         ================================================== */}

      <div className="participacion-bloque">

        <div className="participacion-bloque-header">

          <div>

            <p className="dashboard-eyebrow">
              Seguimiento
            </p>

            <h3>
              Trazabilidad
            </h3>

          </div>

        </div>


        <div className="detail-grid">

          <div>

            <strong>
              Primer contacto
            </strong>

            <p>
              {formatearFecha(
                detalle.fecha_primer_contacto,
                "No registrado"
              )}
            </p>

          </div>


          <div>

            <strong>
              Inicio
            </strong>

            <p>
              {formatearFecha(
                detalle.fecha_inicio,
                "No iniciado"
              )}
            </p>

          </div>


          <div>

            <strong>
              Finalización
            </strong>

            <p>
              {formatearFecha(
                detalle.fecha_finalizacion,
                "No finalizada"
              )}
            </p>

          </div>


          <div>

            <strong>
              Intentos
            </strong>

            <p>
              {detalle.intentos_contacto}
            </p>

          </div>

        </div>

      </div>


      {/* ==================================================
          DATOS TÉCNICOS
         ================================================== */}

      <div className="participacion-bloque participacion-tecnico">

        <div className="participacion-bloque-header">

          <div>

            <p className="dashboard-eyebrow">
              Información técnica
            </p>

            <h3>
              Identificación
            </h3>

          </div>

        </div>


        <div className="detail-grid">

          <div>

            <strong>
              Miembro de muestra
            </strong>

            <p className="technical-value">
              {detalle.muestra_miembro_id}
            </p>

          </div>


          <div>

            <strong>
              Referencia externa
            </strong>

            <p className="technical-value">
              {detalle.referencia_externa ??
                "No definida"}
            </p>

          </div>

        </div>

      </div>


      {/* ==================================================
          RESPUESTAS
         ================================================== */}

      <RespuestasParticipacion
        participacionId={detalle.id}
        encuestaId={encuestaId}
        estadoParticipacion={detalle.estado}
      />


    </section>
  );
}