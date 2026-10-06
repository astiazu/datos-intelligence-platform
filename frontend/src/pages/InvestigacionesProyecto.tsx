// frontend\src\pages\CampanaDetalle.tsx

import {
  useEffect,
  useState,
} from "react";

import type {
  InvestigacionResumen,
  Proyecto,
} from "../types";

import {
  obtenerInvestigacionesPorProyecto,
  crearInvestigacion,
} from "../api/investigaciones";

type InvestigacionesProyectoProps = {
  proyecto: Proyecto;

  onAbrirInvestigacion: (
    investigacion: InvestigacionResumen
  ) => void;
};

export function InvestigacionesProyecto({
  proyecto,
  onAbrirInvestigacion,
}: InvestigacionesProyectoProps) {
  const [
    investigaciones,
    setInvestigaciones,
  ] = useState<
    InvestigacionResumen[]
  >([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    mostrarNuevaInvestigacion,
    setMostrarNuevaInvestigacion,
  ] = useState(false);

  const [nombre, setNombre] =
    useState("");

  const [descripcion, setDescripcion] =
    useState("");

  const [codigo, setCodigo] =
    useState("");

  const [creando, setCreando] =
    useState(false);

  const [
    errorCreacion,
    setErrorCreacion,
  ] = useState("");

  async function cargarInvestigaciones() {
    const token =
      localStorage.getItem(
        "access_token"
      );

    if (!token) {
      setError(
        "No se encontró la sesión."
      );

      setCargando(false);
      return;
    }

    setCargando(true);
    setError("");

    try {
      const data =
        await obtenerInvestigacionesPorProyecto(
          proyecto.id,
          token
        );

      setInvestigaciones(data);
    } catch {
      setError(
        "No se pudieron cargar las investigaciones."
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    cargarInvestigaciones();
  }, [proyecto.id]);

  async function guardarNuevaInvestigacion(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setErrorCreacion("");

    const nombreLimpio =
      nombre.trim();

    if (!nombreLimpio) {
      setErrorCreacion(
        "Ingresá un nombre para la investigación."
      );
      return;
    }

    const token =
      localStorage.getItem(
        "access_token"
      );

    if (!token) {
      setErrorCreacion(
        "No se encontró la sesión."
      );
      return;
    }

    setCreando(true);

    try {
      const nuevaInvestigacion =
        await crearInvestigacion(
          {
            proyecto_id:
              proyecto.id,

            nombre:
              nombreLimpio,

            descripcion:
              descripcion.trim() ||
              null,

            codigo:
              codigo.trim() ||
              null,
          },
          token
        );

      setNombre("");
      setDescripcion("");
      setCodigo("");
      setMostrarNuevaInvestigacion(
        false
      );

      /*
       * El POST devuelve InvestigacionRead,
       * que contiene todos los campos del
       * resumen necesarios para abrirla.
       */
      onAbrirInvestigacion(
        nuevaInvestigacion
      );
    } catch (error) {
      if (error instanceof Error) {
        setErrorCreacion(
          error.message
        );
      } else {
        setErrorCreacion(
          "No se pudo crear la investigación."
        );
      }
    } finally {
      setCreando(false);
    }
  }

  if (cargando) {
    return (
      <p>
        Cargando investigaciones...
      </p>
    );
  }

  if (error) {
    return <p>{error}</p>;
  }

  return (
    <>
      <div>
        <p className="dashboard-eyebrow">
          Investigación
        </p>

        <h2>
          Investigaciones
        </h2>

        <p>
          Definí los estudios que
          forman parte de este proyecto.
        </p>

        <div
          style={{
            marginTop: "1rem",
          }}
        >
          <button
            type="button"
            className="secondary-button"
            onClick={() => {
              setMostrarNuevaInvestigacion(
                !mostrarNuevaInvestigacion
              );

              setErrorCreacion("");
            }}
          >
            {mostrarNuevaInvestigacion
              ? "Cancelar"
              : "+ Nueva investigación"}
          </button>
        </div>

        {mostrarNuevaInvestigacion && (
          <form
            onSubmit={
              guardarNuevaInvestigacion
            }
            style={{
              marginTop: "1.5rem",
            }}
          >
            <div className="form-group">
              <label
                htmlFor="investigacion-nombre"
              >
                Nombre *
              </label>

              <input
                id="investigacion-nombre"
                type="text"
                value={nombre}
                disabled={creando}
                maxLength={200}
                required
                onChange={(event) =>
                  setNombre(
                    event.target.value
                  )
                }
                placeholder="Ej.: Estudio de opinión septiembre 2026"
              />
            </div>

            <div className="form-group">
              <label
                htmlFor="investigacion-descripcion"
              >
                Descripción
              </label>

              <textarea
                id="investigacion-descripcion"
                value={descripcion}
                disabled={creando}
                onChange={(event) =>
                  setDescripcion(
                    event.target.value
                  )
                }
                placeholder="Descripción general del estudio"
              />
            </div>

            <div className="form-group">
              <label
                htmlFor="investigacion-codigo"
              >
                Código
              </label>

              <input
                id="investigacion-codigo"
                type="text"
                value={codigo}
                disabled={creando}
                maxLength={50}
                onChange={(event) =>
                  setCodigo(
                    event.target.value
                  )
                }
                placeholder="Opcional"
              />
            </div>

            <p
              style={{
                fontSize: "13px",
                marginTop: "12px",
              }}
            >
              La investigación se
              creará como borrador.
              El diseño metodológico,
              universo y muestra se
              completarán en los
              siguientes pasos.
            </p>

            {errorCreacion && (
              <p>
                {errorCreacion}
              </p>
            )}

            <button
              type="submit"
              className="primary-button"
              disabled={creando}
            >
              {creando
                ? "Creando investigación..."
                : "Crear investigación"}
            </button>
          </form>
        )}
      </div>

      {investigaciones.length ===
      0 ? (
        <p
          style={{
            marginTop: "24px",
          }}
        >
          Este proyecto todavía no
          tiene investigaciones
          registradas.
        </p>
      ) : (
        <div
          className="dashboard-cards"
          style={{
            marginTop: "24px",
          }}
        >
          {investigaciones.map(
            (investigacion) => (
              <article
                className="dashboard-card"
                key={investigacion.id}
              >
                <h3>
                  {investigacion.nombre}
                </h3>

                {investigacion.codigo && (
                  <p>
                    <strong>
                      Código:
                    </strong>{" "}
                    {
                      investigacion.codigo
                    }
                  </p>
                )}

                <p>
                  <strong>
                    Tipo:
                  </strong>{" "}
                  {investigacion.tipo}
                </p>

                <p>
                  <strong>
                    Metodología:
                  </strong>{" "}
                  {
                    investigacion.metodologia
                  }
                </p>

                <p>
                  <strong>
                    Estado:
                  </strong>{" "}
                  {
                    investigacion.estado
                  }
                </p>

                <p>
                  <strong>
                    Universo:
                  </strong>{" "}
                  {investigacion.universo_estimado ??
                    "No definido"}
                </p>

                <p>
                  <strong>
                    Muestra objetivo:
                  </strong>{" "}
                  {investigacion.tamano_muestra_objetivo ??
                    "No definida"}
                </p>

                <p>
                  <strong>
                    Versión:
                  </strong>{" "}
                  {
                    investigacion.version_diseno
                  }
                </p>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={() =>
                    onAbrirInvestigacion(
                      investigacion
                    )
                  }
                  style={{
                    marginTop: "16px",
                  }}
                >
                  Abrir investigación
                </button>
              </article>
            )
          )}
        </div>
      )}
    </>
  );
}