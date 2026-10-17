// frontend\src\pages\ObservacionesDigitalesProyecto.tsx

import { useEffect, useState } from "react";

import type { Proyecto } from "../types";

import {
  crearObservacionDigital,
  obtenerObservacionesPorProyecto,
  type ObservacionDigital,
} from "../api/observacionesDigitales";


type ObservacionesDigitalesProyectoProps = {
  proyecto: Proyecto;
  onAbrirObservacion: (
    observacion: ObservacionDigital
  ) => void;
};


export function ObservacionesDigitalesProyecto({
  proyecto,
  onAbrirObservacion,
}: ObservacionesDigitalesProyectoProps) {
  const [observaciones, setObservaciones] =
    useState<ObservacionDigital[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [mostrarFormulario, setMostrarFormulario] =
    useState(false);

  const [nombre, setNombre] =
    useState("");

  const [descripcion, setDescripcion] =
    useState("");

  const [marcoObservacion, setMarcoObservacion] =
    useState("");

  const [creando, setCreando] =
    useState(false);


  useEffect(() => {
    void cargarObservaciones();
  }, [proyecto.id]);


  async function cargarObservaciones() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      setCargando(false);
      return;
    }

    setCargando(true);
    setError(null);

    try {
      const data =
        await obtenerObservacionesPorProyecto(
          proyecto.id,
          token
        );

      setObservaciones(data);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudieron cargar las observaciones digitales."
      );
    } finally {
      setCargando(false);
    }
  }


  async function guardarObservacion() {
    const nombreLimpio = nombre.trim();
    const marcoLimpio = marcoObservacion.trim();

    if (!nombreLimpio) {
      setError(
        "Ingresá un nombre para la observación digital."
      );
      return;
    }

    if (!marcoLimpio) {
      setError(
        "Definí el Marco de Observación antes de crearla."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setCreando(true);
    setError(null);

    try {
      const nuevaObservacion =
        await crearObservacionDigital(
          {
            proyecto_id: proyecto.id,
            nombre: nombreLimpio,
            descripcion:
              descripcion.trim() || null,
            marco_observacion: marcoLimpio,
          },
          token
        );

      setObservaciones((actuales) => [
        nuevaObservacion,
        ...actuales,
      ]);

      setNombre("");
      setDescripcion("");
      setMarcoObservacion("");
      setMostrarFormulario(false);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo crear la observación digital."
      );
    } finally {
      setCreando(false);
    }
  }


  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "16px",
        }}
      >
        <div>
          <h2>Observación digital</h2>

          <p>
            Presencia pública digital, interacción observable
            y conversación vinculadas a este proyecto.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setMostrarFormulario(
              (actual) => !actual
            );
            setError(null);
          }}
          style={{
            padding: "10px 16px",
            cursor: "pointer",
          }}
        >
          {mostrarFormulario
            ? "Cancelar"
            : "+ Nueva observación"}
        </button>
      </div>


      {mostrarFormulario && (
        <div
          style={{
            marginTop: "20px",
            padding: "16px",
            border: "1px solid #ddd",
            borderRadius: "8px",
          }}
        >
          <h3>Nueva observación digital</h3>

          <div style={{ marginTop: "12px" }}>
            <label>
              Nombre
              <input
                type="text"
                value={nombre}
                onChange={(event) =>
                  setNombre(event.target.value)
                }
                maxLength={200}
                style={{
                  display: "block",
                  width: "100%",
                  boxSizing: "border-box",
                  marginTop: "6px",
                  padding: "10px",
                }}
              />
            </label>
          </div>

          <div style={{ marginTop: "12px" }}>
            <label>
              Descripción
              <textarea
                value={descripcion}
                onChange={(event) =>
                  setDescripcion(event.target.value)
                }
                rows={3}
                style={{
                  display: "block",
                  width: "100%",
                  boxSizing: "border-box",
                  marginTop: "6px",
                  padding: "10px",
                  resize: "vertical",
                }}
              />
            </label>
          </div>

          <div style={{ marginTop: "12px" }}>
            <label>
              Marco de Observación
              <textarea
                value={marcoObservacion}
                onChange={(event) =>
                  setMarcoObservacion(
                    event.target.value
                  )
                }
                rows={7}
                placeholder={
                  "Definí qué debe observar DATOS, qué preguntas " +
                  "debe responder y qué límites de interpretación aplicar."
                }
                style={{
                  display: "block",
                  width: "100%",
                  boxSizing: "border-box",
                  marginTop: "6px",
                  padding: "10px",
                  resize: "vertical",
                }}
              />
            </label>

            <p
              style={{
                marginTop: "8px",
                fontSize: "0.9rem",
                opacity: 0.7,
              }}
            >
              El Marco orienta qué buscar y cómo interpretar
              la evidencia. No modifica ni inventa evidencia.
            </p>
          </div>

          <button
            type="button"
            onClick={guardarObservacion}
            disabled={creando}
            style={{
              marginTop: "16px",
              padding: "10px 16px",
              cursor: creando
                ? "default"
                : "pointer",
            }}
          >
            {creando
              ? "Creando..."
              : "Crear observación"}
          </button>
        </div>
      )}


      {error && (
        <p style={{ marginTop: "16px" }}>
          {error}
        </p>
      )}


      {cargando ? (
        <p style={{ marginTop: "20px" }}>
          Cargando observaciones digitales...
        </p>
      ) : observaciones.length === 0 ? (
        <p style={{ marginTop: "20px" }}>
          Todavía no hay observaciones digitales
          en este proyecto.
        </p>
      ) : (
        <div
          className="dashboard-cards"
          style={{ marginTop: "20px" }}
        >
          {observaciones.map((observacion) => (
            <article
              key={observacion.id}
              className="dashboard-card"
            >
              <h3>{observacion.nombre}</h3>

              <p>
                {observacion.descripcion ||
                  "Sin descripción"}
              </p>

              <p>
                <strong>Estado:</strong>{" "}
                {observacion.estado}
              </p>

              <p>
                <strong>Creada:</strong>{" "}
                {new Date(
                  observacion.creado_en
                ).toLocaleDateString("es-AR")}
              </p>

              <button
                type="button"
                onClick={() =>
                  onAbrirObservacion(observacion)
                }
                style={{
                  marginTop: "12px",
                  padding: "10px 14px",
                  cursor: "pointer",
                }}
              >
                Abrir observación
              </button>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}