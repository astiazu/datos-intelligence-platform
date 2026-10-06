// frontend/src/pages/ContextosFuentePage.tsx
import { useEffect, useState } from "react";

import type {
  Cliente,
  Fuente,
  ContextoFuente,
} from "../types";

import {
  obtenerContextosPorFuente,
  crearContexto,
} from "../api/contextos";

type ContextosFuentePageProps = {
  cliente: Cliente;
  fuente: Fuente;
  onVolver: () => void;
  onAbrirContexto: (
    contexto: ContextoFuente
  ) => void;
};

export function ContextosFuentePage({
  cliente,
  fuente,
  onVolver,
  onAbrirContexto,
}: ContextosFuentePageProps) {
  const [contextos, setContextos] =
    useState<ContextoFuente[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  const [
    mostrarNuevoContexto,
    setMostrarNuevoContexto,
  ] = useState(false);

  const [tipo, setTipo] =
    useState("PUBLICACION");

  const [titulo, setTitulo] =
    useState("");

  const [descripcion, setDescripcion] =
    useState("");

  const [urlOrigen, setUrlOrigen] =
    useState("");

  const [fechaOrigen, setFechaOrigen] =
    useState("");

  const [creando, setCreando] =
    useState(false);

  const [errorCreacion, setErrorCreacion] =
    useState("");

  async function cargarContextos() {
    const token =
      localStorage.getItem("access_token");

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
        await obtenerContextosPorFuente(
          fuente.id,
          token
        );

      setContextos(data);
    } catch {
      setError(
        "No se pudieron cargar los contextos de la fuente."
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    cargarContextos();
  }, [fuente.id]);

  async function guardarNuevoContexto(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setErrorCreacion("");

    if (!titulo.trim()) {
      setErrorCreacion(
        "Ingresá un título para el contexto."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorCreacion(
        "No se encontró la sesión."
      );
      return;
    }

    setCreando(true);

    try {
      const nuevoContexto =
        await crearContexto(
          {
            fuente_id: fuente.id,
            tipo,
            titulo: titulo.trim(),

            descripcion:
              descripcion.trim() || null,

            url_origen:
              urlOrigen.trim() || null,

            fecha_origen: fechaOrigen
              ? new Date(
                  fechaOrigen
                ).toISOString()
              : null,
          },
          token
        );

      setTitulo("");
      setDescripcion("");
      setUrlOrigen("");
      setFechaOrigen("");
      setTipo("PUBLICACION");
      setMostrarNuevoContexto(false);

      /*
       * No necesitamos volver a consultar
       * todos los contextos porque vamos
       * directamente al recién creado.
       */
      onAbrirContexto(nuevoContexto);
    } catch {
      setErrorCreacion(
        "No se pudo crear el contexto."
      );
    } finally {
      setCreando(false);
    }
  }

  if (cargando) {
    return (
      <p>
        Cargando contextos...
      </p>
    );
  }

  if (error) {
    return (
      <section className="dashboard-section">
        <h2>Contextos</h2>

        <p>{error}</p>

        <button
          type="button"
          onClick={onVolver}
          className="secondary-button"
        >
          ← Volver a fuentes
        </button>
      </section>
    );
  }

  return (
    <div>
      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">
            Escucha · Contextos
          </p>

          <h1 className="dashboard-title">
            {fuente.nombre}
          </h1>

          <p className="dashboard-user">
            {cliente.nombre}
          </p>
        </div>

        <button
          type="button"
          onClick={onVolver}
          className="secondary-button"
        >
          ← Volver a fuentes
        </button>
      </header>

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Evidencia observada
          </p>

          <h2>
            Contextos registrados
          </h2>

          <p>
            Publicaciones, conversaciones,
            documentos u otros contextos
            capturados desde esta fuente.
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
                setMostrarNuevoContexto(
                  !mostrarNuevoContexto
                );

                setErrorCreacion("");
              }}
            >
              {mostrarNuevoContexto
                ? "Cancelar"
                : "+ Nuevo contexto"}
            </button>
          </div>

          {mostrarNuevoContexto && (
            <form
              onSubmit={
                guardarNuevoContexto
              }
              style={{
                marginTop: "1.5rem",
              }}
            >
              <div className="form-group">
                <label
                  htmlFor="contexto-tipo"
                >
                  Tipo
                </label>

                <select
                  id="contexto-tipo"
                  value={tipo}
                  disabled={creando}
                  onChange={(event) =>
                    setTipo(
                      event.target.value
                    )
                  }
                >
                  <option value="PUBLICACION">
                    Publicación
                  </option>

                  <option value="CONVERSACION">
                    Conversación
                  </option>

                  <option value="DOCUMENTO">
                    Documento
                  </option>

                  <option value="OTRO">
                    Otro
                  </option>
                </select>
              </div>

              <div className="form-group">
                <label
                  htmlFor="contexto-titulo"
                >
                  Título *
                </label>

                <input
                  id="contexto-titulo"
                  type="text"
                  value={titulo}
                  disabled={creando}
                  onChange={(event) =>
                    setTitulo(
                      event.target.value
                    )
                  }
                  placeholder="Ej.: Consulta publicada en Facebook"
                  required
                />
              </div>

              <div className="form-group">
                <label
                  htmlFor="contexto-descripcion"
                >
                  Descripción
                </label>

                <textarea
                  id="contexto-descripcion"
                  value={descripcion}
                  disabled={creando}
                  onChange={(event) =>
                    setDescripcion(
                      event.target.value
                    )
                  }
                  placeholder="¿Qué conversación o publicación estamos observando?"
                />
              </div>

              <div className="form-group">
                <label
                  htmlFor="contexto-url"
                >
                  URL de origen
                </label>

                <input
                  id="contexto-url"
                  type="url"
                  value={urlOrigen}
                  disabled={creando}
                  onChange={(event) =>
                    setUrlOrigen(
                      event.target.value
                    )
                  }
                  placeholder="https://..."
                />
              </div>

              <div className="form-group">
                <label
                  htmlFor="contexto-fecha"
                >
                  Fecha de origen
                </label>

                <input
                  id="contexto-fecha"
                  type="datetime-local"
                  value={fechaOrigen}
                  disabled={creando}
                  onChange={(event) =>
                    setFechaOrigen(
                      event.target.value
                    )
                  }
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
                  ? "Creando contexto..."
                  : "Crear contexto"}
              </button>
            </form>
          )}
        </div>

        {contextos.length === 0 ? (
          <p>
            Esta fuente todavía no tiene
            contextos registrados.
          </p>
        ) : (
          <div className="dashboard-cards">
            {contextos.map(
              (contexto) => (
                <article
                  key={contexto.id}
                  className="dashboard-card"
                  onClick={() =>
                    onAbrirContexto(
                      contexto
                    )
                  }
                  style={{
                    cursor: "pointer",
                  }}
                >
                  <span className="card-label">
                    {contexto.tipo}
                  </span>

                  <h3>
                    {contexto.titulo ??
                      "Contexto sin título"}
                  </h3>

                  <p>
                    {contexto.descripcion ??
                      "Sin descripción"}
                  </p>

                  {contexto.fecha_origen && (
                    <p>
                      <strong>
                        Fecha de origen:
                      </strong>{" "}
                      {new Date(
                        contexto.fecha_origen
                      ).toLocaleString()}
                    </p>
                  )}

                  <p>
                    <strong>
                      Estado:
                    </strong>{" "}
                    {contexto.activo
                      ? "Activo"
                      : "Inactivo"}
                  </p>
                </article>
              )
            )}
          </div>
        )}
      </section>
    </div>
  );
}