// frontend\src\pages\InvestigacionDetallePage.tsx
import { useEffect, useState } from "react";

import type {
  Cliente,
  Proyecto,
  InvestigacionResumen,
  InvestigacionDetalle,
} from "../types";

import { obtenerInvestigacion } from "../api/investigaciones";
import { EncuestasInvestigacion } from "./EncuestasInvestigacion";
import { CampoInvestigacion } from "./CampoInvestigacion";
import { ResultadosInvestigacion } from "./ResultadosInvestigacion";

type InvestigacionDetallePageProps = {
  cliente: Cliente;
  proyecto: Proyecto;
  investigacion: InvestigacionResumen;
  onVolver: () => void;
};

type Etapa =
  | "diseno"
  | "universo"
  | "muestra"
  | "encuesta"
  | "campo"
  | "resultados";

type EtapaConfig = {
  id: Etapa;
  numero: string;
  titulo: string;
  descripcion: string;
};

const etapas: EtapaConfig[] = [
  {
    id: "diseno",
    numero: "01",
    titulo: "Diseño",
    descripcion: "Qué queremos investigar",
  },
  {
    id: "universo",
    numero: "02",
    titulo: "Universo",
    descripcion: "A quiénes estudiamos",
  },
  {
    id: "muestra",
    numero: "03",
    titulo: "Muestra",
    descripcion: "A quiénes medimos",
  },
  {
    id: "encuesta",
    numero: "04",
    titulo: "Encuesta",
    descripcion: "Qué preguntamos",
  },
  {
    id: "campo",
    numero: "05",
    titulo: "Campo",
    descripcion: "Cómo recolectamos",
  },
  {
    id: "resultados",
    numero: "06",
    titulo: "Resultados",
    descripcion: "Qué encontramos",
  },
];

