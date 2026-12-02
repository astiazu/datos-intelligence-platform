// frontend/src/layouts/AppLayout.tsx

import { useState } from "react";

import type {
  MeResponse,
  Membresia,
  Cliente,
  Proyecto,
  InvestigacionResumen,
  EscuchaResumen,
  Fuente,
  ContextoFuente,
  Ingesta,
} from "../types";

import type {
  ResultadoSemanticoPersistido,
} from "../api/resultadosIngesta";

import { DashboardPage } from "../pages/DashboardPage";
import { ProyectosPage } from "../pages/ProyectosPage";
import { BusquedaDigitalPage } from "../pages/BusquedaDigitalPage.tsx";
import { ProyectoDetallePage } from "../pages/ProyectoDetallePage";
import { InvestigacionDetallePage } from "../pages/InvestigacionDetallePage";
import { FuentesPage } from "../pages/FuentesPage";
import { ContextosFuentePage } from "../pages/ContextosFuentePage";
import { ContextoDetallePage } from "../pages/ContextoDetallePage";
import { ResultadosIngestaPage } from "../pages/ResultadosIngestaPage";
import { InformeEscuchaPage } from "../pages/InformeEscuchaPage";
import { InformeContextoInicialPage } from "../pages/InformeContextoInicialPage";
import type {
  ContextoInicialProyecto,
  FuenteContextoProyecto,
  HallazgoContextoProyecto,
} from "../api/contextoInicialProyecto";
import { EscuchaDetallePage } from "../pages/EscuchaDetallePage";
import { ObservacionDigitalDetallePage } from "../pages/ObservacionDigitalDetallePage";

import type {
  ObservacionDigital,
} from "../api/observacionesDigitales";
import { EscuchasPage } from "../pages/EscuchasPage";


type AppLayoutProps = {
  user: MeResponse;
  memberships: Membresia[];
  cliente: Cliente | null;
};


