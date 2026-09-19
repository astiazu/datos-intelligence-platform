import type {
  MeResponse,
  Membresia,
  Cliente,
} from "../types";

type DashboardPageProps = {
  user: MeResponse;
  memberships: Membresia[];
  cliente: Cliente | null;
};

export function DashboardPage({
  user,
  memberships,
  cliente,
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
          title="Investigaciones"
          text="Estudios y procesos de investigación."
        />

        <DashboardCard
          title="Trabajo de campo"
          text="Seguimiento de muestras y participaciones."
        />

        <DashboardCard
          title="Analytics"
          text="Resultados, cruces e indicadores."
        />

        <DashboardCard
          title="Contactos"
          text="Universos y fuentes disponibles."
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
};

function DashboardCard({
  title,
  text,
}: DashboardCardProps) {
  return (
    <article className="dashboard-card">
      <h3>{title}</h3>
      <p>{text}</p>
    </article>
  );
}