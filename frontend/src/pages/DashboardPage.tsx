// frontend\src\pages\DashboardPage.tsx

import type {
  MeResponse,
  Membresia,
  Cliente,
} from "../types";

type DashboardPageProps = {
  user: MeResponse;
  memberships: Membresia[];
  cliente: Cliente | null;
  onIrProyectos: () => void;
  onIrEscuchas: () => void;
  onIrBusqueda: () => void;
};

export function DashboardPage({
  user,
  memberships,
  cliente,
  onIrProyectos,
  onIrEscuchas,
  onIrBusqueda,
}: DashboardPageProps) {
  const rol =
    user.tipo === "USUARIO" && memberships.length > 0
      ? memberships[0].rol
      : "Administrador de Plataforma";

  return (
    <div>
      <header className="dashboard-header">
        <p className="dashboard-eyebrow">
          Centro de Inteligencia
        </p>

        <h1 className="dashboard-title">
          {cliente?.nombre ??
            (user.tipo === "ADMIN_PLATAFORMA"
              ? "Administración de Plataforma"
              : "DATOS Intelligence")}
        </h1>

        <p className="dashboard-user">
          {user.email} · {rol}
        </p>
      </header>

      <div className="dashboard-cards">
        <DashboardCard
          title="Proyectos"
          text="Crear y administrar investigaciones."
          icono="📁"
          onClick={onIrProyectos}
        />

        <DashboardCard
          title="Observación Digital"
          text="Investigar identidades y su presencia digital."
          icono="📡"
          onClick={onIrProyectos}
        />

        <DashboardCard
          title="Escuchas"
          text="Analizar opiniones y evidencias."
          icono="📊"
          onClick={onIrEscuchas}
        />

        <DashboardCard
          title="Búsqueda"
          text="Descubrir información y fuentes. Próximamente."
          icono="🔎"
          onClick={onIrBusqueda}
        />
      </div>

      <div className="dashboard-grid">
        <section className="dashboard-section">
          <h2>Actividad</h2>

          <p>
            Desde aquí vas a poder seguir investigaciones,
            campañas, trabajo de campo y resultados recientes.
          </p>

          <div className="copilot-message">
            <strong>Plataforma conectada</strong>

            <p>
              El entorno está preparado para comenzar a
              trabajar con los módulos de inteligencia.
            </p>
          </div>
        </section>

        <section className="dashboard-section copilot">
          <div className="copilot-label">
            DATOS COPILOT
          </div>

          <h2>Hola 👋</h2>

          <p>
            Estoy preparándome para ayudarte a trabajar con
            la inteligencia de la plataforma.
          </p>

          <div className="copilot-message">
            <strong>¿Lobo estás?</strong>

            <p>
              Me estoy poniendo los paaaaantalones... 🐺
            </p>
          </div>

          <p className="copilot-footer">
            Próximamente podré explorar investigaciones,
            detectar señales, resumir tendencias y ayudarte
            a operar la plataforma.
          </p>
        </section>
      </div>
    </div>
  );
}

type DashboardCardProps = {
  title: string;
  text: string;
  icono: string;
  onClick?: () => void;
};

function DashboardCard({
  title,
  text,
  icono,
  onClick,
}: DashboardCardProps) {
  return (
    <button
      type="button"
      className="dashboard-card"
      onClick={onClick}
      disabled={!onClick}
      style={{
        textAlign: "left",
        cursor: onClick ? "pointer" : "default",
        opacity: onClick ? 1 : 0.65,
        font: "inherit",
      }}
    >
      <div style={{ fontSize: "26px", marginBottom: "8px" }}>
        {icono}
      </div>
      <h3>{title}</h3>
      <p>{text}</p>
    </button>
  );
}