export function InvestigacionDetallePage({
  cliente,
  proyecto,
  investigacion,
  onVolver,
}: InvestigacionDetallePageProps) {
  // ======================================================
  // ESTADO
  // ======================================================

  const [detalle, setDetalle] = useState<InvestigacionDetalle | null>(null);

  const [cargando, setCargando] = useState(true);

  const [error, setError] = useState("");

  const [etapa, setEtapa] = useState<Etapa>("diseno");

  // ======================================================
  // CARGA
  // ======================================================

  useEffect(() => {
    async function cargarDetalle() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data = await obtenerInvestigacion(investigacion.id, token);

        setDetalle(data);
      } catch {
        setError("No se pudo cargar la investigación.");
      } finally {
        setCargando(false);
      }
    }

    cargarDetalle();
  }, [investigacion.id]);

  // ======================================================
  // CARGANDO
  // ======================================================

  if (cargando) {
    return <p>Cargando investigación...</p>;
  }

  // ======================================================
  // ERROR
  // ======================================================

  if (error || !detalle) {
    return (
      <section className="dashboard-section">
        <h2>Investigación</h2>

        <p>{error || "No se encontró la investigación."}</p>

        <button type="button" onClick={onVolver} className="secondary-button">
          ← Volver al proyecto
        </button>
      </section>
    );
  }

  // ======================================================
  // ETAPA ACTUAL
  // ======================================================

  const indiceEtapa = etapas.findIndex((item) => item.id === etapa);

  const etapaActual = etapas[indiceEtapa];

  // ======================================================
  // RENDER
  // ======================================================

  return (
    <div>
      {/* ==================================================
          CABECERA GENERAL
         ================================================== */}

      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">Centro de Investigación</p>

          <h1 className="dashboard-title">{detalle.nombre}</h1>

          <p className="dashboard-user">
            {cliente.nombre}
            {" · "}
            {proyecto.nombre}
          </p>
        </div>

        <button type="button" onClick={onVolver} className="secondary-button">
          ← Volver al proyecto
        </button>
      </header>

      {/* ==================================================
          CONTEXTO
         ================================================== */}

      <section className="investigacion-contexto">
        <div className="investigacion-contexto-principal">
          <div>
            <span className="investigacion-label">Estado</span>

            <strong className="investigacion-estado">{detalle.estado}</strong>
          </div>

          <div>
            <span className="investigacion-label">Metodología</span>

            <strong>{detalle.metodologia}</strong>
          </div>

          <div>
            <span className="investigacion-label">Tipo</span>

            <strong>{detalle.tipo}</strong>
          </div>

          <div>
            <span className="investigacion-label">Diseño</span>

            <strong>Versión {detalle.version_diseno}</strong>
          </div>
        </div>
      </section>

      {/* ==================================================
          RUTA DE INVESTIGACIÓN
         ================================================== */}

      <section className="investigacion-ruta">
        <div className="investigacion-ruta-header">
          <div>
            <p className="dashboard-eyebrow">Proceso</p>

            <h2>Ruta de investigación</h2>

            <p>
              Desde la definición del estudio hasta la lectura de resultados.
            </p>
          </div>

          <div className="investigacion-etapa-actual">
            <span>Etapa seleccionada</span>

            <strong>{etapaActual.titulo}</strong>
          </div>
        </div>

        <nav className="investigacion-tabs">
          {etapas.map((item, index) => {
            const activa = etapa === item.id;

            const anterior = index < indiceEtapa;

            return (
              <button
                key={item.id}
                type="button"
                className={`
                    investigacion-tab
                    investigacion-tab-${item.id}
                    ${activa ? "active" : ""}
                    ${anterior ? "previous" : ""}
                  `}
                onClick={() => setEtapa(item.id)}
              >
                <span className="investigacion-tab-numero">{item.numero}</span>

                <span className="investigacion-tab-texto">
                  <strong>{item.titulo}</strong>

                  <small>{item.descripcion}</small>
                </span>
              </button>
            );
          })}
        </nav>
      </section>

      {/* ==================================================
          DISEÑO
         ================================================== */}

      {etapa === "diseno" && (
        <section className="dashboard-section etapa-contenido">
          <div className="etapa-header etapa-header-diseno">
            <div className="etapa-icono">01</div>

            <div>
              <p className="dashboard-eyebrow">Definición</p>

              <h2>Diseño de investigación</h2>

              <p>Qué queremos estudiar y con qué enfoque metodológico.</p>
            </div>
          </div>

          <div className="detail-grid">
            <div>
              <strong>Código</strong>

              <p>{detalle.codigo ?? "Sin código"}</p>
            </div>

            <div>
              <strong>Tipo</strong>

              <p>{detalle.tipo}</p>
            </div>

            <div>
              <strong>Metodología</strong>

              <p>{detalle.metodologia}</p>
            </div>

            <div>
              <strong>Estado</strong>

              <p>{detalle.estado}</p>
            </div>
          </div>

          <hr className="detail-divider" />

          <div className="investigacion-texto-destacado">
            <span>Descripción</span>

            <p>{detalle.descripcion ?? "Sin descripción"}</p>
          </div>

          <div className="investigacion-texto-destacado">
            <span>Objetivo general</span>

            <p>{detalle.objetivo_general ?? "No definido"}</p>
          </div>

          <div className="investigacion-texto-secundario">
            <h3>Hipótesis</h3>

            <p>{detalle.hipotesis ?? "No definida"}</p>
          </div>

          <div className="investigacion-texto-secundario">
            <h3>Notas metodológicas</h3>

            <p>
              {detalle.notas_metodologicas ??
                "No hay notas metodológicas registradas."}
            </p>
          </div>
        </section>
      )}

      {/* ==================================================
          UNIVERSO
         ================================================== */}

      {etapa === "universo" && (
        <section className="dashboard-section etapa-contenido">
          <div className="etapa-header etapa-header-universo">
            <div className="etapa-icono">02</div>

            <div>
              <p className="dashboard-eyebrow">Población objetivo</p>

              <h2>Universo</h2>

              <p>A quién representa esta investigación.</p>
            </div>
          </div>

          <div className="dashboard-cards">
            <article className="dashboard-card">
              <span className="card-label">Definición</span>

              <h3>Universo estudiado</h3>

              <p>{detalle.universo_descripcion ?? "No definido"}</p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Tamaño</span>

              <h3>Universo estimado</h3>

              <p className="dato-destacado">
                {detalle.universo_estimado ?? "No definido"}
              </p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Observación</span>

              <h3>Unidad de análisis</h3>

              <p>{detalle.unidad_analisis ?? "No definida"}</p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Origen</span>

              <h3>Fuente</h3>

              <p>{detalle.fuente_universo ?? "No definida"}</p>
            </article>
          </div>

          <div className="investigacion-texto-destacado">
            <span>Marco muestral</span>

            <p>{detalle.marco_muestral_descripcion ?? "No definido"}</p>
          </div>
        </section>
      )}

      {/* ==================================================
          MUESTRA
         ================================================== */}

      {etapa === "muestra" && (
        <section className="dashboard-section etapa-contenido">
          <div className="etapa-header etapa-header-muestra">
            <div className="etapa-icono">03</div>

            <div>
              <p className="dashboard-eyebrow">Selección</p>

              <h2>Diseño muestral</h2>

              <p>Cómo seleccionamos los casos que representan al universo.</p>
            </div>
          </div>

          <div className="dashboard-cards">
            <article className="dashboard-card">
              <span className="card-label">Método</span>

              <h3>Tipo de muestreo</h3>

              <p>{detalle.tipo_muestreo ?? "No definido"}</p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Objetivo</span>

              <h3>Muestra</h3>

              <p className="dato-destacado">
                {detalle.tamano_muestra_objetivo ?? "No definida"}
              </p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Precisión</span>

              <h3>Margen de error</h3>

              <p className="dato-destacado">
                {detalle.margen_error_objetivo != null
                  ? `${detalle.margen_error_objetivo}%`
                  : "No definido"}
              </p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">Confianza</span>

              <h3>Nivel de confianza</h3>

              <p className="dato-destacado">
                {detalle.nivel_confianza != null
                  ? `${detalle.nivel_confianza}%`
                  : "No definido"}
              </p>
            </article>
          </div>

          <div className="muestra-config">
            <div>
              <span>Precisión muestral</span>

              <strong>{detalle.usar_precision_muestral ? "Sí" : "No"}</strong>
            </div>

            <div>
              <span>Ponderación prevista</span>

              <strong>{detalle.ponderacion_prevista ? "Sí" : "No"}</strong>
            </div>
          </div>
        </section>
      )}

      {/* ==================================================
          ENCUESTA
         ================================================== */}

      {etapa === "encuesta" && (
        <section className="etapa-modulo">
          <div className="etapa-header etapa-header-encuesta">
            <div className="etapa-icono">04</div>

            <div>
              <p className="dashboard-eyebrow">Instrumento</p>

              <h2>Encuesta</h2>

              <p>Cuestionarios y versiones utilizados para medir.</p>
            </div>
          </div>

          <EncuestasInvestigacion investigacionId={detalle.id} />
        </section>
      )}

      {/* ==================================================
          CAMPO
         ================================================== */}

      {etapa === "campo" && (
        <section className="etapa-modulo">
          <div className="etapa-header etapa-header-campo">
            <div className="etapa-icono">05</div>

            <div>
              <p className="dashboard-eyebrow">Ejecución</p>

              <h2>Trabajo de campo</h2>

              <p>Campañas, contactos, participaciones y respuestas.</p>
            </div>
          </div>

          <CampoInvestigacion investigacionId={detalle.id} />
        </section>
      )}

      {/* ==================================================
          RESULTADOS
        ================================================== */}

      {etapa === "resultados" && (
        <section className="etapa-modulo">
          <div className="etapa-header etapa-header-resultados">
            <div className="etapa-icono">06</div>

            <div>
              <p className="dashboard-eyebrow">Lectura</p>

              <h2>Resultados</h2>

              <p>Análisis e interpretación de la investigación.</p>
            </div>
          </div>

          <ResultadosInvestigacion investigacionId={detalle.id} />
        </section>
      )}
    </div>
  );
}
