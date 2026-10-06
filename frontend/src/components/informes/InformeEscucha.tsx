// frontend/src/components/informes/InformeEscucha.tsx


import "../../styles/informe-escucha.css";

import type {
  HallazgoSemanticoConsolidado,
  PresentacionSemantica,
  ResultadoSemanticoPersistido,
} from "../../api/resultadosIngesta";

type InformeEscuchaProps = {
  resultadoSemantico: ResultadoSemanticoPersistido;
  presentacion: PresentacionSemantica;
};

function ordenarPorEvidencia(hallazgos: HallazgoSemanticoConsolidado[]) {
  return [...hallazgos].sort(
    (a, b) => b.cantidad_evidencias - a.cantidad_evidencias,
  );
}

function textoEvidencias(cantidad: number) {
  return cantidad === 1 ? "1 evidencia" : `${cantidad} evidencias`;
}

function componenteActivo(presentacion: PresentacionSemantica, tipo: string) {
  return presentacion.plan_informe.componentes.some(
    (componente) => componente.tipo === tipo,
  );
}

const panelStyle = {
  border: "1px solid rgba(127,127,127,0.18)",
  borderRadius: "16px",
  padding: "1.15rem",
  background: "rgba(127,127,127,0.035)",
} as const;

const barTrackStyle = {
  width: "100%",
  height: "10px",
  background: "rgba(127,127,127,0.14)",
  borderRadius: "999px",
  overflow: "hidden",
} as const;

function EvidenciaOriginal({
  contenidoId,
  relacion,
  confianza,
  presentacion,
}: {
  contenidoId: string;
  relacion?: string;
  confianza?: number | null;
  presentacion: PresentacionSemantica;
}) {
  const original = presentacion.evidencias_originales?.[contenidoId];

  return (
    <div
      style={{
        borderLeft: "3px solid rgba(127,127,127,0.28)",
        paddingLeft: "0.8rem",
        marginBottom: "0.9rem",
      }}
    >
      <strong>{original?.autor || "Autor no disponible"}</strong>

      <p style={{ margin: "0.35rem 0", whiteSpace: "pre-wrap" }}>
        “{original?.texto || "Contenido original no disponible."}”
      </p>

      {relacion && (
        <div className="resultados-explicacion">
          Aporta evidencia a: {relacion}
        </div>
      )}

      <details style={{ marginTop: "0.3rem" }}>
        <summary
          className="resultados-explicacion"
          style={{ cursor: "pointer" }}
        >
          Detalles técnicos
        </summary>
        <div className="resultados-explicacion" style={{ marginTop: "0.25rem" }}>
          ID: {contenidoId}
          {confianza !== null && confianza !== undefined
            ? ` · confianza ${(confianza * 100).toFixed(0)}%`
            : ""}
        </div>
      </details>
    </div>
  );
}

function BarrasEvidencia({
  hallazgos,
  totalContenidos,
  presentacion,
}: {
  hallazgos: HallazgoSemanticoConsolidado[];
  totalContenidos: number;
  presentacion: PresentacionSemantica;
}) {

  return (
    <div>
      {hallazgos.map((hallazgo, index) => {
        const porcentajeSobreCaptura =
          totalContenidos > 0
            ? (hallazgo.cantidad_evidencias / totalContenidos) * 100
            : 0;
        const anchoVisual = Math.max(
          hallazgo.cantidad_evidencias > 0 ? 1.5 : 0,
          Math.min(porcentajeSobreCaptura, 100),
        );

        return (
          <div
            key={`${hallazgo.etiqueta}-${index}`}
            style={{ marginBottom: "1.15rem" }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-end",
                gap: "1rem",
                marginBottom: "0.4rem",
              }}
            >
              <div style={{ minWidth: 0 }}>
                <strong>{hallazgo.etiqueta}</strong>

                {hallazgo.descripcion && (
                  <div
                    className="resultados-explicacion"
                    style={{ marginTop: "0.2rem" }}
                  >
                    {hallazgo.descripcion}
                  </div>
                )}
              </div>

              <span style={{ whiteSpace: "nowrap", fontWeight: 700 }}>
                {hallazgo.cantidad_evidencias}/{totalContenidos}
              </span>
            </div>

            <div style={barTrackStyle}>
              <div
                style={{
                  width: `${anchoVisual}%`,
                  minWidth: hallazgo.cantidad_evidencias > 0 ? "5px" : "0",
                  height: "100%",
                  background: "currentColor",
                  borderRadius: "999px",
                  opacity: 0.72,
                }}
              />
            </div>

            <div
              className="resultados-explicacion"
              style={{ marginTop: "0.3rem" }}
            >
              {porcentajeSobreCaptura.toFixed(1)}% de los contenidos de la captura
              aportan evidencia a este hallazgo. Puede existir superposición con
              otros hallazgos.
            </div>

            {hallazgo.evidencias.length > 0 && (
              <details style={{ marginTop: "0.45rem" }}>
                <summary
                  className="resultados-explicacion"
                  style={{ cursor: "pointer" }}
                >
                  Ver trazabilidad ({hallazgo.evidencias.length})
                </summary>

                <div style={{ marginTop: "0.55rem", paddingLeft: "0.75rem" }}>
                  {hallazgo.evidencias.map((evidencia, evidenciaIndex) => (
                    <EvidenciaOriginal
                      key={`${evidencia.contenido_id}-${evidenciaIndex}`}
                      contenidoId={evidencia.contenido_id}
                      relacion={evidencia.relacion}
                      confianza={evidencia.confianza}
                      presentacion={presentacion}
                    />
                  ))}
                </div>
              </details>
            )}
          </div>
        );
      })}
    </div>
  );
}

