//  frontend\src\layouts\AppLayout.tsx
import { useState } from "react";

import type {
  MeResponse,
  Membresia,
  Cliente,
  Proyecto,
  InvestigacionResumen,
} from "../types";

import { DashboardPage } from "../pages/DashboardPage";
import { ProyectosPage } from "../pages/ProyectosPage";
import { ProyectoDetallePage } from "../pages/ProyectoDetallePage";
import { InvestigacionDetallePage,} from "../pages/InvestigacionDetallePage";

type AppLayoutProps = {
  user: MeResponse;
  memberships: Membresia[];
  cliente: Cliente | null;
};

type Pagina =
  | "dashboard"
  | "proyectos"
  | "proyecto-detalle"
  | "investigacion-detalle";

export function AppLayout({
  user,
  memberships,
  cliente,
}: AppLayoutProps) {
  const [pagina, setPagina] =
    useState<Pagina>("dashboard");

  const [
    proyectoSeleccionado,
    setProyectoSeleccionado,
  ] = useState<Proyecto | null>(null);

  const [
  investigacionSeleccionada,
  setInvestigacionSeleccionada,
] = useState<InvestigacionResumen | null>(null);

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div className="brand">
          <h2 className="brand-name">
            DATOS
          </h2>

          <p className="brand-subtitle">
            Intelligence Platform
          </p>
        </div>

        <nav className="sidebar-nav">
          <div
            className={`nav-item ${
              pagina === "dashboard"
                ? "active"
                : ""
            }`}
            onClick={() =>
              setPagina("dashboard")
            }
          >
            Dashboard
          </div>

          <div
            className={`nav-item ${
              pagina === "proyectos" ||
              pagina === "proyecto-detalle"
                ? "active"
                : ""
            }`}
            onClick={() => {
              setProyectoSeleccionado(null);
              setPagina("proyectos");
            }}
          >
            Proyectos
          </div>

          <div className="nav-item">
            Contactos
          </div>

          <div className="nav-item">
            Investigaciones
          </div>

          <div className="nav-item">
            Encuestas
          </div>

          <div className="nav-item">
            Campañas
          </div>

          <div className="nav-item">
            Campo
          </div>

          <div className="nav-item">
            Analytics
          </div>

          {user.tipo ===
            "ADMIN_PLATAFORMA" && (
            <>
              <div className="nav-divider" />

              <div className="nav-item">
                Clientes
              </div>

              <div className="nav-item">
                Usuarios
              </div>
            </>
          )}
        </nav>
      </aside>

      <main className="app-content">
        {pagina === "dashboard" && (
          <DashboardPage
            user={user}
            memberships={memberships}
            cliente={cliente}
          />
        )}

        {pagina === "proyectos" &&
          cliente && (
            <ProyectosPage
              cliente={cliente}
              onAbrirProyecto={(proyecto) => {
                setProyectoSeleccionado(
                  proyecto
                );

                setPagina(
                  "proyecto-detalle"
                );
              }}
            />
          )}

        {pagina === "proyecto-detalle" &&
          cliente &&
          proyectoSeleccionado && (
          <ProyectoDetallePage
            cliente={cliente}
            proyecto={proyectoSeleccionado}
            onVolver={() => {
              setProyectoSeleccionado(null);
              setPagina("proyectos");
            }}
            onAbrirInvestigacion={(investigacion) => {
              setInvestigacionSeleccionada(
                investigacion
              );

              setPagina(
                "investigacion-detalle"
              );
            }}
          />
          )}

        {pagina === "proyectos" &&
          !cliente && (
            <section className="dashboard-section">
              <h2>Proyectos</h2>

              <p>
                Para acceder a proyectos es
                necesario seleccionar un
                cliente.
              </p>
            </section>
          )}
          {pagina === "investigacion-detalle" &&
            cliente &&
            proyectoSeleccionado &&
            investigacionSeleccionada && (
              <InvestigacionDetallePage
                cliente={cliente}
                proyecto={proyectoSeleccionado}
                investigacion={investigacionSeleccionada}
                onVolver={() => {
                  setInvestigacionSeleccionada(null);
                  setPagina("proyecto-detalle");
                }}
              />
            )}
      </main>
    </div>
  );
}