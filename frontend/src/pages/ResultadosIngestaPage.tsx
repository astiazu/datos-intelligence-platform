// frontend\src\pages\ResultadosIngestaPage.tsx

import { useEffect, useState } from "react";

import type {
  Cliente,
  Fuente,
  ContextoFuente,
  Ingesta,
  ResultadosIngesta,
} from "../types";

import {
  obtenerResultadosIngesta,
  obtenerResultadoSemantico,
  analizarResultadoSemantico,
} from "../api/resultadosIngesta";

import type {
  ResultadoSemanticoPersistido,
  HallazgoSemanticoConsolidado,
} from "../api/resultadosIngesta";

import {
  ExploradorEvidencia,
} from "../components/ExploradorEvidencia";

import {
  VisualizacionResultadosIngesta,
} from "../components/VisualizacionResultadosIngesta";

type ResultadosIngestaPageProps = {
  cliente: Cliente;
  fuente: Fuente;
  contexto: ContextoFuente;
  ingesta: Ingesta;
  onVolver: () => void;
  onAbrirInforme: (
    resultado: ResultadoSemanticoPersistido
  ) => void;
};

type IndicadorTituloProps = {
  texto: string;
  ayuda: string;
};


function IndicadorTitulo({
  texto,
  ayuda,
}: IndicadorTituloProps) {
  return (
    <div className="resultado-indicador-titulo">
      <span className="card-label">
        {texto}
      </span>

      <span
        className="resultado-info"
        title={ayuda}
        aria-label={`${texto}: ${ayuda}`}
        tabIndex={0}
      >
        ⓘ
      </span>
    </div>
  );
}


function etiquetaTipo(tipo: string): string {
  if (tipo === "COMENTARIO") {
    return "Comentarios";
  }

  if (tipo === "RESPUESTA") {
    return "Respuestas a comentarios";
  }

  if (tipo === "PUBLICACION") {
    return "Publicaciones";
  }

  if (tipo === "MENSAJE") {
    return "Mensajes";
  }

  return tipo;
}


function ayudaTipo(tipo: string): string {
  if (tipo === "COMENTARIO") {
    return (
      "Comentarios principales publicados directamente " +
      "sobre la publicación."
    );
  }

  if (tipo === "RESPUESTA") {
    return (
      "Respuestas publicadas en contestación a otro " +
      "comentario. No representan respuestas a la " +
      "consulta o encuesta."
    );
  }

  if (tipo === "PUBLICACION") {
    return "Publicaciones recuperadas como contenido de la fuente.";
  }

  if (tipo === "MENSAJE") {
    return "Mensajes recuperados como contenido de la fuente.";
  }

  return "Tipo técnico de contenido recuperado desde la fuente.";
}

type BloqueHallazgosProps = {
  titulo: string;
  descripcion: string;
  hallazgos: HallazgoSemanticoConsolidado[];
  totalContenidos: number;
};


function BloqueHallazgos({
  titulo,
  descripcion,
  hallazgos,
  totalContenidos,
}: BloqueHallazgosProps) {
  if (hallazgos.length === 0) {
    return null;
  }

  return (
    <div style={{ marginTop: "1.5rem" }}>
      <h3>{titulo}</h3>

      <p className="resultados-explicacion">
        {descripcion}
      </p>

      <div className="dashboard-cards">
        {hallazgos.map((hallazgo, index) => (
          <article
            key={`${hallazgo.etiqueta}-${index}`}
            className="dashboard-card"
          >
            <span className="card-label">
              {hallazgo.etiqueta}
            </span>

            <h3>
              {hallazgo.cantidad_evidencias}
            </h3>
            <p>
              evidencias ·{" "}
              {totalContenidos > 0
                ? (
                    (hallazgo.cantidad_evidencias /
                      totalContenidos) *
                    100
                  ).toFixed(1)
                : "0.0"}
              % del corpus analizado
            </p>
          </article>
        ))}
      </div>
    </div>
  );
}