type Pagina =
  | "dashboard"
  | "proyectos"
  | "busqueda-digital"
  | "proyecto-detalle"
  | "investigacion-detalle"
  | "escucha-detalle"
  | "observacion-digital-detalle"
  | "escucha"
  | "biblioteca-evidencias"
  | "contextos-fuente"
  | "contexto-detalle"
  | "resultados-ingesta"
  | "informe-escucha"
  | "informe-contexto-inicial";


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

  const [
    escuchaSeleccionada,
    setEscuchaSeleccionada,
  ] = useState<EscuchaResumen | null>(null);
  
  const [
    observacionDigitalSeleccionada,
    setObservacionDigitalSeleccionada,
  ] = useState<ObservacionDigital | null>(null);

  const [
    fuenteSeleccionada,
    setFuenteSeleccionada,
  ] = useState<Fuente | null>(null);

  const [
    contextoSeleccionado,
    setContextoSeleccionado,
  ] = useState<ContextoFuente | null>(null);

  const [
    ingestaSeleccionada,
    setIngestaSeleccionada,
  ] = useState<Ingesta | null>(null);

  const [
    contextoDesdeEscucha,
    setContextoDesdeEscucha,
  ] = useState(false);

  const [
    resultadoSemanticoInforme,
    setResultadoSemanticoInforme,
  ] = useState<ResultadoSemanticoPersistido | null>(null);

  const [
    contextoInicialInforme,
    setContextoInicialInforme,
  ] = useState<ContextoInicialProyecto | null>(null);

  const [
    fuentesContextoInforme,
    setFuentesContextoInforme,
  ] = useState<FuenteContextoProyecto[]>([]);

  const [
    hallazgosContextoInforme,
    setHallazgosContextoInforme,
  ] = useState<HallazgoContextoProyecto[]>([]);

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


          <div
            className={`nav-item ${
              pagina === "escucha" ||
              pagina === "escucha-detalle" ||
              pagina === "biblioteca-evidencias" ||
              pagina === "contextos-fuente" ||
              pagina === "contexto-detalle" ||
              pagina === "resultados-ingesta" ||
              pagina === "informe-escucha"
                ? "active"
                : ""
            }`}
            onClick={() => {
              setProyectoSeleccionado(null);
              setEscuchaSeleccionada(null);
              setIngestaSeleccionada(null);
              setContextoSeleccionado(null);
              setFuenteSeleccionada(null);
              setContextoDesdeEscucha(false);
              setPagina("escucha");
            }}
          >
            Escucha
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


          {user.tipo === "ADMIN_PLATAFORMA" && (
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
            onIrProyectos={() => {
              setProyectoSeleccionado(null);
              setPagina("proyectos");
            }}
            onIrBusqueda={() => {
              setPagina("busqueda-digital");
            }}            
            onIrEscuchas={() => {
              setProyectoSeleccionado(null);
              setEscuchaSeleccionada(null);
              setIngestaSeleccionada(null);
              setContextoSeleccionado(null);
              setFuenteSeleccionada(null);
              setContextoDesdeEscucha(false);
              setPagina("escucha");
            }}
          />
        )}

        {pagina === "busqueda-digital" && (
          <BusquedaDigitalPage
            token={localStorage.getItem("access_token") ?? ""}
            onVolver={() => setPagina("dashboard")}
          />
        )}

        {pagina === "escucha" &&
          cliente && (
            <EscuchasPage
              cliente={cliente}
              onAbrirEscucha={(escucha) => {
                setEscuchaSeleccionada(escucha);

                /*
                 * Una escucha abierta desde el módulo
                 * global se trata independientemente
                 * del proyecto al que pueda estar
                 * asociada.
                 */
                setProyectoSeleccionado(null);

                setContextoDesdeEscucha(false);
                setPagina("escucha-detalle");
              }}
              onAbrirBiblioteca={() => {
                setFuenteSeleccionada(null);
                setContextoSeleccionado(null);
                setIngestaSeleccionada(null);
                setContextoDesdeEscucha(false);

                setPagina(
                  "biblioteca-evidencias"
                );
              }}
            />
          )}


        {pagina === "biblioteca-evidencias" &&
          cliente && (
            <FuentesPage
              cliente={cliente}
              onAbrirFuente={(fuente) => {
                setFuenteSeleccionada(fuente);

                setPagina(
                  "contextos-fuente"
                );
              }}
            />
          )}


        {pagina === "contextos-fuente" &&
          cliente &&
          fuenteSeleccionada && (
            <ContextosFuentePage
              cliente={cliente}
              fuente={fuenteSeleccionada}
              onVolver={() => {
                setFuenteSeleccionada(null);

                setPagina(
                  "biblioteca-evidencias"
                );
              }}
              onAbrirContexto={(contexto) => {
                setContextoDesdeEscucha(false);
                setContextoSeleccionado(
                  contexto
                );

                setPagina(
                  "contexto-detalle"
                );
              }}
            />
          )}


        {pagina === "contexto-detalle" &&
          cliente &&
          fuenteSeleccionada &&
          contextoSeleccionado && (
            <ContextoDetallePage
              cliente={cliente}
              fuente={fuenteSeleccionada}
              contexto={contextoSeleccionado}
              onVolver={() => {
                setContextoSeleccionado(null);

                /*
                 * Si llegamos al contexto desde una
                 * escucha, volvemos al detalle de
                 * esa escucha.
                 */
                if (
                  contextoDesdeEscucha &&
                  escuchaSeleccionada
                ) {
                  setContextoDesdeEscucha(false);
                  setFuenteSeleccionada(null);
                  setPagina("escucha-detalle");
                  return;
                }

                /*
                 * Si llegamos desde la biblioteca,
                 * volvemos a los contextos de la
                 * fuente.
                 */
                setPagina(
                  "contextos-fuente"
                );
              }}
              onAbrirIngesta={(ingesta) => {
                setIngestaSeleccionada(ingesta);

                setPagina(
                  "resultados-ingesta"
                );
              }}
            />
          )}


        {pagina === "resultados-ingesta" &&
          cliente &&
          fuenteSeleccionada &&
          contextoSeleccionado &&
          ingestaSeleccionada && (
            <ResultadosIngestaPage
              cliente={cliente}
              fuente={fuenteSeleccionada}
              contexto={contextoSeleccionado}
              ingesta={ingestaSeleccionada}
              onVolver={() => {
                setIngestaSeleccionada(null);
                setPagina("contexto-detalle");
              }}
              onAbrirInforme={(resultado) => {
                setResultadoSemanticoInforme(resultado);
                setPagina("informe-escucha");
              }}
            />
          )}

        {pagina === "informe-escucha" &&
            cliente &&
            escuchaSeleccionada &&
            fuenteSeleccionada &&
            contextoSeleccionado &&
            ingestaSeleccionada &&
            resultadoSemanticoInforme && (
            <InformeEscuchaPage
              cliente={cliente}
              escuchaId={escuchaSeleccionada.id}
              fuente={fuenteSeleccionada}
              contexto={contextoSeleccionado}
              ingesta={ingestaSeleccionada}
              resultadoSemantico={resultadoSemanticoInforme}
              onVolver={() => {
                setPagina("resultados-ingesta");
              }}
            />
          )}

        {pagina === "escucha" &&
          !cliente && (
            <section className="dashboard-section">
              <h2>Escucha</h2>

              <p>
                Para acceder al módulo de escucha
                es necesario seleccionar un cliente.
              </p>
            </section>
          )}


        {pagina === "biblioteca-evidencias" &&
          !cliente && (
            <section className="dashboard-section">
              <h2>Biblioteca de evidencias</h2>

              <p>
                Para acceder a la biblioteca es
                necesario seleccionar un cliente.
              </p>
            </section>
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
              onProyectoActualizado={(
                proyectoActualizado
              ) => {
                setProyectoSeleccionado(
                  proyectoActualizado
                );
              }}
              
              onAbrirInformeContextoInicial={(
                contexto,
                fuentes,
                hallazgos
              ) => {
                setContextoInicialInforme(contexto);
                setFuentesContextoInforme(fuentes);
                setHallazgosContextoInforme(hallazgos);

                setPagina("informe-contexto-inicial");
              }}

              onVolver={() => {
                setProyectoSeleccionado(null);

                setPagina(
                  "proyectos"
                );
              }}
              onAbrirInvestigacion={(
                investigacion
              ) => {
                setInvestigacionSeleccionada(
                  investigacion
                );

                setPagina(
                  "investigacion-detalle"
                );
              }}
              onAbrirEscucha={(escucha) => {
                setEscuchaSeleccionada(
                  escucha
                );

                setContextoDesdeEscucha(false);

                setPagina(
                  "escucha-detalle"
                );
              }}
               onAbrirObservacionDigital={(
                observacion
              ) => {
                setObservacionDigitalSeleccionada(
                  observacion
                );

                setPagina(
                  "observacion-digital-detalle"
                );
              }}
            />
          )}
          
        {pagina === "observacion-digital-detalle" &&
          proyectoSeleccionado &&
          observacionDigitalSeleccionada && (
            <ObservacionDigitalDetallePage
              proyecto={proyectoSeleccionado}
              observacion={
                observacionDigitalSeleccionada
              }
              onVolver={() => {
                setObservacionDigitalSeleccionada(
                  null
                );

                setPagina(
                  "proyecto-detalle"
                );
              }}
            />
          )}

        {pagina === "informe-contexto-inicial" &&
          contextoInicialInforme && (
            <InformeContextoInicialPage
              contextoInicial={contextoInicialInforme}
              fuentes={fuentesContextoInforme}
              hallazgos={hallazgosContextoInforme}
              onVolver={() => {
                setPagina("proyecto-detalle");
              }}
            />
          )}

        {pagina === "proyectos" &&
          !cliente && (
            <section className="dashboard-section">
              <h2>Proyectos</h2>

              <p>
                Para acceder a proyectos es
                necesario seleccionar un cliente.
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
              investigacion={
                investigacionSeleccionada
              }
              onVolver={() => {
                setInvestigacionSeleccionada(
                  null
                );

                setPagina(
                  "proyecto-detalle"
                );
              }}
            />
          )}


        {pagina === "escucha-detalle" &&
          cliente &&
          escuchaSeleccionada && (
            <EscuchaDetallePage
              cliente={cliente}
              proyecto={proyectoSeleccionado}
              escucha={escuchaSeleccionada}
              onEscuchaActualizada={(escuchaActualizada) => {
                setEscuchaSeleccionada(
                  escuchaActualizada
                );
              }}
              textoVolver={
                proyectoSeleccionado
                  ? "← Volver al proyecto"
                  : "← Volver a escuchas"
              }
              onVolver={() => {
                /*
                 * Si el detalle fue abierto desde
                 * un proyecto, regresamos al
                 * proyecto.
                 */
                if (proyectoSeleccionado) {
                  setEscuchaSeleccionada(null);
                  setContextoSeleccionado(null);
                  setFuenteSeleccionada(null);
                  setContextoDesdeEscucha(false);

                  setPagina(
                    "proyecto-detalle"
                  );

                  return;
                }

                /*
                 * Si fue abierto desde el módulo
                 * global de Escucha, regresamos a
                 * Mis escuchas.
                 */
                setEscuchaSeleccionada(null);
                setContextoSeleccionado(null);
                setFuenteSeleccionada(null);
                setContextoDesdeEscucha(false);

                setPagina("escucha");
              }}
              onAbrirEvidencia={(
                fuente,
                contexto
              ) => {
                setFuenteSeleccionada(fuente);
                setContextoSeleccionado(
                  contexto
                );

                setContextoDesdeEscucha(true);

                setPagina(
                  "contexto-detalle"
                );
              }}
              onAbrirResultado={(
                fuente,
                contexto,
                ingesta
              ) => {
                setFuenteSeleccionada(fuente);
                setContextoSeleccionado(
                  contexto
                );
                setIngestaSeleccionada(
                  ingesta
                );

                setContextoDesdeEscucha(true);

                setPagina(
                  "resultados-ingesta"
                );
              }}
            />
          )}
      </main>
    </div>
  );
}