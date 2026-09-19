import { useEffect, useState } from "react";

import type {
  Cliente,
  Proyecto,
} from "../types";

import { obtenerProyectosPorCliente } from "../api/proyectos";

type ProyectosPageProps = {
  cliente: Cliente;
  onAbrirProyecto: (proyecto: Proyecto) => void;
};

export function ProyectosPage({
  cliente,
  onAbrirProyecto,
}: ProyectosPageProps) {
  const [proyectos, setProyectos] = useState<Proyecto[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function cargarProyectos() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data = await obtenerProyectosPorCliente(
          cliente.id,
          token
        );

        setProyectos(data);
      } catch {
        setError("No se pudieron cargar los proyectos.");
      } finally {
        setCargando(false);
      }
    }

    cargarProyectos();
  }, [cliente.id]);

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

      {cargando && (
        <p>Cargando proyectos...</p>
      )}

      {error && (
        <p>{error}</p>
      )}

      {!cargando &&
        !error &&
        proyectos.length === 0 && (
          <section className="dashboard-section">
            <h2>Sin proyectos</h2>

            <p>
              Este cliente todavía no tiene proyectos
              registrados.
            </p>
          </section>
        )}

      {!cargando &&
        !error &&
        proyectos.length > 0 && (
          <div className="dashboard-cards">
            {proyectos.map((proyecto) => (
              <article
                className="dashboard-card"
                key={proyecto.id}
              >
                <h3>{proyecto.nombre}</h3>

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
                  ).toLocaleDateString("es-AR")}
                </p>
                <button
                    type="button"
                    onClick={() =>
                        onAbrirProyecto(proyecto)
                    }
                    style={{
                        marginTop: "18px",
                        padding: "9px 14px",
                        cursor: "pointer",
                    }}
                    >
                    Abrir proyecto
                </button>
              </article>
            ))}
          </div>
        )}
    </div>
  );
}