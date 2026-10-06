// frontend\src\pages\ProyectosPage.tsx

import { useEffect, useState } from "react";

import type {
  Cliente,
  Proyecto,
} from "../types";

import {
  obtenerProyectosPorCliente,
  crearProyecto,
} from "../api/proyectos";

type ProyectosPageProps = {
  cliente: Cliente;
  onAbrirProyecto: (
    proyecto: Proyecto
  ) => void;
};

export function ProyectosPage({
  cliente,
  onAbrirProyecto,
}: ProyectosPageProps) {
  const [proyectos, setProyectos] =
    useState<Proyecto[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    mostrarNuevoProyecto,
    setMostrarNuevoProyecto,
  ] = useState(false);

  const [nombre, setNombre] =
    useState("");

  const [descripcion, setDescripcion] =
    useState("");

  const [creando, setCreando] =
    useState(false);

  const [
    errorCreacion,
    setErrorCreacion,
  ] = useState("");

  async function cargarProyectos() {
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
        await obtenerProyectosPorCliente(
          cliente.id,
          token
        );

      setProyectos(data);
    } catch {
      setError(
        "No se pudieron cargar los proyectos."
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    cargarProyectos();
  }, [cliente.id]);

  async function guardarNuevoProyecto(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setErrorCreacion("");

    const nombreLimpio =
      nombre.trim();

    if (nombreLimpio.length < 2) {
      setErrorCreacion(
        "El nombre del proyecto debe tener al menos 2 caracteres."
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
      const nuevoProyecto =
        await crearProyecto(
          {
            cliente_id: cliente.id,
            nombre: nombreLimpio,
            descripcion:
              descripcion.trim() ||
              null,
          },
          token
        );

      setNombre("");
      setDescripcion("");
      setMostrarNuevoProyecto(false);

      /*
       * No recargamos la lista porque
       * entramos directamente al proyecto
       * recién creado.
       */
      onAbrirProyecto(
        nuevoProyecto
      );
    } catch (error) {
      if (error instanceof Error) {
        setErrorCreacion(
          error.message
        );
      } else {
        setErrorCreacion(
          "No se pudo crear el proyecto."
        );
      }
    } finally {
      setCreando(false);
    }
  }

  return (
    <div>
      <header className="dashboard-header">
        <p className="dashboard-eyebrow">
          Gestión
        </p>

        <h1 className="dashboard-title">
          Proyectos
        </h1>

        <p className="dashboard-user">
          {cliente.nombre}
        </p>
      </header>

      {!cargando && !error && (
        <section className="dashboard-section">
          <div>
            <p className="dashboard-eyebrow">
              Gestión de proyectos
            </p>

            <h2>
              Proyectos del cliente
            </h2>

            <p>
              Creá un proyecto para
              organizar el trabajo de
              encuesta, escucha y análisis.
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
                  setMostrarNuevoProyecto(
                    !mostrarNuevoProyecto
                  );

                  setErrorCreacion("");
                }}
              >
                {mostrarNuevoProyecto
                  ? "Cancelar"
                  : "+ Nuevo proyecto"}
              </button>
            </div>

            {mostrarNuevoProyecto && (
              <form
                onSubmit={
                  guardarNuevoProyecto
                }
                style={{
                  marginTop: "1.5rem",
                }}
              >
                <div className="form-group">
                  <label
                    htmlFor="proyecto-nombre"
                  >
                    Nombre *
                  </label>

                  <input
                    id="proyecto-nombre"
                    type="text"
                    value={nombre}
                    disabled={creando}
                    minLength={2}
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
                    htmlFor="proyecto-descripcion"
                  >
                    Descripción
                  </label>

                  <textarea
                    id="proyecto-descripcion"
                    value={descripcion}
                    disabled={creando}
                    maxLength={500}
                    onChange={(event) =>
                      setDescripcion(
                        event.target.value
                      )
                    }
                    placeholder="Objetivo general del proyecto"
                  />
                </div>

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
                    ? "Creando proyecto..."
                    : "Crear proyecto"}
                </button>
              </form>
            )}
          </div>
        </section>
      )}

      {cargando && (
        <p>
          Cargando proyectos...
        </p>
      )}

      {error && (
        <p>{error}</p>
      )}

      {!cargando &&
        !error &&
        proyectos.length === 0 && (
          <section className="dashboard-section">
            <h2>
              Sin proyectos
            </h2>

            <p>
              Este cliente todavía no
              tiene proyectos registrados.
              Creá el primero para comenzar.
            </p>
          </section>
        )}

      {!cargando &&
        !error &&
        proyectos.length > 0 && (
          <div className="dashboard-cards">
            {proyectos.map(
              (proyecto) => (
                <article
                  className="dashboard-card"
                  key={proyecto.id}
                >
                  <h3>
                    {proyecto.nombre}
                  </h3>

                  <p>
                    {proyecto.descripcion ||
                      "Sin descripción"}
                  </p>

                  <p
                    style={{
                      marginTop: "16px",
                      fontSize: "12px",
                    }}
                  >
                    Creado:{" "}
                    {new Date(
                      proyecto.creado_en
                    ).toLocaleDateString(
                      "es-AR"
                    )}
                  </p>

                  <button
                    type="button"
                    onClick={() =>
                      onAbrirProyecto(
                        proyecto
                      )
                    }
                    className="secondary-button"
                    style={{
                      marginTop: "18px",
                    }}
                  >
                    Abrir proyecto
                  </button>
                </article>
              )
            )}
          </div>
        )}
    </div>
  );
}