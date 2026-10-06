// \src\pages\EscuchasProyecto.tsx

import { useEffect, useState } from "react";

import type {
  EscuchaResumen,
  Proyecto,
} from "../types";

import {
  crearEscucha,
  obtenerEscuchasPorProyecto,
} from "../api/escuchas";


type EscuchasProyectoProps = {
  proyecto: Proyecto;
  onAbrirEscucha: (
    escucha: EscuchaResumen
  ) => void;  
};


export function EscuchasProyecto({
  proyecto,
  onAbrirEscucha,  
}: EscuchasProyectoProps) {
  
  const [escuchas, setEscuchas] =
    useState<EscuchaResumen[]>([]);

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

  const [creando, setCreando] =
    useState(false);


  useEffect(() => {
    void cargarEscuchas();
  }, [proyecto.id]);


  async function cargarEscuchas() {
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
        await obtenerEscuchasPorProyecto(
          proyecto.id,
          token
        );

      setEscuchas(data);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudieron cargar las escuchas."
      );
    } finally {
      setCargando(false);
    }
  }


  async function guardarEscucha() {
    const nombreLimpio = nombre.trim();

    if (!nombreLimpio) {
      setError(
        "Ingresá un nombre para la escucha."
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
      const nuevaEscucha =
        await crearEscucha(
          {
            cliente_id: proyecto.cliente_id,
            proyecto_id: proyecto.id,
            nombre: nombreLimpio,
            descripcion:
              descripcion.trim() || null,
          },
          token
        );

      setEscuchas((actuales) => [
        nuevaEscucha,
        ...actuales,
      ]);

      setNombre("");
      setDescripcion("");
      setMostrarFormulario(false);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo crear la escucha."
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
          <h2>Escuchas</h2>

          <p>
            Espacios de observación y análisis de
            evidencia vinculados a este proyecto.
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
            : "+ Nueva escucha"}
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
          <h3>Nueva escucha</h3>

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
                  setDescripcion(
                    event.target.value
                  )
                }
                rows={4}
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

          <button
            type="button"
            onClick={guardarEscucha}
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
              : "Crear escucha"}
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
          Cargando escuchas...
        </p>
      ) : escuchas.length === 0 ? (
        <p style={{ marginTop: "20px" }}>
          Todavía no hay escuchas en este proyecto.
        </p>
      ) : (
        <div
          className="dashboard-cards"
          style={{ marginTop: "20px" }}
        >
          {escuchas.map((escucha) => (
            <article
              key={escucha.id}
              className="dashboard-card"
            >
              <h3>{escucha.nombre}</h3>

              <p>
                {escucha.descripcion ||
                  "Sin descripción"}
              </p>

              <p>
                <strong>Creada:</strong>{" "}
                {new Date(
                  escucha.creado_en
                ).toLocaleDateString("es-AR")}
              </p>

              <button
                type="button"
                onClick={() =>
                  onAbrirEscucha(escucha)
                }
                style={{
                  marginTop: "12px",
                  padding: "10px 14px",
                  cursor: "pointer",
                }}
              >
                Abrir escucha
              </button>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}