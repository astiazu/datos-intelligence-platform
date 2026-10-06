// frontend\src\components\informes\InformeContextoInicial.tsx

import type {
  ContextoInicialProyecto,
  FuenteContextoProyecto,
  HallazgoContextoProyecto,
} from "../../api/contextoInicialProyecto";

type InformeContextoInicialProps = {
  contexto: ContextoInicialProyecto;
  fuentes: FuenteContextoProyecto[];
  hallazgos: HallazgoContextoProyecto[];
};

export function InformeContextoInicial({
  contexto,
  fuentes,
  hallazgos,
}: InformeContextoInicialProps) {
  const informe = contexto.informe_estructurado;

  if (!informe) {
    return (
      <section className="dashboard-section">
        <h2>Informe inicial T0</h2>

        <p>
          El contexto inicial todavía no tiene un informe
          estructurado disponible.
        </p>
      </section>
    );
  }

  return (
    <article>
      <section className="dashboard-section">
        <p className="dashboard-eyebrow">
          Estado de conocimiento · T0
        </p>

        <h1>{contexto.objeto_analisis}</h1>

        {contexto.ambito && (
          <p>
            <strong>Ámbito:</strong> {contexto.ambito}
          </p>
        )}

        <div
          style={{
            display: "flex",
            gap: "24px",
            flexWrap: "wrap",
            marginTop: "16px",
          }}
        >
          <span>
            <strong>Estado:</strong> {contexto.estado}
          </span>

          <span>
            <strong>Fuentes:</strong> {fuentes.length}
          </span>

          <span>
            <strong>Hallazgos:</strong> {hallazgos.length}
          </span>

          <span>
            <strong>Fecha T0:</strong>{" "}
            {new Date(contexto.creado_en).toLocaleDateString(
              "es-AR"
            )}
          </span>
        </div>
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p className="dashboard-eyebrow">
          Síntesis ejecutiva
        </p>

        <h2>Estado inicial de conocimiento</h2>

        <p
          style={{
            maxWidth: "950px",
            lineHeight: 1.7,
            whiteSpace: "pre-wrap",
          }}
        >
          {informe.sintesis}
        </p>
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p className="dashboard-eyebrow">
          Lectura analítica
        </p>

        <h2>Dimensiones observadas</h2>

        <p style={{ opacity: 0.75 }}>
          Dimensiones que emergen de la evidencia disponible
          en relación con el marco de análisis del proyecto.
        </p>

        <div
          className="dashboard-cards"
          style={{ marginTop: "20px" }}
        >
          {informe.dimensiones.map((dimension, index) => (
            <article
              key={`${dimension.nombre}-${index}`}
              className="dashboard-card"
            >
              <span className="card-label">
                Dimensión {index + 1}
              </span>

              <h3>{dimension.nombre}</h3>

              <p>{dimension.estado_conocimiento}</p>

              {dimension.evidencias.length > 0 && (
                <div style={{ marginTop: "20px" }}>
                  <strong>Evidencias</strong>

                  <ul>
                    {dimension.evidencias.map(
                      (evidencia, evidenciaIndex) => (
                        <li
                          key={`${dimension.nombre}-evidencia-${evidenciaIndex}`}
                          style={{ marginTop: "8px" }}
                        >
                          {evidencia}
                        </li>
                      )
                    )}
                  </ul>
                </div>
              )}

              {dimension.limites.length > 0 && (
                <div style={{ marginTop: "20px" }}>
                  <strong>Límites del conocimiento</strong>

                  <ul>
                    {dimension.limites.map(
                      (limite, limiteIndex) => (
                        <li
                          key={`${dimension.nombre}-limite-${limiteIndex}`}
                          style={{ marginTop: "8px" }}
                        >
                          {limite}
                        </li>
                      )
                    )}
                  </ul>
                </div>
              )}
            </article>
          ))}
        </div>
      </section>

      {informe.tensiones_contradicciones.length > 0 && (
        <section
          className="dashboard-section"
          style={{ marginTop: "24px" }}
        >
          <p className="dashboard-eyebrow">
            Lectura crítica
          </p>

          <h2>Tensiones y contradicciones</h2>

          <ul>
            {informe.tensiones_contradicciones.map(
              (tension, index) => (
                <li
                  key={`tension-${index}`}
                  style={{ marginTop: "8px" }}
                >
                  {tension}
                </li>
              )
            )}
          </ul>
        </section>
      )}

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p className="dashboard-eyebrow">
          Cobertura del conocimiento
        </p>

        <h2>Vacíos identificados</h2>

        {informe.vacios.length > 0 ? (
          <ul>
            {informe.vacios.map((vacio, index) => (
              <li
                key={`vacio-${index}`}
                style={{ marginTop: "8px" }}
              >
                {vacio}
              </li>
            ))}
          </ul>
        ) : (
          <p>
            No se identificaron vacíos relevantes en esta
            generación.
          </p>
        )}
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p className="dashboard-eyebrow">
          Criterios de lectura
        </p>

        <h2>Advertencias</h2>

        {informe.advertencias.length > 0 ? (
          <ul>
            {informe.advertencias.map(
              (advertencia, index) => (
                <li
                  key={`advertencia-${index}`}
                  style={{ marginTop: "8px" }}
                >
                  {advertencia}
                </li>
              )
            )}
          </ul>
        ) : (
          <p>
            No existen advertencias adicionales para este
            estado de conocimiento.
          </p>
        )}
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p className="dashboard-eyebrow">
          Trazabilidad
        </p>

        <h2>Base documental de T0</h2>

        <p>
          Este estado inicial se construyó a partir de{" "}
          <strong>{fuentes.length} fuentes documentales</strong>{" "}
          y{" "}
          <strong>{hallazgos.length} hallazgos validados</strong>.
        </p>

        <p style={{ opacity: 0.75 }}>
          Las afirmaciones del informe deben interpretarse
          dentro de los límites de esta evidencia y del marco
          de análisis definido para el proyecto.
        </p>
      </section>
    </article>
  );
}