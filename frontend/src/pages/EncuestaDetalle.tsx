import {
  useEffect,
  useState,
} from "react";

import type {
  EncuestaResumen,
  EncuestaDetalle as EncuestaDetalleType,
  EncuestaSeccion,
} from "../types";

import {
  obtenerEncuesta,
  obtenerSeccionesEncuesta,
  crearSeccionEncuesta,
  editarSeccionEncuesta,
} from "../api/encuestas";

import {
  CuestionarioEncuesta,
} from "./CuestionarioEncuesta";


// ======================================================
// TIPOS DE PROPS
// ======================================================

type EncuestaDetalleProps = {
  encuesta: EncuestaResumen;
  onVolver: () => void;
};


// ======================================================
// COMPONENTE PRINCIPAL
// ======================================================

export function EncuestaDetalle({
  encuesta,
  onVolver,
}: EncuestaDetalleProps) {

  // ------------------------------------------------------
  // ESTADO: DETALLE DE LA ENCUESTA
  // ------------------------------------------------------

  const [
    detalle,
    setDetalle,
  ] = useState<EncuestaDetalleType | null>(
    null
  );


  // ------------------------------------------------------
  // ESTADO: SECCIONES DEL CUESTIONARIO
  // ------------------------------------------------------

  const [
    secciones,
    setSecciones,
  ] = useState<EncuestaSeccion[]>([]);

// ------------------------------------------------------
// ESTADO: FORMULARIO NUEVA SECCIÓN
// ------------------------------------------------------

  const [
    mostrarFormularioSeccion,
    setMostrarFormularioSeccion,
  ] = useState(false);

// ------------------------------------------------------
// ESTADO: EDICIÓN DE SECCIÓN
// ------------------------------------------------------

  const [
    seccionEditandoId,
    setSeccionEditandoId,
  ] = useState<string | null>(null);

  const [
    tituloEdicionSeccion,
    setTituloEdicionSeccion,
  ] = useState("");

  const [
    descripcionEdicionSeccion,
    setDescripcionEdicionSeccion,
  ] = useState("");  

// ------------------------------------------------------
// ESTADO: GUARDADO DE EDICIÓN DE SECCIÓN
// ------------------------------------------------------

  const [
    guardandoEdicionSeccion,
    setGuardandoEdicionSeccion,
  ] = useState(false);

  const [
    errorEdicionSeccion,
    setErrorEdicionSeccion,
  ] = useState("");
// ------------------------------------------------------
// ESTADO: DATOS DE LA NUEVA SECCIÓN
// ------------------------------------------------------

  const [tituloNuevaSeccion, setTituloNuevaSeccion] =
    useState("");

  const [descripcionNuevaSeccion, setDescripcionNuevaSeccion] =
    useState("");

  const [guardandoSeccion, setGuardandoSeccion] =
    useState(false);

  const [errorSeccion, setErrorSeccion] =
    useState("");

  // ------------------------------------------------------
  // ESTADO: CARGA Y ERRORES
  // ------------------------------------------------------

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");


  // ======================================================
  // CARGA INICIAL
  // Obtiene en paralelo:
  // - detalle de la encuesta
  // - secciones de la encuesta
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
        const [
          detalleEncuesta,
          seccionesEncuesta,
        ] = await Promise.all([
          obtenerEncuesta(
            encuesta.id,
            token
          ),
          obtenerSeccionesEncuesta(
            encuesta.id,
            token
          ),
        ]);

        // Guarda el detalle completo de la encuesta
        setDetalle(detalleEncuesta);

        // Ordena las secciones según el campo "orden"
        setSecciones(
          [...seccionesEncuesta].sort(
            (a, b) => a.orden - b.orden
          )
        );

      } catch {
        setError(
          "No se pudo cargar la encuesta."
        );

      } finally {
        setCargando(false);
      }
    }

    cargar();

  }, [encuesta.id]);

  // ======================================================
