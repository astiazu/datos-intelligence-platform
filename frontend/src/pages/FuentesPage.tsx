// frontend\src\pages\FuentesPage.tsx
import { useEffect, useState } from "react";

import type {
  Cliente,
  Fuente,
} from "../types";

import {
  crearFuente,
  obtenerFuentesPorCliente,
} from "../api/fuentes";

type FuentesPageProps = {
  cliente: Cliente;
  onAbrirFuente: (fuente: Fuente) => void;
};

export function FuentesPage({
  cliente,
  onAbrirFuente,
}: FuentesPageProps) {
  const [fuentes, setFuentes] = useState<Fuente[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  const [mostrarNuevaFuente, setMostrarNuevaFuente] =
    useState(false);

  const [nombreFuente, setNombreFuente] =
    useState("");

  const [descripcionFuente, setDescripcionFuente] =
    useState("");

  const [tipoFuente, setTipoFuente] =
    useState("RED_SOCIAL");

  const [canalFuente, setCanalFuente] =
    useState("INSTAGRAM");

  const [guardandoFuente, setGuardandoFuente] =
    useState(false);

  const [errorNuevaFuente, setErrorNuevaFuente] =
    useState("");
    
  
  useEffect(() => {
    async function cargarFuentes() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data = await obtenerFuentesPorCliente(
          cliente.id,
          token
        );

        setFuentes(data);
      } catch {
        setError("No se pudieron cargar las fuentes.");
      } finally {
        setCargando(false);
      }
    }

    cargarFuentes();
  }, [cliente.id]);

  async function handleCrearFuente() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorNuevaFuente(
        "No se encontró la sesión."
      );
      return;
    }

    if (!nombreFuente.trim()) {
      setErrorNuevaFuente(
        "Ingresá un nombre para la fuente."
      );
      return;
    }

    setGuardandoFuente(true);
    setErrorNuevaFuente("");

    try {
      const nuevaFuente = await crearFuente(
        {
          cliente_id: cliente.id,
          nombre: nombreFuente.trim(),
          descripcion:
            descripcionFuente.trim() || null,
          tipo: tipoFuente,
          canal: canalFuente,
        },
        token
      );

      setFuentes((actuales) => [
        ...actuales,
        nuevaFuente,
      ]);

      setNombreFuente("");
      setDescripcionFuente("");
      setMostrarNuevaFuente(false);
    } catch {
      setErrorNuevaFuente(
        "No se pudo crear la fuente."
      );
    } finally {
      setGuardandoFuente(false);
    }
  }
  if (cargando) {
    return <p>Cargando fuentes...</p>;
  }

  if (error) {
    return (
      <section className="dashboard-section">
        <h2>Escucha</h2>
        <p>{error}</p>
      </section>
    );
  }

  return (
    <div>
      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">
            Escucha
          </p>

          <h1 className="dashboard-title">
            Fuentes
          </h1>

          <p className="dashboard-user">
            {cliente.nombre}
          </p>
        </div>
      </header>

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Orígenes de información
          </p>

          <h2>Fuentes registradas</h2>

          <p>
            Canales y espacios incorporados al sistema
            de escucha.
          </p>
        </div>
        <div
          style={{
            marginTop: "1rem",
            marginBottom: "1.5rem",
          }}
        >
          {!mostrarNuevaFuente ? (
            <button
              type="button"
              className="primary-button"
              onClick={() => {
                setMostrarNuevaFuente(true);
                setErrorNuevaFuente("");
              }}
            >
              + Nueva fuente
            </button>
          ) : (
            <div
              className="dashboard-card"
              style={{
                display: "grid",
                gap: "12px",
                cursor: "default",
              }}
            >
              <h3 style={{ margin: 0 }}>
                Nueva fuente
              </h3>

              <label>
                <strong>Nombre</strong>
              </label>

              <input
                type="text"
                value={nombreFuente}
                onChange={(event) =>
                  setNombreFuente(event.target.value)
                }
                placeholder="Ej.: Instagram · Martín Miguel Porretti"
                disabled={guardandoFuente}
              />

              <label>
                <strong>Descripción</strong>
              </label>

              <textarea
                value={descripcionFuente}
                onChange={(event) =>
                  setDescripcionFuente(event.target.value)
                }
                placeholder="Descripción opcional de la fuente"
                rows={3}
                disabled={guardandoFuente}
              />

              <label>
                <strong>Tipo</strong>
              </label>

              <select
                value={tipoFuente}
                onChange={(event) =>
                  setTipoFuente(event.target.value)
                }
                disabled={guardandoFuente}
              >
                <option value="RED_SOCIAL">
                  Red social
                </option>
                <option value="MENSAJERIA">
                  Mensajería
                </option>
                <option value="DATOS">
                  Datos
                </option>
                <option value="WEB">
                  Web
                </option>
                <option value="OTRO">
                  Otro
                </option>
              </select>

              <label>
                <strong>Canal</strong>
              </label>

              <select
                value={canalFuente}
                onChange={(event) =>
                  setCanalFuente(event.target.value)
                }
                disabled={guardandoFuente}
              >
                <option value="FACEBOOK">
                  Facebook
                </option>
                <option value="INSTAGRAM">
                  Instagram
                </option>
                <option value="THREADS">
                  Threads
                </option>
                <option value="WHATSAPP">
                  WhatsApp
                </option>
                <option value="TELEGRAM">
                  Telegram
                </option>
                <option value="WEB">
                  Web
                </option>
                <option value="DATOS">
                  Datos
                </option>
                <option value="OTRO">
                  Otro
                </option>
              </select>

              {errorNuevaFuente && (
                <p style={{ margin: 0 }}>
                  {errorNuevaFuente}
                </p>
              )}

              <div
                style={{
                  display: "flex",
                  gap: "10px",
                  flexWrap: "wrap",
                }}
              >
                <button
                  type="button"
                  className="primary-button"
                  onClick={handleCrearFuente}
                  disabled={guardandoFuente}
                >
                  {guardandoFuente
                    ? "Guardando..."
                    : "Crear fuente"}
                </button>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => {
                    setMostrarNuevaFuente(false);
                    setErrorNuevaFuente("");
                  }}
                  disabled={guardandoFuente}
                >
                  Cancelar
                </button>
              </div>
            </div>
          )}
        </div>
        {fuentes.length === 0 ? (
          <p>
            No hay fuentes registradas para este cliente.
          </p>
        ) : (
          <div className="dashboard-cards">
            {fuentes.map((fuente) => (
              <article
                key={fuente.id}
                className="dashboard-card"
                onClick={() => onAbrirFuente(fuente)}
                style={{ cursor: "pointer" }}
              >
                <span className="card-label">
                  {fuente.tipo}
                </span>

                <h3>{fuente.nombre}</h3>

                <p>
                  {fuente.descripcion ??
                    "Sin descripción"}
                </p>

                <p>
                  <strong>Canal:</strong>{" "}
                  {fuente.canal}
                </p>

                <p>
                  <strong>Estado:</strong>{" "}
                  {fuente.activo
                    ? "Activa"
                    : "Inactiva"}
                </p>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}