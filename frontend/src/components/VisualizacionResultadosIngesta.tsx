// frontend\src\components\VisualizacionResultadosIngesta.tsx

type DistribucionActividad = {
  intervenciones: number;
  cantidad_actores: number;
};

type VisualizacionResultadosIngestaProps = {
  totalContenidos: number;
  comentarios: number;
  respuestas: number;

  porcentajeTexto: number;
  porcentajeAutor: number;
  porcentajeConfianza: number;

  truncados: number;
  actoresUnicos: number;
  distribucionActividad: DistribucionActividad[];  
};


function limitarPorcentaje(valor: number) {
  return Math.max(0, Math.min(100, valor));
}


function formatearPorcentaje(valor: number) {
  return valor.toLocaleString("es-AR", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 2,
  });
}


export function VisualizacionResultadosIngesta({
  totalContenidos,
  comentarios,
  respuestas,
  porcentajeTexto,
  porcentajeAutor,
  porcentajeConfianza,
  truncados,
  actoresUnicos,
  distribucionActividad,
}: VisualizacionResultadosIngestaProps) {
  const porcentajeComentarios =
    totalContenidos > 0
      ? (comentarios / totalContenidos) * 100
      : 0;

  const porcentajeRespuestas =
    totalContenidos > 0
      ? (respuestas / totalContenidos) * 100
      : 0;

  const gradosComentarios =
    (porcentajeComentarios / 100) * 360;

      const maxCantidadActores = Math.max(
    ...distribucionActividad.map(
      (item) => item.cantidad_actores
    ),
    1
  );

  return (
    <section className="resultados-visuales">
      {/* COMPOSICIÓN */}

      <article className="resultado-visual-panel">
        <div className="resultado-visual-encabezado">
          <div>
            <p className="dashboard-eyebrow">
              Composición
            </p>

            <h2>Cómo se compone la conversación</h2>

            <p>
              Distribución técnica de los contenidos
              recuperados de la fuente.
            </p>
          </div>
        </div>

        <div className="resultado-composicion">
          <div
            className="resultado-donut"
            style={{
              background: `conic-gradient(
                #334155 0deg ${gradosComentarios}deg,
                #cbd5e1 ${gradosComentarios}deg 360deg
              )`,
            }}
            role="img"
            aria-label={
              `${formatearPorcentaje(
                porcentajeComentarios,
              )}% comentarios y ` +
              `${formatearPorcentaje(
                porcentajeRespuestas,
              )}% respuestas a comentarios`
            }
          >
            <div className="resultado-donut-centro">
              <strong>{totalContenidos}</strong>
              <span>contenidos</span>
            </div>
          </div>

          <div className="resultado-leyenda">
            <div className="resultado-leyenda-item">
              <span
                className="
                  resultado-leyenda-color
                  resultado-color-comentarios
                "
              />

              <div>
                <div className="resultado-leyenda-titulo">
                  <strong>Comentarios</strong>

                  <span
                    className="resultado-info"
                    title={
                      "Comentarios principales publicados " +
                      "directamente sobre la publicación."
                    }
                    tabIndex={0}
                  >
                    ⓘ
                  </span>
                </div>

                <div className="resultado-leyenda-valor">
                  <strong>{comentarios}</strong>

                  <span>
                    {formatearPorcentaje(
                      porcentajeComentarios,
                    )}
                    %
                  </span>
                </div>
              </div>
            </div>

            <div className="resultado-leyenda-item">
              <span
                className="
                  resultado-leyenda-color
                  resultado-color-respuestas
                "
              />

              <div>
                <div className="resultado-leyenda-titulo">
                  <strong>
                    Respuestas a comentarios
                  </strong>

                  <span
                    className="resultado-info"
                    title={
                      "Respuestas publicadas en contestación " +
                      "a otro comentario. No representan " +
                      "respuestas a la consulta o encuesta."
                    }
                    tabIndex={0}
                  >
                    ⓘ
                  </span>
                </div>

                <div className="resultado-leyenda-valor">
                  <strong>{respuestas}</strong>

                  <span>
                    {formatearPorcentaje(
                      porcentajeRespuestas,
                    )}
                    %
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </article>


      {/* CALIDAD */}

      <article className="resultado-visual-panel">
        <div className="resultado-visual-encabezado">
          <div>
            <p className="dashboard-eyebrow">
              Calidad de evidencia
            </p>

            <h2>Cobertura de extracción</h2>

            <p>
              Nivel de recuperación de la evidencia antes
              de realizar análisis posteriores.
            </p>
          </div>
        </div>

        <div className="resultado-calidad-lista">
          <div className="resultado-progreso">
            <div className="resultado-progreso-cabecera">
              <span>Texto recuperado</span>

              <strong>
                {formatearPorcentaje(
                  porcentajeTexto,
                )}
                %
              </strong>
            </div>

            <div className="resultado-progreso-pista">
              <div
                className="resultado-progreso-valor"
                style={{
                  width: `${limitarPorcentaje(
                    porcentajeTexto,
                  )}%`,
                }}
              />
            </div>
          </div>


          <div className="resultado-progreso">
            <div className="resultado-progreso-cabecera">
              <span>Autor identificado</span>

              <strong>
                {formatearPorcentaje(
                  porcentajeAutor,
                )}
                %
              </strong>
            </div>

            <div className="resultado-progreso-pista">
              <div
                className="resultado-progreso-valor"
                style={{
                  width: `${limitarPorcentaje(
                    porcentajeAutor,
                  )}%`,
                }}
              />
            </div>
          </div>


          <div className="resultado-progreso">
            <div className="resultado-progreso-cabecera">
              <span>Confianza alta</span>

              <strong>
                {formatearPorcentaje(
                  porcentajeConfianza,
                )}
                %
              </strong>
            </div>

            <div className="resultado-progreso-pista">
              <div
                className="resultado-progreso-valor"
                style={{
                  width: `${limitarPorcentaje(
                    porcentajeConfianza,
                  )}%`,
                }}
              />
            </div>
          </div>
        </div>

        <div className="resultado-calidad-nota">
          <strong>{truncados}</strong>

          <span>
            contenidos presentan truncamiento detectado
          </span>

          <span
            className="resultado-info"
            title={
              "Un contenido truncado puede no representar " +
              "la totalidad del texto visible en la fuente."
            }
            tabIndex={0}
          >
            ⓘ
          </span>
        </div>
      </article>
      {/* PARTICIPACIÓN */}

      <article className="resultado-visual-panel resultado-visual-ancho">
        <div className="resultado-visual-encabezado">
          <div>
            <p className="dashboard-eyebrow">
              Participación
            </p>

            <h2>Recurrencia de participantes</h2>

            <p>
              Distribución de los autores según la cantidad
              de intervenciones registradas en la conversación.
            </p>
          </div>
        </div>

        <div className="resultado-actividad-lista">
          {distribucionActividad.map((item) => {
            const porcentajeActores =
              actoresUnicos > 0
                ? (
                    item.cantidad_actores /
                    actoresUnicos
                  ) * 100
                : 0;

            const anchoBarra =
              (
                item.cantidad_actores /
                maxCantidadActores
              ) * 100;

            return (
              <div
                className="resultado-actividad-fila"
                key={item.intervenciones}
              >
                <div className="resultado-actividad-etiqueta">
                  <strong>
                    {item.intervenciones}
                  </strong>

                  <span>
                    {item.intervenciones === 1
                      ? "intervención"
                      : "intervenciones"}
                  </span>
                </div>

                <div className="resultado-actividad-grafico">
                  <div className="resultado-actividad-pista">
                    <div
                      className="resultado-actividad-barra"
                      style={{
                        width: `${anchoBarra}%`,
                      }}
                    />
                  </div>
                </div>

                <div className="resultado-actividad-valor">
                  <strong>
                    {item.cantidad_actores}
                  </strong>

                  <span>
                    autores ·{" "}
                    {formatearPorcentaje(
                      porcentajeActores
                    )}
                    %
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        <div className="resultado-actividad-resumen">
          <div>
            <strong>{actoresUnicos}</strong>
            <span>autores únicos</span>
          </div>

          <div>
            <strong>{totalContenidos}</strong>
            <span>intervenciones registradas</span>
          </div>
        </div>
      </article>      
    </section>
  );
}