import type {
  Cliente,
  Proyecto,
} from "../types";

import { InvestigacionesProyecto } from "./InvestigacionesProyecto";
import type { InvestigacionResumen } from "../types";

type ProyectoDetallePageProps = {
  cliente: Cliente;
  proyecto: Proyecto;
  onVolver: () => void;

  onAbrirInvestigacion: (
    investigacion: InvestigacionResumen
  ) => void;
};

export function ProyectoDetallePage({
  cliente,
  proyecto,
  onVolver,
  onAbrirInvestigacion,
}: ProyectoDetallePageProps) {
  return (
    <div>
      <header className="dashboard-header">
        <p className="dashboard-eyebrow">
          Proyecto
        </p>

        <h1 className="dashboard-title">
          {proyecto.nombre}
        </h1>

        <p className="dashboard-user">
          {cliente.nombre}
        </p>
      </header>

      <section className="dashboard-section">
        <h2>Información general</h2>

        <p>
          <strong>Descripción:</strong>{" "}
          {proyecto.descripcion ||
            "Sin descripción"}
        </p>

        <p>
          <strong>Creado:</strong>{" "}
          {new Date(
            proyecto.creado_en
          ).toLocaleDateString("es-AR")}
        </p>

        <button
          type="button"
          onClick={onVolver}
          style={{
            marginTop: "20px",
            padding: "10px 16px",
            cursor: "pointer",
          }}
        >
          ← Volver a proyectos
        </button>
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <InvestigacionesProyecto
        proyecto={proyecto}
        onAbrirInvestigacion={
            onAbrirInvestigacion
        }
        />
      </section>

      <section
        style={{ marginTop: "24px" }}
      >
        <h2>Otros módulos</h2>

        <div
          className="dashboard-cards"
          style={{ marginTop: "16px" }}
        >
          <article className="dashboard-card">
            <h3>Encuestas</h3>

            <p>
              Instrumentos de investigación.
            </p>
          </article>

          <article className="dashboard-card">
            <h3>Trabajo de campo</h3>

            <p>
              Muestras, participaciones y
              seguimiento.
            </p>
          </article>

          <article className="dashboard-card">
            <h3>Analytics</h3>

            <p>
              Resultados y análisis del
              proyecto.
            </p>
          </article>
        </div>
      </section>
    </div>
  );
}