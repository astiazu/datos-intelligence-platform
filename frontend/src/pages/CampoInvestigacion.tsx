// frontend/src/pages/CampoInvestigacion.tsx

import {
  useEffect,
  useState,
} from "react";

import type {
  CampanaResumen,
} from "../types";

import {
  obtenerCampanasPorInvestigacion,
} from "../api/campanas";

import {
  CampanaDetalle,
} from "./CampanaDetalle";


type CampoInvestigacionProps = {
  investigacionId: string;
};


export function CampoInvestigacion({
  investigacionId,
}: CampoInvestigacionProps) {

  const [
    campanas,
    setCampanas,
  ] = useState<CampanaResumen[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    campanaSeleccionada,
    setCampanaSeleccionada,
  ] = useState<CampanaResumen | null>(
    null
  );


  // ======================================================
  // CARGA
  // ======================================================

  useEffect(() => {

    async function cargarCampanas() {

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
          await obtenerCampanasPorInvestigacion(
            investigacionId,
            token
          );

        setCampanas(data);

      } catch {

        setError(
          "No se pudieron cargar las campañas."
        );

      } finally {

        setCargando(false);

      }

    }

    cargarCampanas();

  }, [investigacionId]);


  // ======================================================
  // CARGANDO
  // ======================================================

  if (cargando) {
    return (
      <p>
        Cargando trabajo de campo...
      </p>
    );
  }


  // ======================================================
  // ERROR
  // ======================================================

  if (error) {
    return (
      <p>
        {error}
      </p>
    );
  }


  // ======================================================
  // SIN CAMPAÑAS
  // ======================================================

  if (campanas.length === 0) {
    return (
      <section className="dashboard-section">

        <p className="dashboard-eyebrow">
          Campañas
        </p>

        <h2>
          Todavía no hay trabajo de campo
        </h2>

        <p>
          Esta investigación no tiene
          campañas registradas.
        </p>

      </section>
    );
  }


  // ======================================================
  // CAMPAÑA SELECCIONADA
  // ======================================================

  if (campanaSeleccionada) {
    return (
      <CampanaDetalle
        campana={campanaSeleccionada}
        onVolver={() =>
          setCampanaSeleccionada(null)
        }
      />
    );
  }


  // ======================================================
  // HELPERS
  // ======================================================

  function obtenerClaseEstado(
    estado: string
  ) {

    const valor =
      estado.toUpperCase();

    if (valor === "EN_CURSO") {
      return "campo-estado-en-curso";
    }

    if (
      valor === "LISTA_PARA_CAMPO"
    ) {
      return "campo-estado-lista";
    }

    if (valor === "PAUSADA") {
      return "campo-estado-pausada";
    }

    if (valor === "CERRADA") {
      return "campo-estado-cerrada";
    }

    if (valor === "ARCHIVADA") {
      return "campo-estado-archivada";
    }

    return "campo-estado-neutral";

  }


  function obtenerTextoEstado(
    estado: string
  ) {

    const valor =
      estado.toUpperCase();

    if (valor === "EN_CURSO") {
      return "En curso";
    }

    if (
      valor === "LISTA_PARA_CAMPO"
    ) {
      return "Lista para campo";
    }

    if (valor === "PAUSADA") {
      return "Pausada";
    }

    if (valor === "CERRADA") {
      return "Cerrada";
    }

    if (valor === "ARCHIVADA") {
      return "Archivada";
    }

    return estado
      .replaceAll("_", " ");

  }


  function formatearFecha(
    fecha: string | null
  ) {

    if (!fecha) {
      return "No definida";
    }

    return new Date(
      fecha
    ).toLocaleDateString("es-AR");

  }


  // ======================================================
  // RENDER
  // ======================================================

  return (
    <section className="dashboard-section campo-panel">


      {/* ==================================================
          CABECERA
         ================================================== */}

      <div className="campo-listado-header">

        <div>

          <p className="dashboard-eyebrow">
            Campañas
          </p>

          <h2>
            Trabajo de campo
          </h2>

          <p>
            Ejecuciones asociadas a esta
            investigación.
          </p>

        </div>


        <div className="campo-total">

          <strong>
            {campanas.length}
          </strong>

          <span>
            {campanas.length === 1
              ? "campaña"
              : "campañas"}
          </span>

        </div>

      </div>


      {/* ==================================================
          EXPLICACIÓN
         ================================================== */}

      <div className="campo-ayuda">

        <div className="campo-ayuda-icono">
          i
        </div>

        <p>
          Cada campaña representa una
          ejecución del trabajo de campo.
          Abrila para consultar su estado,
          participaciones y respuestas.
        </p>

      </div>


      {/* ==================================================
          CAMPAÑAS
         ================================================== */}

      <div className="campo-campanas-grid">

        {campanas.map(
          (campana) => {

            const claseEstado =
              obtenerClaseEstado(
                campana.estado
              );

            const textoEstado =
              obtenerTextoEstado(
                campana.estado
              );


            return (

              <article
                className="campo-campana-card"
                key={campana.id}
              >


                {/* ESTADO */}

                <div className="campo-campana-top">

                  <span
                    className={`
                      campo-estado-badge
                      ${claseEstado}
                    `}
                  >
                    {textoEstado}
                  </span>


                  <span className="campo-canal">
                    {campana.canal}
                  </span>

                </div>


                {/* IDENTIDAD */}

                <div className="campo-campana-identidad">

                  <h3>
                    {campana.nombre}
                  </h3>

                  <span className="campo-codigo">
                    {campana.codigo ??
                      "Sin código"}
                  </span>

                </div>


                {/* FECHAS */}

                <div className="campo-campana-fechas">

                  <div>

                    <span>
                      Inicio previsto
                    </span>

                    <strong>
                      {formatearFecha(
                        campana.fecha_inicio_planificada
                      )}
                    </strong>

                  </div>


                  <div>

                    <span>
                      Fin previsto
                    </span>

                    <strong>
                      {formatearFecha(
                        campana.fecha_fin_planificada
                      )}
                    </strong>

                  </div>

                </div>


                {/* ESTADO DEL REGISTRO */}

                <div className="campo-campana-vigencia">

                  <span
                    className={
                      campana.activo
                        ? "campo-vigencia-activa"
                        : "campo-vigencia-inactiva"
                    }
                  />

                  {campana.activo
                    ? "Registro activo"
                    : "Registro inactivo"}

                </div>


                {/* ACCIÓN */}

                <button
                  type="button"
                  className="campo-abrir-button"
                  onClick={() =>
                    setCampanaSeleccionada(
                      campana
                    )
                  }
                >
                  Ver campaña
                  <span>→</span>
                </button>


              </article>

            );

          }
        )}

      </div>

    </section>
  );
}