function ProgresoAnalisisSemantico() {
  return (
    <div
      style={{
        marginTop: "1rem",
        padding: "1rem 1.1rem",
        border: "1px solid rgba(255,255,255,0.10)",
        borderRadius: "12px",
      }}
      role="status"
      aria-live="polite"
    >
      <style>
        {`
          .datos-analysis-spinner {
            width: 18px;
            height: 18px;
            border: 2px solid rgba(127, 127, 127, 0.30);
            border-top-color: currentColor;
            border-radius: 50%;
            display: inline-block;
            flex: 0 0 auto;
            animation: datos-spin 0.8s linear infinite;
          }

          .datos-analysis-progress {
            position: relative;
            overflow: hidden;
            height: 6px;
            margin-top: 1rem;
            border-radius: 999px;
            background: rgba(127, 127, 127, 0.18);
          }

          .datos-analysis-progress-bar {
            position: absolute;
            top: 0;
            bottom: 0;
            width: 35%;
            border-radius: 999px;
            background: currentColor;
            animation: datos-progress 1.5s ease-in-out infinite;
          }

          @keyframes datos-spin {
            to {
              transform: rotate(360deg);
            }
          }

          @keyframes datos-progress {
            0% {
              left: -35%;
            }

            50% {
              left: 45%;
            }

            100% {
              left: 100%;
            }
          }
        `}
      </style>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.65rem",
        }}
      >
        <span
          className="datos-analysis-spinner"
          aria-hidden="true"
        />

        <strong>Analizando evidencia…</strong>
      </div>

      <div className="datos-analysis-progress">
        <div className="datos-analysis-progress-bar" />
      </div>

      <p
        className="resultados-explicacion"
        style={{
          marginTop: "0.75rem",
          marginBottom: 0,
        }}
      >
        DATOS está interpretando y consolidando la evidencia.
        El proceso puede demorar unos minutos.
      </p>
    </div>
  );
}