function Emergente({
  hallazgo,
  presentacion,
}: {
  hallazgo: HallazgoSemanticoConsolidado;
  presentacion: PresentacionSemantica;
}) {
  return (
    <article style={panelStyle}>
      <div
        style={{
          fontSize: "0.75rem",
          letterSpacing: "0.08em",
          textTransform: "uppercase",
          opacity: 0.65,
          marginBottom: "0.55rem",
        }}
      >
        Señal emergente
      </div>

      <h3 style={{ marginTop: 0 }}>{hallazgo.etiqueta}</h3>

      {hallazgo.descripcion && <p>{hallazgo.descripcion}</p>}

      <p className="resultados-explicacion" style={{ marginBottom: 0 }}>
        {textoEvidencias(hallazgo.cantidad_evidencias)}
      </p>

      {hallazgo.evidencias.length > 0 && (
        <details style={{ marginTop: "0.65rem" }}>
          <summary style={{ cursor: "pointer" }}>
            Ver evidencia asociada
          </summary>

          <div style={{ marginTop: "0.65rem" }}>
            {hallazgo.evidencias.map((evidencia, index) => (
              <EvidenciaOriginal
                key={`${evidencia.contenido_id}-${index}`}
                contenidoId={evidencia.contenido_id}
                relacion={evidencia.relacion}
                confianza={evidencia.confianza}
                presentacion={presentacion}
              />
            ))}
          </div>
        </details>
      )}
    </article>
  );
}

