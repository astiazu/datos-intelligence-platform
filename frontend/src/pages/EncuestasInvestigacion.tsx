// frontend\src\pages\EncuestasInvestigacion.tsx

import { useEffect, useState } from "react";
import type { EncuestaResumen } from "../types";
import { obtenerEncuestasPorInvestigacion } from "../api/encuestas";
import { EncuestaDetalle } from "./EncuestaDetalle";

type EncuestasInvestigacionProps = {
  investigacionId: string;
};

export function EncuestasInvestigacion({
  investigacionId,
}: EncuestasInvestigacionProps) {
  const [encuestas, setEncuestas] = useState<EncuestaResumen[]>([]);

  const [cargando, setCargando] = useState(true);

  const [error, setError] = useState("");

  const [encuestaSeleccionada, setEncuestaSeleccionada] =
    useState<EncuestaResumen | null>(null);

  useEffect(() => {
    async function cargarEncuestas() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data = await obtenerEncuestasPorInvestigacion(
          investigacionId,
          token,
        );

        setEncuestas(data);
      } catch {
        setError("No se pudieron cargar las encuestas.");
      } finally {
        setCargando(false);
      }
    }

    cargarEncuestas();
  }, [investigacionId]);

  if (cargando) {
    return <p>Cargando encuestas...</p>;
  }

  if (error) {
    return <p>{error}</p>;
  }

  if (encuestaSeleccionada) {
    return (
      <EncuestaDetalle
        encuesta={encuestaSeleccionada}
        onVolver={() => setEncuestaSeleccionada(null)}
      />
    );
  }
  if (encuestas.length === 0) {
    return (
      <section className="dashboard-section">
        <h2>Encuesta</h2>

        <p>Esta investigación todavía no tiene encuestas registradas.</p>
      </section>
    );
  }

  return (
    <section className="dashboard-section">
      <h2>Encuestas</h2>

      <p>Instrumentos asociados a esta investigación.</p>

      <div className="dashboard-cards" style={{ marginTop: "20px" }}>
        {encuestas.map((encuesta) => (
          <article className="dashboard-card" key={encuesta.id}>
            <h3>{encuesta.nombre}</h3>

            <p>
              <strong>Versión:</strong> {encuesta.version}
            </p>

            <p>
              <strong>Estado:</strong> {encuesta.estado}
            </p>

            <p>
              <strong>Activa:</strong> {encuesta.activo ? "Sí" : "No"}
            </p>

            <p>
              <strong>Congelada:</strong>{" "}
              {encuesta.congelada_en
                ? new Date(encuesta.congelada_en).toLocaleString("es-AR")
                : "No"}
            </p>
            <button
              type="button"
              className="secondary-button"
              onClick={() => setEncuestaSeleccionada(encuesta)}
            >
              Abrir encuesta
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
