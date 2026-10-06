// frontend\src\components\informes\GraficosSemanticos.tsx

import type {
  ResultadoSemanticoPersistido,
  HallazgoSemanticoConsolidado,
  PresentacionSemantica,
} from "../../api/resultadosIngesta";

type GraficosSemanticosProps = {
  resultadoSemantico: ResultadoSemanticoPersistido;
  presentacion: PresentacionSemantica;
};

function porcentaje(cantidad: number, total: number): number {
  if (total <= 0) {
    return 0;
  }

  return (cantidad / total) * 100;
}

function Barra({
  hallazgo,
  total,
}: {
  hallazgo: HallazgoSemanticoConsolidado;
  total: number;
}) {
  const valor = porcentaje(hallazgo.cantidad_evidencias, total);

  return (
    <div style={{ marginBottom: "1rem" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: "1rem",
          marginBottom: "0.35rem",
        }}
      >
        <strong>{hallazgo.etiqueta}</strong>

        <span style={{ whiteSpace: "nowrap" }}>
          {hallazgo.cantidad_evidencias} · {valor.toFixed(1)}%
        </span>
      </div>

      <div
        style={{
          width: "100%",
          height: "10px",
          background: "rgba(127,127,127,0.16)",
          borderRadius: "999px",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${Math.min(valor, 100)}%`,
            minWidth: hallazgo.cantidad_evidencias > 0 ? "4px" : "0",
            height: "100%",
            background: "currentColor",
            borderRadius: "999px",
            opacity: 0.75,
          }}
        />
      </div>
    </div>
  );
}

function ordenarPorEvidencia(hallazgos: HallazgoSemanticoConsolidado[]) {
  return [...hallazgos].sort(
    (a, b) => b.cantidad_evidencias - a.cantidad_evidencias,
  );
}

export function GraficosSemanticos({
  resultadoSemantico,
  presentacion,
}: GraficosSemanticosProps) {
  if (!resultadoSemantico?.resultado) {
    return null;
  }

  const resultado = resultadoSemantico.resultado;
  const hallazgos = resultado.hallazgos;
  const total = resultadoSemantico.total_contenidos;

  const temas = ordenarPorEvidencia(hallazgos.temas ?? []);

  const posturas = ordenarPorEvidencia(hallazgos.posturas_expresadas ?? []);

  const problemas = ordenarPorEvidencia(
    hallazgos.problemas_necesidades_demandas ?? [],
  );

  const patrones = ordenarPorEvidencia(hallazgos.patrones_emergentes ?? []);

  const resultadoContextual = presentacion.resultado_contextual;

  return (
    <>
      {resultadoContextual.opciones.length > 0 && (
        <section className="dashboard-section">
          <p className="dashboard-eyebrow">
            Resultado de la consulta
          </p>

          <h2>Respuestas identificadas</h2>

          {presentacion.marco_analisis && (
            <div
              className="dashboard-card"
              style={{ marginTop: "1rem", marginBottom: "1.25rem" }}
            >
              <span className="card-label">
                Marco de análisis
              </span>

              <p
                style={{
                  marginTop: "0.5rem",
                  marginBottom: 0,
                  fontWeight: 600,
                }}
              >
                {presentacion.marco_analisis}
              </p>
            </div>
          )}
          
          <p className="resultados-explicacion">
            Se identificaron{" "}
            {resultadoContextual.total_clasificable} contenidos
            con una respuesta clasificable entre las opciones
            planteadas en el Marco de análisis.
          </p>

          <p className="resultados-explicacion">
            Esta distribución describe únicamente la evidencia
            recuperada en esta captura y no representa una estimación
            de la población.
          </p>

          <div
            className="dashboard-card"
            style={{ marginTop: "1.25rem" }}
          >
            {resultadoContextual.opciones.map((opcion) => (
              <div
                key={opcion.etiqueta}
                style={{
                  marginBottom: "1rem",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: "1rem",
                    marginBottom: "0.35rem",
                  }}
                >
                  <strong>{opcion.etiqueta}</strong>

                  <span>
                    {opcion.cantidad} ·{" "}
                    {(opcion.proporcion * 100).toFixed(1)}%
                  </span>
                </div>

                <div
                  style={{
                    width: "100%",
                    height: "10px",
                    background: "rgba(127,127,127,0.16)",
                    borderRadius: "999px",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${Math.min(
                        opcion.proporcion * 100,
                        100,
                      )}%`,
                      minWidth:
                        opcion.cantidad > 0 ? "4px" : "0",
                      height: "100%",
                      background: "currentColor",
                      borderRadius: "999px",
                      opacity: 0.75,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          <p
            className="resultados-explicacion"
            style={{ marginTop: "1rem" }}
          >
            {resultadoContextual.total_elegibles} contenidos fueron
            evaluados para esta interpretación contextual.{" "}
            {resultadoContextual.cantidad_responde_no_clasificable}{" "}
            respondieron a la consulta pero no pudieron asignarse a
            una única opción, y{" "}
            {resultadoContextual.cantidad_no_responde} no constituyen
            una respuesta a la consulta.
          </p>
        </section>
      )}      
      {/* ------------------------------------------------
          QUÉ ESTÁ PASANDO
      ------------------------------------------------ */}

      <section className="dashboard-section" style={{ marginTop: "1.5rem" }}>
        <p className="dashboard-eyebrow">Lectura general</p>

        <h2>¿Qué está pasando?</h2>

        <p className="resultados-explicacion">
          Estos son los temas que aparecen con mayor presencia en la evidencia
          analizada. Un mismo contenido puede estar relacionado con más de un
          tema.
        </p>

        <div className="dashboard-card" style={{ marginTop: "1.25rem" }}>
          {temas.length === 0 ? (
            <p>
              No se identificaron temas suficientes para mostrar en esta
              captura.
            </p>
          ) : (
            temas
              .slice(0, 6)
              .map((hallazgo, index) => (
                <Barra
                  key={`${hallazgo.etiqueta}-${index}`}
                  hallazgo={hallazgo}
                  total={total}
                />
              ))
          )}
        </div>
      </section>

      {/* ------------------------------------------------
          QUÉ SE ESTÁ EXPRESANDO
      ------------------------------------------------ */}

      {posturas.length > 0 && (
        <section className="dashboard-section" style={{ marginTop: "1.5rem" }}>
          <p className="dashboard-eyebrow">Expresiones observadas</p>

          <h2>¿Qué dice la gente?</h2>

          <p className="resultados-explicacion">
            Estas son expresiones y posturas que aparecen de manera explícita en
            los contenidos. No deben interpretarse como una medición
            representativa de toda la población.
          </p>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
              gap: "0.75rem",
              marginTop: "1.25rem",
            }}
          >
            {posturas.map((hallazgo, index) => (
              <article
                key={`${hallazgo.etiqueta}-${index}`}
                className="dashboard-card"
              >
                <strong>{hallazgo.etiqueta}</strong>

                <p style={{ marginBottom: 0 }}>
                  {hallazgo.cantidad_evidencias}{" "}
                  {hallazgo.cantidad_evidencias === 1
                    ? "evidencia"
                    : "evidencias"}
                  {" · "}
                  {porcentaje(hallazgo.cantidad_evidencias, total).toFixed(1)}%
                </p>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* ------------------------------------------------
          ESCUCHA: TEMAS QUE REQUIEREN ATENCIÓN
      ------------------------------------------------ */}

      {(problemas.length > 0 || patrones.length > 0) && (
        <section className="dashboard-section" style={{ marginTop: "1.5rem" }}>
          <p className="dashboard-eyebrow">Escucha</p>

          <h2>Temas que requieren atención</h2>

          <p className="resultados-explicacion">
            DATOS encontró además cuestiones, necesidades o patrones que
            surgieron en la conversación y que conviene no perder de vista.
          </p>

          {problemas.length > 0 && (
            <div style={{ marginTop: "1.25rem" }}>
              <h3>Problemas, necesidades y demandas</h3>

              <div className="dashboard-cards">
                {problemas.map((hallazgo, index) => (
                  <article
                    key={`${hallazgo.etiqueta}-${index}`}
                    className="dashboard-card"
                  >
                    <strong>{hallazgo.etiqueta}</strong>

                    <p>
                      {hallazgo.cantidad_evidencias}{" "}
                      {hallazgo.cantidad_evidencias === 1
                        ? "evidencia"
                        : "evidencias"}
                    </p>
                  </article>
                ))}
              </div>
            </div>
          )}

          {patrones.length > 0 && (
            <div style={{ marginTop: "1.5rem" }}>
              <h3>Otros patrones detectados</h3>

              <div className="dashboard-cards">
                {patrones.map((hallazgo, index) => (
                  <article
                    key={`${hallazgo.etiqueta}-${index}`}
                    className="dashboard-card"
                  >
                    <strong>{hallazgo.etiqueta}</strong>

                    <p>
                      {hallazgo.cantidad_evidencias}{" "}
                      {hallazgo.cantidad_evidencias === 1
                        ? "evidencia"
                        : "evidencias"}
                    </p>
                  </article>
                ))}
              </div>
            </div>
          )}
        </section>
      )}
    </>
  );
}