// ABRIR / CERRAR EDICIÓN DE SECCIÓN
// ======================================================

function handleEditarSeccion(
  seccion: EncuestaSeccion
) {
  if (seccionEditandoId === seccion.id) {
    setSeccionEditandoId(null);
    return;
  }

  setSeccionEditandoId(seccion.id);
  setTituloEdicionSeccion(seccion.titulo);
  setDescripcionEdicionSeccion(
    seccion.descripcion ?? ""
  );
}
// ======================================================
// GUARDAR EDICIÓN DE SECCIÓN
// ======================================================

  async function handleGuardarEdicionSeccion(
    seccion: EncuestaSeccion
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorEdicionSeccion(
        "No se encontró la sesión."
      );
      return;
    }

    if (!tituloEdicionSeccion.trim()) {
      setErrorEdicionSeccion(
        "El título de la sección es obligatorio."
      );
      return;
    }

    setGuardandoEdicionSeccion(true);
    setErrorEdicionSeccion("");

    try {
      const seccionActualizada =
        await editarSeccionEncuesta(
          detalle!.id,
          seccion.id,
          {
            titulo:
              tituloEdicionSeccion.trim(),

            descripcion:
              descripcionEdicionSeccion.trim() ||
              null,
          },
          token
        );

      // Reemplaza solamente la sección modificada
      // dentro del estado actual.
      setSecciones((actuales) =>
        actuales
          .map((item) =>
            item.id === seccionActualizada.id
              ? seccionActualizada
              : item
          )
          .sort(
            (a, b) => a.orden - b.orden
          )
      );

      setSeccionEditandoId(null);
      setTituloEdicionSeccion("");
      setDescripcionEdicionSeccion("");

    } catch {
      setErrorEdicionSeccion(
        "No se pudo actualizar la sección."
      );

    } finally {
      setGuardandoEdicionSeccion(false);
    }
  }
  // ======================================================
  // CREAR NUEVA SECCIÓN
  // ======================================================

  async function handleCrearSeccion() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorSeccion("No se encontró la sesión.");
      return;
    }

    if (!tituloNuevaSeccion.trim()) {
      setErrorSeccion(
        "El título de la sección es obligatorio."
      );
      return;
    }

    setGuardandoSeccion(true);
    setErrorSeccion("");

    try {
      const nuevaSeccion =
        await crearSeccionEncuesta(
          detalle!.id,
          {
            titulo: tituloNuevaSeccion.trim(),

            descripcion:
              descripcionNuevaSeccion.trim() ||
              null,

            // La nueva sección queda al final.
            orden:
              secciones.length === 0
                ? 1
                : Math.max(
                    ...secciones.map(
                      (seccion) => seccion.orden
                    )
                  ) + 1,
          },
          token
        );

      setSecciones((actuales) =>
        [...actuales, nuevaSeccion].sort(
          (a, b) => a.orden - b.orden
        )
      );

      setTituloNuevaSeccion("");
      setDescripcionNuevaSeccion("");
      setMostrarFormularioSeccion(false);

    } catch {
      setErrorSeccion(
        "No se pudo crear la sección."
      );

    } finally {
      setGuardandoSeccion(false);
    }
  }
  // ======================================================
  // ESTADO DE CARGA
  // ======================================================

  if (cargando) {
    return (
      <section className="dashboard-section">
        <p>Cargando encuesta...</p>
      </section>
    );
  }


  // ======================================================
  // ESTADO DE ERROR
  // ======================================================

  if (error || !detalle) {
    return (
      <section className="dashboard-section">
        <p>
          {error ||
            "No se encontró la encuesta."}
        </p>

        <button
          type="button"
          className="secondary-button"
          onClick={onVolver}
        >
          ← Volver a encuestas
        </button>
      </section>
    );
  }


  // ======================================================
  // RENDER PRINCIPAL
  // ======================================================

  return (
    <div>

      {/* ==================================================
          SECCIÓN 1
          INFORMACIÓN GENERAL DE LA ENCUESTA
         ================================================== */}

      <section className="dashboard-section">

        {/* Encabezado de la encuesta */}

        <div className="encuesta-detail-header">
          <div>
            <p className="dashboard-eyebrow">
              Instrumento de investigación
            </p>

            <h2>{detalle.nombre}</h2>

            <p>
              Versión {detalle.version}
            </p>
          </div>

          <button
            type="button"
            className="secondary-button"
            onClick={onVolver}
          >
            ← Volver a encuestas
          </button>
        </div>


        {/* Datos de estado y versión */}

        <div className="detail-grid">
          <div>
            <strong>Estado</strong>
            <p>{detalle.estado}</p>
          </div>

          <div>
            <strong>Versión</strong>
            <p>{detalle.version}</p>
          </div>

          <div>
            <strong>Activa</strong>

            <p>
              {detalle.activo
                ? "Sí"
                : "No"}
            </p>
          </div>

          <div>
            <strong>Congelada</strong>

            <p>
              {detalle.congelada_en
                ? new Date(
                    detalle.congelada_en
                  ).toLocaleString("es-AR")
                : "No"}
            </p>
          </div>
        </div>


        {/* Separador visual */}

        <hr className="detail-divider" />


        {/* Contenido público / metodológico */}

        <h3>Título público</h3>

        <p>
          {detalle.titulo_publico ??
            "No definido"}
        </p>

        <h3>Descripción</h3>

        <p>
          {detalle.descripcion ??
            "No definida"}
        </p>

        <h3>Introducción</h3>

        <p>
          {detalle.introduccion ??
            "No definida"}
        </p>

        <h3>Consentimiento</h3>

        <p>
          {detalle.texto_consentimiento ??
            "No definido"}
        </p>

        <h3>Mensaje final</h3>

        <p>
          {detalle.mensaje_final ??
            "No definido"}
        </p>
      </section>


      {/* ==================================================
          SECCIÓN 2
          ESTRUCTURA DE SECCIONES DEL CUESTIONARIO
         ================================================== */}

      <section
        className="dashboard-section"
        style={{ marginTop: "20px" }}
      >
        <h2>
          Secciones del cuestionario
        </h2>

        {/* INICIO BOTON FORMULARIO */}
          {detalle.estado === "BORRADOR" &&
            !detalle.congelada_en && (
              <button
                type="button"
                className="secondary-button"
                onClick={() =>
                  setMostrarFormularioSeccion(
                    (valorActual) => !valorActual
                  )
                }
              >
                {mostrarFormularioSeccion
                  ? "Cancelar"
                  : "+ Agregar sección"}
              </button>
            )}         
            {mostrarFormularioSeccion && (
              <div
                className="detail-card"
                style={{ marginTop: "16px" }}
              >
                <h3>Nueva sección</h3>

                <label>
                  Título
                  <input
                    type="text"
                    value={tituloNuevaSeccion}
                    onChange={(event) =>
                      setTituloNuevaSeccion(
                        event.target.value
                      )
                    }
                    placeholder="Ej. Evaluación general"
                    disabled={guardandoSeccion}
                  />
                </label>

                <label>
                  Descripción
                  <textarea
                    value={descripcionNuevaSeccion}
                    onChange={(event) =>
                      setDescripcionNuevaSeccion(
                        event.target.value
                      )
                    }
                    placeholder="Descripción opcional"
                    disabled={guardandoSeccion}
                  />
                </label>

                {errorSeccion && (
                  <p>{errorSeccion}</p>
                )}

                <button
                  type="button"
                  className="primary-button"
                  onClick={handleCrearSeccion}
                  disabled={guardandoSeccion}
                >
                  {guardandoSeccion
                    ? "Guardando..."
                    : "Crear sección"}
                </button>
              </div>
            )}
          {/* FIN BOTON FORMULARIO */}
        {secciones.length === 0 ? (
          <p>
            Esta versión todavía no tiene
            secciones registradas.
          </p>
        ) : (
          <div className="encuesta-secciones">

            {secciones.map(
              (seccion) => (
                <article
                  className="encuesta-seccion"
                  key={seccion.id}
                >

                  {/* Número / orden de sección */}

                  <div className="encuesta-seccion-orden">
                    {seccion.orden}
                  </div>


                  {/* Datos de la sección */}

                  <div>
                    <h3>
                      {seccion.titulo}
                    </h3>

                    <p>
                      {seccion.descripcion ??
                        "Sin descripción"}
                    </p>

                    <small>
                      {seccion.activo
                        ? "Activa"
                        : "Inactiva"}
                    </small>
                    {detalle.estado === "BORRADOR" &&
                      !detalle.congelada_en && (
                        <div>
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={() =>
                              handleEditarSeccion(seccion)
                            }
                          >
                            {seccionEditandoId === seccion.id
                              ? "Cancelar"
                              : "Editar"}
                          </button>

                          <button
                            type="button"
                            className="secondary-button"
                            onClick={async () => {
                              const token =
                                localStorage.getItem(
                                  "access_token"
                                );

                              if (!token) {
                                setErrorEdicionSeccion(
                                  "No se encontró la sesión."
                                );
                                return;
                              }

                              try {
                                const seccionActualizada =
                                  await editarSeccionEncuesta(
                                    detalle.id,
                                    seccion.id,
                                    {
                                      activo: !seccion.activo,
                                    },
                                    token
                                  );

                                setSecciones((actuales) =>
                                  actuales
                                    .map((item) =>
                                      item.id ===
                                      seccionActualizada.id
                                        ? seccionActualizada
                                        : item
                                    )
                                    .sort(
                                      (a, b) =>
                                        a.orden - b.orden
                                    )
                                );

                              } catch {
                                setErrorEdicionSeccion(
                                  "No se pudo cambiar el estado de la sección."
                                );
                              }
                            }}
                          >
                            {seccion.activo
                              ? "Desactivar"
                              : "Activar"}
                          </button>
                        </div>
                      )}
                      {seccionEditandoId === seccion.id && (
                        <div
                          className="detail-card"
                          style={{ marginTop: "12px" }}
                        >
                          <label>
                            Título
                            <input
                              type="text"
                              value={tituloEdicionSeccion}
                              onChange={(event) =>
                                setTituloEdicionSeccion(
                                  event.target.value
                                )
                              }
                            />
                          </label>

                          <label>
                            Descripción
                            <textarea
                              value={descripcionEdicionSeccion}
                              onChange={(event) =>
                                setDescripcionEdicionSeccion(
                                  event.target.value
                                )
                              }
                            />
                          </label>

                          {errorEdicionSeccion && (
                            <p>{errorEdicionSeccion}</p>
                          )}

                          <button
                            type="button"
                            className="primary-button"
                            onClick={() =>
                              handleGuardarEdicionSeccion(seccion)
                            }
                            disabled={guardandoEdicionSeccion}
                          >
                            {guardandoEdicionSeccion
                              ? "Guardando..."
                              : "Guardar cambios"}
                          </button>
                        </div>
                      )}                                          
                  </div>
                </article>
              )
            )}

          </div>
        )}
      </section>


      {/* ==================================================
          SECCIÓN 3
          CUESTIONARIO COMPLETO
          Preguntas + opciones agrupadas por sección
         ================================================== */}

      <section
        className="dashboard-section"
        style={{ marginTop: "20px" }}
      >
        <h2>Cuestionario</h2>

        <p>
          Estructura completa del instrumento
          de investigación.
        </p>

        <CuestionarioEncuesta
          encuestaId={detalle.id}
          secciones={secciones}
          editable={
            detalle.estado === "BORRADOR" &&
            !detalle.congelada_en
          }
        />
      </section>

    </div>
  );
}