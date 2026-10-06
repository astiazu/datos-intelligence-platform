// frontend/src/pages/ContextoDetallePage.tsx
import { useEffect, useState } from "react";

import type {
  Cliente,
  Fuente,
  ContextoFuente,
  Ingesta,
} from "../types";

import {
  obtenerIngestasPorContexto,
  importarPdfEnContexto,
  eliminarIngesta,
} from "../api/ingestas";

type ContextoDetallePageProps = {
  cliente: Cliente;
  fuente: Fuente;
  contexto: ContextoFuente;
  onVolver: () => void;
  onAbrirIngesta: (ingesta: Ingesta) => void;
};

export function ContextoDetallePage({
  cliente,
  fuente,
  contexto,
  onVolver,
  onAbrirIngesta,
}: ContextoDetallePageProps) {
  const [ingestas, setIngestas] =
    useState<Ingesta[]>([]);

  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  const [mostrarNuevaCaptura, setMostrarNuevaCaptura] =
  useState(false);

  const [archivoPdf, setArchivoPdf] =
    useState<File | null>(null);

  const [fechaCaptura, setFechaCaptura] =
    useState("");

  const [procesandoCaptura, setProcesandoCaptura] =
    useState(false);

  const [errorCaptura, setErrorCaptura] =
    useState("");

  const [mensajeCaptura, setMensajeCaptura] =
    useState("");

  const [eliminandoIngestaId, setEliminandoIngestaId] =
    useState<string | null>(null);

  async function cargarIngestas() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No se encontró la sesión.");
      setCargando(false);
      return;
    }

    setCargando(true);
    setError("");

    try {
      const data =
        await obtenerIngestasPorContexto(
          contexto.id,
          token
        );

      setIngestas(data);
    } catch {
      setError(
        "No se pudieron cargar las ingestas del contexto."
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    cargarIngestas();
  }, [contexto.id]);

  async function procesarNuevaCaptura(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setErrorCaptura("");
    setMensajeCaptura("");

    if (!archivoPdf) {
      setErrorCaptura(
        "Seleccioná un archivo PDF."
      );
      return;
    }

    if (!fechaCaptura) {
      setErrorCaptura(
        "Indicá la fecha de captura."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorCaptura(
        "No se encontró la sesión."
      );
      return;
    }

    setProcesandoCaptura(true);

    try {
      const fechaIso =
        new Date(fechaCaptura).toISOString();

      await importarPdfEnContexto(
        contexto.id,
        archivoPdf,
        fechaIso,
        token
      );

      setMensajeCaptura(
        "La captura fue procesada correctamente."
      );

      setArchivoPdf(null);
      setFechaCaptura("");

      await cargarIngestas();
    } catch (error) {
      setErrorCaptura(
        error instanceof Error
          ? error.message
          : "No se pudo procesar la captura."
      );
    } finally {
      setProcesandoCaptura(false);
    }
  }
  async function eliminarCaptura(
    ingesta: Ingesta
  ) {
    if ((ingesta.cantidad_registros ?? 0) !== 0) {
      return;
    }

    const confirmar = window.confirm(
      "¿Eliminar esta captura?\n\n" +
        "Se eliminará la ingesta registrada. " +
        "Esta acción no se puede deshacer."
    );

    if (!confirmar) {
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError(
        "No se encontró la sesión."
      );
      return;
    }

    setEliminandoIngestaId(ingesta.id);
    setError("");

    try {
      await eliminarIngesta(
        ingesta.id,
        token
      );

      await cargarIngestas();
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo eliminar la captura."
      );
    } finally {
      setEliminandoIngestaId(null);
    }
  }  
  return (
    <div>
      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">
            Escucha · Contexto
          </p>

          <h1 className="dashboard-title">
            {contexto.titulo ??
              "Contexto sin título"}
          </h1>

          <p className="dashboard-user">
            {fuente.nombre} · {cliente.nombre}
          </p>
        </div>

        <button
          type="button"
          onClick={onVolver}
          className="secondary-button"
        >
          ← Volver a contextos
        </button>
      </header>

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Información del contexto
          </p>

          <h2>{contexto.tipo}</h2>

          <p>
            {contexto.descripcion ??
              "Sin descripción"}
          </p>

          {contexto.url_origen && (
            <p>
              <strong>Origen:</strong>{" "}
              {contexto.url_origen}
            </p>
          )}

          {contexto.fecha_origen && (
            <p>
              <strong>Fecha de origen:</strong>{" "}
              {new Date(
                contexto.fecha_origen
              ).toLocaleString()}
            </p>
          )}

          <p>
            <strong>Estado:</strong>{" "}
            {contexto.activo
              ? "Activo"
              : "Inactivo"}
          </p>
        </div>
      </section>

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Captura y procesamiento
          </p>

          <h2>Ingestas</h2>

          <p>
            Procesamientos realizados sobre este
            contexto de información.
          </p>
          <div style={{ marginTop: "1rem" }}>
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setMostrarNuevaCaptura(
                  !mostrarNuevaCaptura
                );
                setErrorCaptura("");
                setMensajeCaptura("");
              }}
            >
              {mostrarNuevaCaptura
                ? "Cancelar nueva captura"
                : "+ Nueva captura"}
            </button>
          </div>

          {mostrarNuevaCaptura && (
            <form
              onSubmit={procesarNuevaCaptura}
              style={{ marginTop: "1.5rem" }}
            >
              <div className="form-group">
                <label>
                  Origen de la captura
                </label>

                <select
                  value="PDF"
                  disabled
                >
                  <option value="PDF">
                    Archivo PDF
                  </option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="captura-pdf">
                  Archivo PDF
                </label>

                <input
                  id="captura-pdf"
                  type="file"
                  accept="application/pdf,.pdf"
                  disabled={procesandoCaptura}
                  onChange={(event) => {
                    const archivo =
                      event.target.files?.[0] ?? null;

                    setArchivoPdf(archivo);
                    setErrorCaptura("");
                    setMensajeCaptura("");
                  }}
                />

                {archivoPdf && (
                  <p>
                    <strong>Seleccionado:</strong>{" "}
                    {archivoPdf.name}
                  </p>
                )}
              </div>

              <div className="form-group">
                <label htmlFor="fecha-captura">
                  Fecha y hora de captura
                </label>

                <input
                  id="fecha-captura"
                  type="datetime-local"
                  value={fechaCaptura}
                  disabled={procesandoCaptura}
                  onChange={(event) =>
                    setFechaCaptura(
                      event.target.value
                    )
                  }
                />
              </div>

              {errorCaptura && (
                <p>{errorCaptura}</p>
              )}

              {mensajeCaptura && (
                <p>{mensajeCaptura}</p>
              )}

              <button
                type="submit"
                className="primary-button"
                disabled={procesandoCaptura}
              >
                {procesandoCaptura
                  ? "Procesando PDF..."
                  : "Procesar captura"}
              </button>
            </form>
          )}          
        </div>

        {cargando && (
          <p>Cargando ingestas...</p>
        )}

        {!cargando && error && (
          <p>{error}</p>
        )}

        {!cargando &&
          !error &&
          ingestas.length === 0 && (
            <p>
              Este contexto todavía no tiene
              ingestas registradas.
            </p>
          )}

        {!cargando &&
          !error &&
          ingestas.length > 0 && (
            <div className="dashboard-cards">
              {ingestas.map((ingesta) => (
                <article
                  key={ingesta.id}
                  className="dashboard-card"
                  onClick={() =>
                    onAbrirIngesta(ingesta)
                  }
                  style={{ cursor: "pointer" }}
                >
                  <span className="card-label">
                    {ingesta.metodo}
                  </span>

                  <h3>
                    {ingesta.archivo_nombre ??
                      "Ingesta registrada"}
                  </h3>

                  <p>
                    <strong>Estado:</strong>{" "}
                    {ingesta.estado}
                  </p>

                  <p>
                    <strong>Registros:</strong>{" "}
                    {ingesta.cantidad_registros ??
                      0}
                  </p>

                  {ingesta.parser && (
                    <p>
                      <strong>Parser:</strong>{" "}
                      {ingesta.parser}
                      {ingesta.parser_version
                        ? ` · ${ingesta.parser_version}`
                        : ""}
                    </p>
                  )}

                  <p>
                    <strong>
                      Fecha de captura:
                    </strong>{" "}
                    {new Date(
                      ingesta.fecha_captura
                    ).toLocaleString()}
                  </p>
                  {(ingesta.cantidad_registros ?? 0) === 0 && (
                    <button
                      type="button"
                      className="secondary-button"
                      disabled={
                        eliminandoIngestaId === ingesta.id
                      }
                      onClick={(event) => {
                        event.stopPropagation();
                        void eliminarCaptura(ingesta);
                      }}
                      style={{ marginTop: "0.75rem" }}
                    >
                      {eliminandoIngestaId === ingesta.id
                        ? "Eliminando..."
                        : "Eliminar captura"}
                    </button>
                  )}                  
                </article>
              ))}
            </div>
          )}
      </section>
    </div>
  );
}