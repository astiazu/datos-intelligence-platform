import { useEffect, useState } from "react";

import type {
  InvestigacionResumen,
  Proyecto,
} from "../types";

import {
  obtenerInvestigacionesPorProyecto,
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
  ] = useState<InvestigacionResumen[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  useEffect(() => {
    async function cargar() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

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

    cargar();
  }, [proyecto.id]);

  if (cargando) {
    return <p>Cargando investigaciones...</p>;
  }

  if (error) {
    return <p>{error}</p>;
  }

  if (investigaciones.length === 0) {
    return (
      <>
        <h2>Investigaciones</h2>

        <p>
          Este proyecto todavía no tiene investigaciones registradas.
        </p>
      </>
    );
  }

  return (
    <>
      <h2>Investigaciones</h2>

      <div
        className="dashboard-cards"
        style={{ marginTop: "16px" }}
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
                  <strong>Código:</strong>{" "}
                  {investigacion.codigo}
                </p>
              )}

              <p>
                <strong>Tipo:</strong>{" "}
                {investigacion.tipo}
              </p>

              <p>
                <strong>Metodología:</strong>{" "}
                {investigacion.metodologia}
              </p>

              <p>
                <strong>Estado:</strong>{" "}
                {investigacion.estado}
              </p>

              <p>
                <strong>Universo:</strong>{" "}
                {investigacion.universo_estimado ??
                  "No definido"}
              </p>

              <p>
                <strong>Muestra objetivo:</strong>{" "}
                {investigacion.tamano_muestra_objetivo ??
                  "No definida"}
              </p>

              <p>
                <strong>Versión:</strong>{" "}
                {investigacion.version_diseno}
              </p>

              <button
                type="button"
                onClick={() =>
                  onAbrirInvestigacion(
                    investigacion
                  )
                }
                style={{
                  marginTop: "16px",
                  padding: "9px 14px",
                  cursor: "pointer",
                }}
              >
                Abrir investigación
              </button>
            </article>
          )
        )}
      </div>
    </>
  );
}