export function ResultadosIngestaPage({
  cliente,
  fuente,
  contexto,
  ingesta,
  onVolver,
  onAbrirInforme,
}: ResultadosIngestaPageProps) {
  const [resultados, setResultados] =
    useState<ResultadosIngesta | null>(null);

  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  const [resultadoSemantico, setResultadoSemantico] =
    useState<ResultadoSemanticoPersistido | null>(null);

  const [cargandoSemantico, setCargandoSemantico] =
    useState(true);

  const [analizandoSemantico, setAnalizandoSemantico] =
    useState(false);

  const [errorSemantico, setErrorSemantico] =
    useState("");

  useEffect(() => {
    async function cargarResultados() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data =
          await obtenerResultadosIngesta(
            ingesta.id,
            token,
          );

        setResultados(data);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "No se pudieron cargar los resultados.",
        );
      } finally {
        setCargando(false);
      }
    }

    cargarResultados();
  }, [ingesta.id]);

  useEffect(() => {
    async function cargarResultadoSemantico() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setCargandoSemantico(false);
        return;
      }

      try {
        setErrorSemantico("");

        const data =
          await obtenerResultadoSemantico(
            ingesta.id,
            token,
          );

        setResultadoSemantico(data);
      } catch (err) {
        setErrorSemantico(
          err instanceof Error
            ? err.message
            : "No se pudo cargar el análisis semántico.",
        );
      } finally {
        setCargandoSemantico(false);
      }
    }

    cargarResultadoSemantico();
  }, [ingesta.id]);

  async function ejecutarAnalisisSemantico() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorSemantico("No se encontró la sesión.");
      return;
    }

    try {
      setAnalizandoSemantico(true);
      setErrorSemantico("");

      const data =
        await analizarResultadoSemantico(
          ingesta.id,
          token,
        );

      setResultadoSemantico(data);
    } catch (err) {
      setErrorSemantico(
        err instanceof Error
          ? err.message
          : "No se pudo completar el análisis semántico.",
      );
    } finally {
      setAnalizandoSemantico(false);
    }
  }
  
  if (cargando) {
    return (
      <div>
        <p>Cargando resultados de la ingesta...</p>
      </div>
    );
  }


  if (error || !resultados) {
    return (
      <div>
        <header className="investigacion-header">
          <div>
            <p className="dashboard-eyebrow">
              Escucha · Resultados
            </p>

            <h1 className="dashboard-title">
              Resultados de ingesta
            </h1>
          </div>

          <button
            type="button"
            onClick={onVolver}
            className="secondary-button"
          >
            ← Volver al contexto
          </button>
        </header>

        <section className="dashboard-section">
          <p>
            {error ||
              "No hay resultados disponibles."}
          </p>
        </section>
      </div>
    );
  }


  const {
    resumen,
    cobertura,
    calidad,
    distribucion_tipos,
    interacciones,
  } = resultados;


  return (
    <div>
      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">
            Escucha · Resultados
          </p>

          <h1 className="dashboard-title">
            {contexto.titulo ??
              "Resultados de ingesta"}
          </h1>

          <p className="dashboard-user">
            {fuente.nombre} · {cliente.nombre}
          </p>
        </div>

        <button
          type="button"
          onClick={onVolver}
          className="secondary-button"
        >
          ← Volver al contexto
        </button>
      </header>


      {/* =====================================
          LECTURA PRINCIPAL
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Lectura principal
          </p>

          <h2>Evidencia recuperada</h2>

          <p>
            Resumen descriptivo de la información
            observada en esta ingesta.
          </p>
        </div>

        <div className="dashboard-cards">
          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Contenidos"
              ayuda={
                "Cantidad total de registros recuperados " +
                "y persistidos como evidencia en esta ingesta."
              }
            />

            <h3>{resumen.total_contenidos}</h3>

            <p>
              Registros recuperados como evidencia.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Actores"
              ayuda={
                "Autores únicos identificados entre los " +
                "contenidos recuperados. Un mismo autor puede " +
                "haber realizado más de una intervención."
              }
            />

            <h3>{resumen.actores_unicos}</h3>

            <p>
              Autores únicos identificados.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Comentarios"
              ayuda={
                "Comentarios principales publicados " +
                "directamente sobre la publicación."
              }
            />

            <h3>{resumen.comentarios}</h3>

            <p>
              Comentarios principales de la publicación.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Respuestas a comentarios"
              ayuda={
                "Respuestas publicadas en contestación a " +
                "otro comentario. No representan respuestas " +
                "a la consulta o encuesta."
              }
            />

            <h3>{resumen.respuestas}</h3>

            <p>
              Contestaciones realizadas sobre otros comentarios.
            </p>
          </article>
        </div>
      </section>
      
      {/* =====================================
          VISUALIZACIÓN DE RESULTADOS
          ===================================== */}

      <VisualizacionResultadosIngesta
        totalContenidos={resumen.total_contenidos}
        comentarios={resumen.comentarios}
        respuestas={resumen.respuestas}
        porcentajeTexto={calidad.porcentaje_texto_recuperado}
        porcentajeAutor={calidad.porcentaje_autor_identificado}
        porcentajeConfianza={calidad.porcentaje_confianza_alta}
        truncados={cobertura.truncados}
        actoresUnicos={resumen.actores_unicos}
        distribucionActividad={
          resultados.distribucion_actividad_actores
        }
      />

      {/* =====================================
          ANÁLISIS SEMÁNTICO
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Interpretación de la evidencia
          </p>

          <h2>Análisis semántico</h2>

          <p className="resultados-explicacion">
            Lectura estructurada del contenido recuperado.
            Los hallazgos se sustentan en evidencias concretas
            de esta ingesta y no representan por sí mismos
            personas, votos ni preferencias de la población.
          </p>
        </div>
        
        {resultadoSemantico && !cargandoSemantico && (
          <div style={{ marginTop: "1rem" }}>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "0.75rem",
                alignItems: "center",
              }}
            >
              <button
                type="button"
                className="secondary-button"
                onClick={ejecutarAnalisisSemantico}
                disabled={analizandoSemantico}
              >
                {analizandoSemantico
                  ? "Analizando nuevamente..."
                  : "Analizar nuevamente"}
              </button>

              {resultadoSemantico.resultado &&
                resultadoSemantico.estado !== "FALLIDO" && (
                  <button
                    type="button"
                    className="primary-button"
                    onClick={() =>
                      onAbrirInforme(resultadoSemantico)
                    }
                    disabled={analizandoSemantico}
                  >
                    Presentación e Informe
                  </button>
                )}
            </div>

            {analizandoSemantico && (
              <ProgresoAnalisisSemantico />
            )}
          </div>
        )}

        {cargandoSemantico && (
          <p>Cargando análisis semántico...</p>
        )}

        {!cargandoSemantico &&
          !resultadoSemantico &&
          !errorSemantico && (
            <div style={{ marginTop: "1.5rem" }}>
              <p>
                Esta captura todavía no fue analizada
                semánticamente.
              </p>

              <button
                type="button"
                className="primary-button"
                onClick={ejecutarAnalisisSemantico}
                disabled={analizandoSemantico}
              >
                {analizandoSemantico
                  ? "Analizando evidencia..."
                  : "Analizar evidencia"}
              </button>

              {analizandoSemantico && (
                <ProgresoAnalisisSemantico />
              )}
            </div>
          )}

        {errorSemantico && (
          <div style={{ marginTop: "1.5rem" }}>
            <p>{errorSemantico}</p>

            <button
              type="button"
              className="secondary-button"
              onClick={ejecutarAnalisisSemantico}
              disabled={analizandoSemantico}
            >
              {analizandoSemantico
                ? "Reintentando..."
                : "Reintentar análisis"}
            </button>
          </div>
        )}

        {resultadoSemantico?.estado === "FALLIDO" && (
          <p>
            El análisis semántico no pudo completarse.
            La evidencia descriptiva continúa disponible.
          </p>
        )}

        {resultadoSemantico?.estado === "PARCIAL" && (
          <p>
            El análisis disponible es parcial porque uno
            o más lotes no pudieron procesarse.
          </p>
        )}

        {resultadoSemantico?.resultado && (
          <>
            <div
              className="dashboard-cards"
              style={{ marginTop: "1.5rem" }}
            >
              <article className="dashboard-card">
                <span className="card-label">
                  Evidencia analizada
                </span>

                <h3>
                  {resultadoSemantico.total_contenidos}
                </h3>

                <p>
                  contenidos incluidos en la interpretación.
                </p>
              </article>

              <article className="dashboard-card">
                <span className="card-label">
                  Estado
                </span>

                <h3>
                  {resultadoSemantico.estado}
                </h3>

                <p>
                  Estado de la ejecución semántica.
                </p>
              </article>
            </div>

            <BloqueHallazgos
              titulo="Temas principales"
              descripcion={
                "Asuntos y conversaciones identificados " +
                "en la evidencia disponible."
              }
              hallazgos={
                resultadoSemantico.resultado.hallazgos.temas
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Entidades mencionadas"
              descripcion={
                "Personas, organizaciones u otras entidades " +
                "identificadas en los contenidos. Una mención " +
                "no implica apoyo, rechazo ni preferencia."
              }
              hallazgos={
                [
                  ...resultadoSemantico.resultado
                    .hallazgos.entidades,
                ].sort((a, b) =>
                  a.etiqueta.localeCompare(
                    b.etiqueta,
                    "es",
                  ),
                )
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Posturas expresadas"
              descripcion={
                "Posiciones expresadas explícitamente " +
                "en los contenidos analizados."
              }
              hallazgos={
                resultadoSemantico.resultado
                  .hallazgos.posturas_expresadas
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Tonos y sentimientos"
              descripcion={
                "Formas de expresión observadas en " +
                "la conversación."
              }
              hallazgos={
                resultadoSemantico.resultado
                  .hallazgos.tonos_sentimientos
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Intenciones comunicativas"
              descripcion={
                "Funciones comunicativas identificadas " +
                "en los mensajes."
              }
              hallazgos={
                resultadoSemantico.resultado
                  .hallazgos.intenciones_comunicativas
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Problemas, necesidades y demandas"
              descripcion={
                "Situaciones planteadas explícitamente " +
                "como problemas, necesidades o demandas."
              }
              hallazgos={
                resultadoSemantico.resultado
                  .hallazgos.problemas_necesidades_demandas
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />

            <BloqueHallazgos
              titulo="Patrones emergentes"
              descripcion={
                "Regularidades detectadas entre distintas " +
                "evidencias de la conversación."
              }
              hallazgos={
                resultadoSemantico.resultado
                  .hallazgos.patrones_emergentes
              }
              totalContenidos={
                resultadoSemantico.total_contenidos
              }              
            />
          </>
        )}
      </section>

      {/* =====================================
          ESTRUCTURA DE LA FUENTE
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Estructura de la fuente
          </p>

          <h2>Cómo se compone la conversación</h2>

          <p className="resultados-explicacion">
            Distribución técnica de los contenidos recuperados.
            Distingue comentarios principales de respuestas
            realizadas sobre otros comentarios.
          </p>
        </div>

        <div className="dashboard-cards">
          {distribucion_tipos.map((item) => (
            <article
              key={item.tipo}
              className="dashboard-card"
            >
              <IndicadorTitulo
                texto={etiquetaTipo(item.tipo)}
                ayuda={ayudaTipo(item.tipo)}
              />

              <h3>{item.cantidad}</h3>

              <p>
                {resumen.total_contenidos > 0
                  ? (
                      (
                        item.cantidad /
                        resumen.total_contenidos
                      ) * 100
                    ).toFixed(1)
                  : "0.0"}
                % del corpus
              </p>
            </article>
          ))}
        </div>
      </section>


      {/* =====================================
          INTERACCIONES VISIBLES
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Actividad observable
          </p>

          <h2>Interacciones visibles</h2>

          <p className="resultados-explicacion">
            Valores observados durante la extracción de la
            fuente. Se preservan como evidencia y todavía no
            se interpretan como una métrica específica de la
            plataforma.
          </p>
        </div>

        <div className="dashboard-cards">
          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Con dato visible"
              ayuda={
                "Cantidad de contenidos en los que el parser " +
                "recuperó algún valor visible asociado a " +
                "interacción."
              }
            />

            <h3>
              {interacciones.registros_con_dato_visible}
            </h3>

            <p>
              Registros con información observable de
              interacción.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Registros numéricos"
              ayuda={
                "Valores visibles que pudieron interpretarse " +
                "como números sin ambigüedad."
              }
            />

            <h3>
              {interacciones.registros_numericos}
            </h3>

            <p>
              Valores normalizados sin ambigüedad.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Total visible normalizado"
              ayuda={
                "Suma técnica de los valores visibles que " +
                "pudieron normalizarse como números. No debe " +
                "interpretarse automáticamente como reacciones, " +
                "likes u otra métrica específica."
              }
            />

            <h3>
              {interacciones.total_visible_normalizado}
            </h3>

            <p>
              Suma de valores numéricos observados.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Ambiguos"
              ayuda={
                "Registros cuyo valor visible contiene " +
                "información que no puede convertirse a número " +
                "con seguridad y por eso se excluye de la suma."
              }
            />

            <h3>
              {interacciones.registros_ambiguos}
            </h3>

            <p>
              Preservados, pero excluidos del cálculo numérico.
            </p>
          </article>
        </div>
      </section>


      {/* =====================================
          CALIDAD
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Calidad de evidencia
          </p>

          <h2>Cobertura de extracción</h2>

          <p className="resultados-explicacion">
            Indicadores técnicos que permiten conocer qué tan
            completa es la evidencia recuperada antes de
            realizar análisis posteriores.
          </p>
        </div>

        <div className="dashboard-cards">
          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Texto recuperado"
              ayuda={
                "Porcentaje de contenidos en los que se pudo " +
                "recuperar texto."
              }
            />

            <h3>
              {calidad.porcentaje_texto_recuperado}%
            </h3>

            <p>
              {calidad.con_texto} de{" "}
              {resumen.total_contenidos} registros.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Autor identificado"
              ayuda={
                "Porcentaje de contenidos en los que se pudo " +
                "recuperar un autor visible."
              }
            />

            <h3>
              {calidad.porcentaje_autor_identificado}%
            </h3>

            <p>
              {calidad.con_autor} de{" "}
              {resumen.total_contenidos} registros.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Confianza alta"
              ayuda={
                "Porcentaje de registros que el proceso de " +
                "extracción clasificó con confianza alta. " +
                "Describe la extracción, no el significado " +
                "del comentario."
              }
            />

            <h3>
              {calidad.porcentaje_confianza_alta}%
            </h3>

            <p>
              {calidad.confianza_alta} registros con
              confianza alta de extracción.
            </p>
          </article>


          <article className="dashboard-card">
            <IndicadorTitulo
              texto="Truncados"
              ayuda={
                "Contenidos en los que se detectó que el texto " +
                "recuperado podría no representar el contenido " +
                "completo visible en la fuente."
              }
            />

            <h3>{cobertura.truncados}</h3>

            <p>
              {cobertura.no_truncados} registros no
              presentan truncamiento detectado.
            </p>
          </article>
        </div>
      </section>


      {/* =====================================
          TRAZABILIDAD
          ===================================== */}

      <section className="dashboard-section">
        <div>
          <p className="dashboard-eyebrow">
            Trazabilidad
          </p>

          <h2>Datos de la ingesta</h2>

          <p>
            <strong>Archivo:</strong>{" "}
            {resultados.ingesta.archivo_nombre ??
              "Sin archivo asociado"}
          </p>

          <p>
            <strong>Método:</strong>{" "}
            {resultados.ingesta.metodo}
          </p>

          <p>
            <strong>Estado:</strong>{" "}
            {resultados.ingesta.estado}
          </p>

          <p>
            <strong>Parser:</strong>{" "}
            {resultados.ingesta.parser ??
              "No informado"}
            {resultados.ingesta.parser_version
              ? ` · ${resultados.ingesta.parser_version}`
              : ""}
          </p>

          <p>
            <strong>Fecha de captura:</strong>{" "}
            {new Date(
              resultados.ingesta.fecha_captura,
            ).toLocaleString()}
          </p>

          <p>
            <strong>Fechas normalizadas:</strong>{" "}
            {calidad.con_fecha_normalizada} de{" "}
            {resumen.total_contenidos}
          </p>
        </div>
      </section>


      {/* =====================================
          EVIDENCIA ORIGINAL
          ===================================== */}

      <ExploradorEvidencia
        contexto={contexto}
        ingesta={ingesta}
      />
    </div>
  );
}