export function InformeEscucha({
  resultadoSemantico,
  presentacion,
}: InformeEscuchaProps) {
  if (!resultadoSemantico.resultado) {
    return null;
  }

  const resultado = resultadoSemantico.resultado;
  const hallazgos = resultado.hallazgos;
  const plan = presentacion.plan_informe;
  const contextual = presentacion.resultado_contextual;
  const lecturaAnalitica = presentacion.lectura_analitica;

  const temas = ordenarPorEvidencia(hallazgos.temas ?? []);
  const posturas = ordenarPorEvidencia(hallazgos.posturas_expresadas ?? []);
  const problemas = ordenarPorEvidencia(
    hallazgos.problemas_necesidades_demandas ?? [],
  );
  const emergentes = ordenarPorEvidencia(
    hallazgos.patrones_emergentes ?? [],
  );

  const esDistribucionCategorica =
    plan.tipo_principal === "DISTRIBUCION_CATEGORICA";

  const esOpinionAbierta =
    plan.tipo_principal === "OPINION_ABIERTA";

  const tipoAnalisis = esDistribucionCategorica
    ? "Consulta categórica"
    : esOpinionAbierta
      ? "Opinión abierta"
      : "Escucha exploratoria";

  return (
    <div className="informe-escucha">
      {/* =====================================================
          CONTEXTO
      ===================================================== */}
      <section className="dashboard-section">
        <p className="dashboard-eyebrow">DATOS · Informe de escucha</p>

        <h2 style={{ marginBottom: "0.35rem" }}>Resultado de la escucha</h2>

        <p className="resultados-explicacion" style={{ marginTop: 0 }}>
          Lectura estructurada de la evidencia recuperada y de su relación
          con el Marco de análisis.
        </p>

        <div className="informe-escucha__resumen">
          <div className="informe-escucha__metrica">
            <span className="card-label">Contenidos</span>

            <div className="informe-escucha__metrica-valor">
              {resultadoSemantico.total_contenidos}
            </div>

            <div className="resultados-explicacion">analizados</div>
          </div>

          <div className="informe-escucha__metrica">
            <span className="card-label">Cobertura contextual</span>

            <div className="informe-escucha__metrica-valor">
              {contextual.total_elegibles}
            </div>

            <div className="resultados-explicacion">evaluados</div>
          </div>

          <div className="informe-escucha__metrica">
            <span className="card-label">Tipo de análisis</span>

            <div className="informe-escucha__metrica-valor informe-escucha__metrica-valor--texto">
              {tipoAnalisis}
            </div>
          </div>
        </div>

        {presentacion.marco_analisis && (
          <details className="informe-escucha__marco">
            <summary style={{ cursor: "pointer", fontWeight: 700 }}>
              Ver Marco de análisis
            </summary>

            <p style={{ marginBottom: 0, marginTop: "0.8rem" }}>
              {presentacion.marco_analisis}
            </p>
          </details>
        )}
      </section>

      {/* =====================================================
          APERTURA EJECUTIVA
      ===================================================== */}
      {(lecturaAnalitica?.sintesis_general?.trim() ||
        presentacion.sintesis?.trim()) && (
        <section className="dashboard-section informe-escucha__apertura">
          <p className="dashboard-eyebrow">
            {esDistribucionCategorica
              ? "Lectura de la conversación"
              : "Lectura de la escucha"}
          </p>

          <h2>
            {esDistribucionCategorica
              ? "Qué muestra la conversación"
              : "Qué está mostrando esta escucha"}
          </h2>

          <div className="informe-escucha__lectura-principal">
            <p>
              {lecturaAnalitica?.sintesis_general?.trim() ||
                presentacion.sintesis}
            </p>
          </div>
        </section>
      )}

      {/* =====================================================
          CUERPO PRINCIPAL DEL INFORME
          La jerarquía depende del PlanInformeContextual.
      ===================================================== */}

      {/* =====================================================
          RESPUESTA DIRECTA AL MARCO · DISTRIBUCIÓN CATEGÓRICA
          En consultas categóricas, la distribución es parte
          principal de la respuesta.
      ===================================================== */}
      {esDistribucionCategorica &&
        componenteActivo(presentacion, "DISTRIBUCION_CATEGORICA") &&
        contextual.opciones.length > 0 && (
          <section
            className="dashboard-section"
            style={{ marginTop: "1.6rem" }}
          >
            <p className="dashboard-eyebrow">Respuesta al Marco</p>
            <h2>Distribución de respuestas</h2>

            <p className="resultados-explicacion">
              Se clasificaron {contextual.total_clasificable} contenidos
              entre las opciones definidas por el Marco.
            </p>

            <div style={{ ...panelStyle, marginTop: "1rem" }}>
              {contextual.opciones.map((opcion, index) => {
                const porcentaje = opcion.proporcion * 100;

                return (
                  <div
                    key={`${opcion.etiqueta}-${index}`}
                    style={{ marginBottom: "1.15rem" }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        gap: "1rem",
                        marginBottom: "0.4rem",
                      }}
                    >
                      <strong>{opcion.etiqueta}</strong>

                      <span style={{ whiteSpace: "nowrap" }}>
                        {opcion.cantidad} · {porcentaje.toFixed(1)}%
                      </span>
                    </div>

                    <div style={barTrackStyle}>
                      <div
                        style={{
                          width: `${Math.min(porcentaje, 100)}%`,
                          minWidth: opcion.cantidad > 0 ? "5px" : "0",
                          height: "100%",
                          background: "currentColor",
                          borderRadius: "999px",
                          opacity: 0.72,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <p
              className="resultados-explicacion"
              style={{ marginTop: "0.8rem" }}
            >
              Los porcentajes se calculan sobre los contenidos clasificables
              según las opciones del Marco. Describen esta captura y no
              constituyen por sí mismos una estimación de población.
            </p>
          </section>
        )}

      {/* =====================================================
          CLAVES DEL ANÁLISIS
          La lectura global pasa a formar parte del cuerpo
          principal del informe.
      ===================================================== */}
      {lecturaAnalitica?.conclusiones.length ? (
        <section
          className="dashboard-section informe-escucha__seccion-principal"
          style={{ marginTop: "1.6rem" }}
        >
          <p className="dashboard-eyebrow">Claves del análisis</p>
          <h2>Qué explica esta lectura</h2>

          <p className="resultados-explicacion">
            Principales conclusiones construidas a partir de la evidencia
            analizada, con acceso a los contenidos que sostienen cada lectura.
          </p>

          <div className="informe-escucha__grid informe-escucha__grid--vertical">
            {lecturaAnalitica.conclusiones.map((item, index) => (
              <article
                key={`${item.titulo}-${index}`}
                className="informe-escucha__card informe-escucha__clave"
              >
                <strong>{item.titulo}</strong>

                <p>{item.conclusion}</p>

                {item.contenido_ids.length > 0 && (
                  <details className="informe-escucha__evidencia-toggle">
                    <summary className="resultados-explicacion">
                      Ver evidencia asociada ({item.contenido_ids.length})
                    </summary>

                    <div className="informe-escucha__evidencia-lista">
                      {item.contenido_ids.map((contenidoId) => (
                        <EvidenciaOriginal
                          key={contenidoId}
                          contenidoId={contenidoId}
                          presentacion={presentacion}
                        />
                      ))}
                    </div>
                  </details>
                )}
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {/* =====================================================
          ARGUMENTOS
      ===================================================== */}
      {lecturaAnalitica?.argumentos.length ? (
        <section
          className="dashboard-section informe-escucha__seccion-principal"
          style={{ marginTop: "1.6rem" }}
        >
          <p className="dashboard-eyebrow">Argumentos presentes</p>
          <h2>Cómo se sostienen las distintas posiciones</h2>

          <p className="resultados-explicacion">
            Argumentos expresados en la conversación que ayudan a comprender
            las razones presentes detrás de las distintas posiciones.
          </p>

          <div className="informe-escucha__grid">
            {lecturaAnalitica.argumentos.map((item, index) => (
              <article
                key={`${item.tema}-${item.posicion}-${index}`}
                className="informe-escucha__card"
              >
                <div className="informe-escucha__tema">
                  {item.tema}
                </div>

                <strong>{item.posicion}</strong>

                <p>{item.argumento}</p>

                {item.contenido_ids.length > 0 && (
                  <details className="informe-escucha__evidencia-toggle">
                    <summary className="resultados-explicacion">
                      Ver evidencia ({item.contenido_ids.length})
                    </summary>

                    <div className="informe-escucha__evidencia-lista">
                      {item.contenido_ids.map((contenidoId) => (
                        <EvidenciaOriginal
                          key={contenidoId}
                          contenidoId={contenidoId}
                          presentacion={presentacion}
                        />
                      ))}
                    </div>
                  </details>
                )}
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {/* =====================================================
          TENSIONES
      ===================================================== */}
      {lecturaAnalitica?.tensiones.length ? (
        <section
          className="dashboard-section informe-escucha__seccion-principal"
          style={{ marginTop: "1.6rem" }}
        >
          <p className="dashboard-eyebrow">Tensiones y contrapuntos</p>
          <h2>Dónde se concentra el conflicto</h2>

          <p className="resultados-explicacion">
            Contraposiciones detectadas entre argumentos, intereses o formas
            de interpretar el tema dentro de la conversación analizada.
          </p>

          <div className="informe-escucha__grid">
            {lecturaAnalitica.tensiones.map((item, index) => (
              <article
                key={`${item.titulo}-${index}`}
                className="informe-escucha__card informe-escucha__tension"
              >
                <strong>{item.titulo}</strong>

                <p>{item.descripcion}</p>

                {item.contenido_ids.length > 0 && (
                  <details className="informe-escucha__evidencia-toggle">
                    <summary className="resultados-explicacion">
                      Ver evidencia asociada ({item.contenido_ids.length})
                    </summary>

                    <div className="informe-escucha__evidencia-lista">
                      {item.contenido_ids.map((contenidoId) => (
                        <EvidenciaOriginal
                          key={contenidoId}
                          contenidoId={contenidoId}
                          presentacion={presentacion}
                        />
                      ))}
                    </div>
                  </details>
                )}
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {/* =====================================================
          COMPATIBILIDAD
          Resultados históricos sin lectura_analitica persistida.
      ===================================================== */}
      {!lecturaAnalitica && (
        <section
          className="dashboard-section"
          style={{ marginTop: "1.6rem" }}
        >
          <p className="dashboard-eyebrow">Lectura del análisis</p>
          <h2>Principales conclusiones</h2>

          <div className="informe-escucha__card">
            {presentacion.conclusiones?.length > 0 ? (
              presentacion.conclusiones.map((item, index) => (
                <div
                  key={`${item.tema}-${index}`}
                  style={{
                    paddingBottom:
                      index < presentacion.conclusiones.length - 1
                        ? "1rem"
                        : 0,
                    marginBottom:
                      index < presentacion.conclusiones.length - 1
                        ? "1rem"
                        : 0,
                    borderBottom:
                      index < presentacion.conclusiones.length - 1
                        ? "1px solid rgba(127,127,127,0.16)"
                        : "none",
                  }}
                >
                  <strong>{item.tema}</strong>

                  <p style={{ margin: "0.4rem 0 0", lineHeight: 1.6 }}>
                    {item.conclusion}
                  </p>
                </div>
              ))
            ) : (
              <p style={{ margin: 0 }}>
                No hay una lectura analítica disponible para esta captura.
              </p>
            )}
          </div>
        </section>
      )}

      {/* =====================================================
          QUÉ MÁS APARECIÓ
          Capa secundaria del informe.
      ===================================================== */}
      {((esOpinionAbierta &&
        componenteActivo(presentacion, "MAPA_POSICIONES") &&
        posturas.length > 0) ||
        (problemas.length > 0 &&
          componenteActivo(presentacion, "PROBLEMAS_NECESIDADES")) ||
        (emergentes.length > 0 &&
          componenteActivo(presentacion, "EMERGENTES")) ||
        temas.length > 0) && (
        <section
          className="dashboard-section informe-escucha__secundaria"
          style={{ marginTop: "1.6rem" }}
        >
          <p className="dashboard-eyebrow">Contexto complementario</p>
          <h2>Qué más apareció en la conversación</h2>

          <p className="resultados-explicacion">
            Señales complementarias que amplían el contexto de la escucha.
            No sustituyen las conclusiones principales ni deben interpretarse
            automáticamente como proporciones de personas o población.
          </p>

          {/* Posturas observadas */}
          {esOpinionAbierta &&
            componenteActivo(presentacion, "MAPA_POSICIONES") &&
            posturas.length > 0 && (
              <div className="informe-escucha__bloque">
                <h3>Posturas observadas</h3>

                <p className="resultados-explicacion">
                  Las barras comparan evidencias asociadas a cada postura.
                  Un mismo contenido puede aportar a más de un hallazgo.
                </p>

                <div className="informe-escucha__card">
                  <BarrasEvidencia
                    hallazgos={posturas.slice(0, 5)}
                    totalContenidos={resultadoSemantico.total_contenidos}
                    presentacion={presentacion}
                  />

                  {posturas.length > 5 && (
                    <p
                      className="resultados-explicacion"
                      style={{ marginBottom: 0 }}
                    >
                      + {posturas.length - 5} posturas adicionales disponibles
                      en la trazabilidad del análisis.
                    </p>
                  )}
                </div>
              </div>
            )}

          {/* Problemas / necesidades / demandas */}
          {problemas.length > 0 &&
            componenteActivo(presentacion, "PROBLEMAS_NECESIDADES") && (
              <div className="informe-escucha__bloque">
                <h3>Problemas, necesidades y demandas</h3>

                <p className="resultados-explicacion">
                  Presencia de problemas, necesidades y demandas detectados
                  en la evidencia, sin convertirlos en proporciones
                  poblacionales.
                </p>

                <div className="informe-escucha__card">
                  <BarrasEvidencia
                    hallazgos={problemas.slice(0, 5)}
                    totalContenidos={resultadoSemantico.total_contenidos}
                    presentacion={presentacion}
                  />

                  {problemas.length > 5 && (
                    <p
                      className="resultados-explicacion"
                      style={{ marginBottom: 0 }}
                    >
                      + {problemas.length - 5} problemas, necesidades o
                      demandas adicionales detectados.
                    </p>
                  )}
                </div>
              </div>
            )}

          {/* Señales emergentes */}
          {emergentes.length > 0 &&
            componenteActivo(presentacion, "EMERGENTES") && (
              <div className="informe-escucha__bloque">
                <h3>Señales emergentes</h3>

                <p className="resultados-explicacion">
                  Patrones y relaciones detectados que aportan información
                  adicional a la lectura principal.
                </p>

                <div className="informe-escucha__grid">
                  {emergentes.map((hallazgo, index) => (
                    <Emergente
                      key={`${hallazgo.etiqueta}-${index}`}
                      hallazgo={hallazgo}
                      presentacion={presentacion}
                    />
                  ))}
                </div>
              </div>
            )}

          {/* Temas dominantes */}
          {temas.length > 0 && (
            <div className="informe-escucha__bloque">
              <h3>Temas dominantes</h3>

              <p className="resultados-explicacion">
                Indican de qué se habló y funcionan como contexto del análisis,
                no como conclusiones independientes.
              </p>

              <div className="informe-escucha__temas">
                {temas.slice(0, 6).map((hallazgo, index) => (
                  <span
                    key={`${hallazgo.etiqueta}-${index}`}
                    className="informe-escucha__tema-chip"
                  >
                    <span>{hallazgo.etiqueta}</span>
                    <strong>{hallazgo.cantidad_evidencias}</strong>
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {/* =====================================================
          ADVERTENCIAS Y ALCANCE
      ===================================================== */}
      <section
        className="dashboard-section informe-escucha__alcance-seccion"
        style={{ marginTop: "1.6rem" }}
      >
        <p className="dashboard-eyebrow">Alcance de la lectura</p>
        <h2>Cómo interpretar estos resultados</h2>

        {lecturaAnalitica?.advertencias.length ? (
          <details className="informe-escucha__advertencias">
            <summary>
              Advertencias para interpretar la conversación
            </summary>

            <div className="informe-escucha__advertencias-contenido">
              {lecturaAnalitica.advertencias.map((item, index) => (
                <div key={`${item.titulo}-${index}`}>
                  <strong>{item.titulo}</strong>

                  <p className="resultados-explicacion">
                    {item.descripcion}
                  </p>
                </div>
              ))}
            </div>
          </details>
        ) : null}

        <div className="informe-escucha__alcance">
          <strong>Alcance metodológico</strong>

          <p className="resultados-explicacion">
            {esOpinionAbierta
              ? "Estos resultados describen la evidencia disponible en esta captura. Los hallazgos pueden superponerse y sus conteos expresan evidencias asociadas, no personas únicas ni una estimación representativa de la población."
              : esDistribucionCategorica
                ? "Estos resultados describen esta captura. Los porcentajes se calculan sobre los contenidos clasificables según las opciones definidas por el Marco y no constituyen por sí mismos una estimación de población."
                : "Estos resultados describen exclusivamente la evidencia disponible en esta captura y deben interpretarse dentro del Marco de análisis definido."}
          </p>
        </div>
      </section>
      {/* =====================================================
          METODOLOGÍA
      ===================================================== */}
      <section className="dashboard-section informe-escucha__metodologia">
        <p className="dashboard-eyebrow">06 · Evidencia y metodología</p>
        <h2>Cómo leer este informe</h2>

        <details className="informe-escucha__card">
          <summary className="informe-escucha__details-summary">
            Ver metodología y criterios de lectura
          </summary>

          <div className="informe-escucha__metodologia-contenido">
            <p>
              Este informe se construye sobre{" "}
              <strong>{resultadoSemantico.total_contenidos}</strong>{" "}
              contenidos recuperados en la captura.
            </p>

            <p>
              El Marco de análisis orienta la interpretación contextual,
              mientras que el análisis semántico de la evidencia permanece
              independiente.
            </p>

            {esOpinionAbierta && (
              <p>
                En una escucha abierta, un mismo contenido puede aportar
                evidencia a más de un hallazgo. Por ese motivo los conteos
                mostrados no representan porcentajes de personas ni de
                población.
              </p>
            )}

            {esDistribucionCategorica && (
              <p>
                En la distribución categórica, los porcentajes se calculan
                sobre los contenidos clasificables según las opciones
                definidas por el Marco.
              </p>
            )}

            <p>
              Cada hallazgo conserva los identificadores y la relación de
              sus evidencias para mantener la trazabilidad hacia los
              contenidos analizados.
            </p>
          </div>
        </details>
      </section>
    </div>
  );
}