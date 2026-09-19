import { useEffect, useState } from "react";

import type {
  CampanaResumen,
  CampanaDetalle as CampanaDetalleType,
} from "../types";

import { obtenerCampana } from "../api/campanas";

import { ParticipacionesCampana } from "./ParticipacionesCampana";

type CampanaDetalleProps = {
  campana: CampanaResumen;
  onVolver: () => void;
};

export function CampanaDetalle({ campana, onVolver }: CampanaDetalleProps) {
  // ======================================================
  // ESTADO
  // ======================================================

  const [detalle, setDetalle] = useState<CampanaDetalleType | null>(null);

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
        const data = await obtenerCampana(campana.id, token);

        setDetalle(data);
      } catch {
        setError("No se pudo cargar la campaña.");
      } finally {
        setCargando(false);
      }
    }

    cargar();
  }, [campana.id]);

  // ======================================================
  // CARGANDO
  // ======================================================

  if (cargando) {
    return (
      <section className="dashboard-section">
        <p>Cargando campaña...</p>
      </section>
    );
  }

  // ======================================================
  // ERROR
  // ======================================================

  if (error || !detalle) {
    return (
      <section className="dashboard-section">
        <p>{error || "No se encontró la campaña."}</p>

        <button type="button" className="secondary-button" onClick={onVolver}>
          ← Volver a campañas
        </button>
      </section>
    );
  }

  // ======================================================
  // ESTADO VISUAL
  // ======================================================

  const estado = detalle.estado.toUpperCase();

  let claseEstado = "campana-badge-neutral";

  let tituloEstado = "Campaña";

  let descripcionEstado = "Estado operativo de la campaña.";

  if (estado === "EN_CURSO") {
    claseEstado = "campana-badge-progreso";

    tituloEstado = "Campaña en curso";

    descripcionEstado =
      "La campaña se encuentra activa y puede registrar nuevas participaciones.";
  } else if (estado === "LISTA_PARA_CAMPO") {
    claseEstado = "campana-badge-lista";

    tituloEstado = "Lista para trabajo de campo";

    descripcionEstado =
      "La campaña está preparada para comenzar la recolección de respuestas.";
  } else if (estado === "PAUSADA") {
    claseEstado = "campana-badge-pausa";

    tituloEstado = "Campaña pausada";

    descripcionEstado = "La recolección está temporalmente detenida.";
  } else if (estado === "CERRADA") {
    claseEstado = "campana-badge-ok";

    tituloEstado = "Campaña cerrada";

    descripcionEstado = "El trabajo de campo de esta campaña finalizó.";
  } else if (estado === "ARCHIVADA") {
    claseEstado = "campana-badge-neutral";

    tituloEstado = "Campaña archivada";

    descripcionEstado =
      "La campaña está archivada y se conserva como registro histórico.";
  }

  // ======================================================
  // FORMATEO
  // ======================================================

  function formatearFecha(valor: string | null, textoVacio: string) {
    if (!valor) {
      return textoVacio;
    }

    return new Date(valor).toLocaleString("es-AR");
  }

  // ======================================================
  // RENDER
  // ======================================================

  return (
    <section className="dashboard-section">
      {/* ==================================================
          CABECERA
         ================================================== */}

      <div className="campana-header">
        <div>
          <p className="dashboard-eyebrow">Trabajo de campo</p>

          <h2>{detalle.nombre}</h2>

          <p className="campana-codigo">{detalle.codigo ?? "Sin código"}</p>

          <p className="campana-subtitulo">{tituloEstado}</p>

          <p className="campana-descripcion-estado">{descripcionEstado}</p>
        </div>

        <div className="campana-header-actions">
          <span
            className={`
              campana-badge
              ${claseEstado}
            `}
          >
            {detalle.estado}
          </span>

          <button type="button" className="secondary-button" onClick={onVolver}>
            ← Volver a campañas
          </button>
        </div>
      </div>

      {/* ==================================================
          RESUMEN OPERATIVO
         ================================================== */}

      <div className="campana-resumen">
        <div className="campana-resumen-card">
          <span>Estado</span>

          <strong>{detalle.estado}</strong>

          <small>situación actual</small>
        </div>

        <div className="campana-resumen-card">
          <span>Canal</span>

          <strong>{detalle.canal}</strong>

          <small>medio de contacto</small>
        </div>

        <div className="campana-resumen-card">
          <span>Campaña activa</span>

          <strong>{detalle.activo ? "Sí" : "No"}</strong>

          <small>registro vigente</small>
        </div>

        <div className="campana-resumen-card">
          <span>Inicio real</span>

          <strong className="campana-fecha-resumen">
            {detalle.fecha_inicio_real
              ? new Date(detalle.fecha_inicio_real).toLocaleDateString("es-AR")
              : "No iniciado"}
          </strong>

          <small>ejecución</small>
        </div>
      </div>

      {/* ==================================================
          OBJETIVO / DESCRIPCIÓN
         ================================================== */}

      <div className="campana-bloque">
        <div className="campana-bloque-header">
          <div>
            <p className="dashboard-eyebrow">Propósito</p>

            <h3>¿De qué se trata esta campaña?</h3>
          </div>
        </div>

        <div className="campana-info-destacada">
          <p>
            {detalle.descripcion ??
              "No hay una descripción registrada para esta campaña."}
          </p>
        </div>
      </div>

      {/* ==================================================
          MENSAJE E INSTRUCCIONES
         ================================================== */}

      <div className="campana-bloque">
        <div className="campana-bloque-header">
          <div>
            <p className="dashboard-eyebrow">Operación</p>

            <h3>Mensaje e instrucciones</h3>
          </div>
        </div>

        <div className="campana-operacion-grid">
          <div className="campana-operacion-card">
            <span>Mensaje de invitación</span>

            <p>{detalle.mensaje_invitacion ?? "No definido"}</p>
          </div>

          <div className="campana-operacion-card">
            <span>Instrucciones de campo</span>

            <p>{detalle.instrucciones_campo ?? "No definidas"}</p>
          </div>
        </div>
      </div>

      {/* ==================================================
          PLANIFICACIÓN Y EJECUCIÓN
         ================================================== */}

      <div className="campana-bloque">
        <div className="campana-bloque-header">
          <div>
            <p className="dashboard-eyebrow">Tiempo</p>

            <h3>Planificación y ejecución</h3>
          </div>
        </div>

        <div className="detail-grid">
          <div>
            <strong>Inicio planificado</strong>

            <p>
              {formatearFecha(detalle.fecha_inicio_planificada, "No definido")}
            </p>
          </div>

          <div>
            <strong>Fin planificado</strong>

            <p>
              {formatearFecha(detalle.fecha_fin_planificada, "No definido")}
            </p>
          </div>

          <div>
            <strong>Inicio real</strong>

            <p>{formatearFecha(detalle.fecha_inicio_real, "No iniciado")}</p>
          </div>

          <div>
            <strong>Fin real</strong>

            <p>{formatearFecha(detalle.fecha_fin_real, "No finalizado")}</p>
          </div>
        </div>
      </div>

      {/* ==================================================
          INFORMACIÓN TÉCNICA
         ================================================== */}

      <div className="campana-bloque campana-tecnico">
        <div className="campana-bloque-header">
          <div>
            <p className="dashboard-eyebrow">Información técnica</p>

            <h3>Identificación</h3>
          </div>
        </div>

        <div className="detail-grid">
          <div>
            <strong>Muestra</strong>

            <p className="technical-value">{detalle.muestra_id}</p>
          </div>

          <div>
            <strong>Encuesta</strong>

            <p className="technical-value">{detalle.encuesta_id}</p>
          </div>
        </div>
      </div>

      {/* ==================================================
          PARTICIPACIONES
         ================================================== */}

      <div className="campana-bloque">
        <ParticipacionesCampana
          campanaId={detalle.id}
          encuestaId={detalle.encuesta_id}
        />
      </div>
    </section>
  );
}
