// frontend/src/pages/ResultadosInvestigacion.tsx

import { useEffect, useState } from "react";
import { obtenerCampanasPorInvestigacion } from "../api/campanas";
import type { CampanaResumen, Pregunta } from "../types";
import { obtenerParticipacionesPorCampana } from "../api/participaciones";

import {
  obtenerAnalyticsCampo,
  obtenerPrecisionMuestral,
  obtenerDiagnosticoMetodologico,
  obtenerAnalyticsOpcionUnica,
  obtenerAnalyticsNumerica,
  obtenerAnalyticsAbierta,
  obtenerAnalyticsSiNo,
  obtenerAnalyticsOpcionMultiple,
} from "../api/analytics";

import type {
  AnalyticsCampo,
  AnalyticsPrecisionMuestral,
  AnalyticsDiagnosticoMetodologico,
  AnalyticsPreguntaOpcionUnica,
  AnalyticsPreguntaNumerica,
  AnalyticsPreguntaAbierta,
  AnalyticsPreguntaSiNo,
  AnalyticsPreguntaOpcionMultiple,
} from "../api/analytics";

import { obtenerPreguntasPorEncuesta } from "../api/preguntas";

type ResultadosInvestigacionProps = {
  investigacionId: string;
};

type ResultadoPregunta =
  | AnalyticsPreguntaOpcionUnica
  | AnalyticsPreguntaNumerica
  | AnalyticsPreguntaAbierta
  | AnalyticsPreguntaSiNo
  | AnalyticsPreguntaOpcionMultiple;

type ResultadosPorPregunta = Record<string, ResultadoPregunta>;

export function ResultadosInvestigacion({
  investigacionId,
}: ResultadosInvestigacionProps) {
  // ============================================================
  // ESTADOS DEL COMPONENTE
  // ============================================================

  const [campo, setCampo] = useState<AnalyticsCampo | null>(null);
  const [precision, setPrecision] =
    useState<AnalyticsPrecisionMuestral | null>(null);
  const [diagnostico, setDiagnostico] =
    useState<AnalyticsDiagnosticoMetodologico | null>(null);

  // Resultados genéricos indexados por ID de pregunta.
  // Este estado reemplazará progresivamente resultadoP1/P2/P3.
  const [resultadosPorPregunta, setResultadosPorPregunta] =
    useState<ResultadosPorPregunta>({});

  const [multiplesInstrumentos, setMultiplesInstrumentos] =
    useState(false);

  const [campanas, setCampanas] = useState<CampanaResumen[]>([]);
  const [preguntas, setPreguntas] = useState<Pregunta[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [mostrarMetodologia, setMostrarMetodologia] = useState(false);
  // ============================================================
  // USE EFFECT 1
  // Carga Campo + Precisión + Diagnóstico + Campañas
  // ============================================================

  useEffect(() => {
    async function cargar() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const [campoData, precisionData, diagnosticoData, campanasData] =
          await Promise.all([
            obtenerAnalyticsCampo(investigacionId, token),
            obtenerPrecisionMuestral(investigacionId, token),
            obtenerDiagnosticoMetodologico(investigacionId, token),
            obtenerCampanasPorInvestigacion(investigacionId, token),
          ]);

        setCampo(campoData);
        setPrecision(precisionData);
        setDiagnostico(diagnosticoData);
        setCampanas(campanasData);
      } catch {
        setError(
          "No se pudieron cargar los resultados de la investigación.",
        );
      } finally {
        setCargando(false);
      }
    }

    cargar();
  }, [investigacionId]);

  // ============================================================
  // FIN USE EFFECT 1
  // ============================================================

  // ============================================================
  // USE EFFECT 2
  // Detecta la encuesta realmente utilizada en trabajo de campo
  // a partir de campañas que tienen participaciones
  // ============================================================

  useEffect(() => {
    async function cargarPreguntas() {
      const token = localStorage.getItem("access_token");
      setMultiplesInstrumentos(false);
      
      if (!token) {
        return;
      }

      if (campanas.length === 0) {
        setPreguntas([]);
        return;
      }

      try {
        // Consultamos las participaciones reales de cada campaña.
        const campanasConParticipaciones = await Promise.all(
          campanas.map(async (campana) => {
            try {
              const participaciones =
                await obtenerParticipacionesPorCampana(
                  campana.id,
                  token,
                );

              return {
                campana,
                tieneParticipaciones: participaciones.length > 0,
              };
            } catch {
              // Una campaña que no pueda consultarse no debe
              // impedir analizar las demás.
              return {
                campana,
                tieneParticipaciones: false,
              };
            }
          }),
        );

        // Nos quedamos únicamente con los instrumentos que
        // efectivamente participaron del trabajo de campo.
        const encuestaIds = [
          ...new Set(
            campanasConParticipaciones
              .filter(
                ({ tieneParticipaciones }) =>
                  tieneParticipaciones,
              )
              .map(({ campana }) => campana.encuesta_id),
          ),
        ];

        // Ninguna campaña produjo participaciones todavía.
        if (encuestaIds.length === 0) {
          setPreguntas([]);
          return;
        }

        // Si hubo más de una encuesta utilizada, no mezclamos
        // instrumentos diferentes silenciosamente.
        if (encuestaIds.length > 1) {
          setMultiplesInstrumentos(true);
          setPreguntas([]);
          return;
        }

        const preguntasData =
          await obtenerPreguntasPorEncuesta(
            encuestaIds[0],
            token,
          );

        setPreguntas(preguntasData);
      } catch {
        setPreguntas([]);
      }
    }

    cargarPreguntas();
  }, [campanas]);

  // ============================================================
  // FIN USE EFFECT 2
  // ============================================================

  // ============================================================
  // USE EFFECT 6
  // Carga genérica de resultados por pregunta
  // Primera etapa: OPCION_UNICA + ESCALA + ABIERTA_CORTA
  // ============================================================

  useEffect(() => {
    async function cargarResultadosPorPregunta() {
      const token = localStorage.getItem("access_token");

      if (!token || preguntas.length === 0) {
        setResultadosPorPregunta({});
        return;
      }

      const nuevosResultados: ResultadosPorPregunta = {};

      await Promise.all(
        preguntas.map(async (pregunta) => {
          try {
            switch (pregunta.tipo) {
              case "OPCION_UNICA": {
                const resultado = await obtenerAnalyticsOpcionUnica(
                  investigacionId,
                  pregunta.id,
                  token,
                );

                nuevosResultados[pregunta.id] = resultado;
                break;
              }

              case "ESCALA":
              case "NUMERICA": {
                const resultado = await obtenerAnalyticsNumerica(
                  investigacionId,
                  pregunta.id,
                  token,
                );

                nuevosResultados[pregunta.id] = resultado;
                break;
              }

              case "ABIERTA_CORTA":
              case "ABIERTA_LARGA": {
                const resultado = await obtenerAnalyticsAbierta(
                  investigacionId,
                  pregunta.id,
                  token,
                );

                nuevosResultados[pregunta.id] = resultado;
                break;
              }

              case "SI_NO": {
                const resultado = await obtenerAnalyticsSiNo(
                  investigacionId,
                  pregunta.id,
                  token,
                );

                nuevosResultados[pregunta.id] = resultado;
                break;
              }

              case "OPCION_MULTIPLE": {
                const resultado =
                  await obtenerAnalyticsOpcionMultiple(
                    investigacionId,
                    pregunta.id,
                    token,
                  );

                nuevosResultados[pregunta.id] = resultado;
                break;
              }

              default:
                break;
            }
          } catch {
            // Una pregunta que no pueda cargarse no debe impedir
            // que se muestren los resultados de las demás.
          }
        }),
      );

      setResultadosPorPregunta(nuevosResultados);
    }

    cargarResultadosPorPregunta();
  }, [investigacionId, preguntas]);

  // ============================================================
  // FIN USE EFFECT 6
  // ============================================================
    // ============================================================
  // ============================================================
  // INDICADORES EJECUTIVOS GENÉRICOS
  // Construidos desde las preguntas reales y sus resultados
  // ============================================================

  const indicadoresEjecutivos = [...preguntas]
    .sort((a, b) => a.orden - b.orden)
    .map((pregunta) => {
      const resultado = resultadosPorPregunta[pregunta.id];

      if (!resultado) {
        return null;
      }

      // --------------------------------------------------------
      // OPCIÓN ÚNICA
      // --------------------------------------------------------

      if (pregunta.tipo === "OPCION_UNICA") {
        const resultadoOpcion =
          resultado as AnalyticsPreguntaOpcionUnica;

        if (
          resultadoOpcion.total_respuestas === 0 ||
          resultadoOpcion.distribucion.length === 0
        ) {
          return null;
        }

        const mayorCantidad = Math.max(
          ...resultadoOpcion.distribucion.map(
            (opcion) => opcion.cantidad,
          ),
        );

        const opcionesPrincipales =
          resultadoOpcion.distribucion.filter(
            (opcion) => opcion.cantidad === mayorCantidad,
          );

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor: opcionesPrincipales
            .map((opcion) => opcion.texto)
            .join(" / "),
          dato: `${opcionesPrincipales[0].porcentaje.toFixed(1)}%`,
          descripcion:
            opcionesPrincipales.length > 1
              ? "Respuestas más frecuentes"
              : "Respuesta más frecuente",
        };
      }
      // --------------------------------------------------------
      // SÍ / NO
      // --------------------------------------------------------

      if (pregunta.tipo === "SI_NO") {
        const resultadoSiNo =
          resultado as AnalyticsPreguntaSiNo;

        if (resultadoSiNo.total_respuestas === 0) {
          return null;
        }

        const cantidadSi = resultadoSiNo.si.cantidad;
        const cantidadNo = resultadoSiNo.no.cantidad;

        const hayEmpate = cantidadSi === cantidadNo;

        const valor = hayEmpate
          ? "Sí / No"
          : cantidadSi > cantidadNo
            ? "Sí"
            : "No";

        const porcentajePrincipal = hayEmpate
          ? resultadoSiNo.si.porcentaje
          : cantidadSi > cantidadNo
            ? resultadoSiNo.si.porcentaje
            : resultadoSiNo.no.porcentaje;

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor,
          dato: `${porcentajePrincipal.toFixed(1)}%`,
          descripcion: hayEmpate
            ? "Respuestas igualmente frecuentes"
            : "Respuesta más frecuente",
        };
      }

      // --------------------------------------------------------
      // OPCIÓN MÚLTIPLE
      // --------------------------------------------------------

      if (pregunta.tipo === "OPCION_MULTIPLE") {
        const resultadoMultiple =
          resultado as AnalyticsPreguntaOpcionMultiple;

        if (
          resultadoMultiple.total_respuestas === 0 ||
          resultadoMultiple.opciones.length === 0
        ) {
          return null;
        }

        const mayorCantidad = Math.max(
          ...resultadoMultiple.opciones.map(
            (opcion) => opcion.cantidad,
          ),
        );

        const opcionesPrincipales =
          resultadoMultiple.opciones.filter(
            (opcion) => opcion.cantidad === mayorCantidad,
          );

        const hayEmpate = opcionesPrincipales.length > 1;

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor: opcionesPrincipales
            .map((opcion) => opcion.texto)
            .join(" / "),
          dato: `${opcionesPrincipales[0].porcentaje_respondentes.toFixed(
            1,
          )}%`,
          descripcion: hayEmpate
            ? "Opciones más seleccionadas"
            : "Opción más seleccionada",
        };
      }

      // --------------------------------------------------------
      // ESCALA
      // --------------------------------------------------------

      if (pregunta.tipo === "ESCALA") {
        const resultadoNumerico =
          resultado as AnalyticsPreguntaNumerica;

        if (
          resultadoNumerico.total_respuestas === 0 ||
          resultadoNumerico.promedio === null
        ) {
          return null;
        }

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor: resultadoNumerico.promedio.toFixed(1),
          dato:
            resultadoNumerico.valor_max_configurado !== null
              ? `/ ${resultadoNumerico.valor_max_configurado}`
              : "",
          descripcion: "Promedio de las respuestas",
        };
      }

      // --------------------------------------------------------
      // NUMÉRICA
      // --------------------------------------------------------

      if (pregunta.tipo === "NUMERICA") {
        const resultadoNumerico =
          resultado as AnalyticsPreguntaNumerica;

        if (
          resultadoNumerico.total_respuestas === 0 ||
          resultadoNumerico.promedio === null
        ) {
          return null;
        }

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor: resultadoNumerico.promedio.toLocaleString(
            "es-AR",
            {
              maximumFractionDigits: 2,
            },
          ),
          dato: "",
          descripcion: "Promedio de las respuestas",
        };
      }

      // --------------------------------------------------------
      // RESPUESTAS ABIERTAS
      // --------------------------------------------------------

      if (
        pregunta.tipo === "ABIERTA_CORTA" ||
        pregunta.tipo === "ABIERTA_LARGA"
      ) {
        const resultadoAbierto =
          resultado as AnalyticsPreguntaAbierta;

        if (resultadoAbierto.total_respuestas === 0) {
          return null;
        }

        return {
          preguntaId: pregunta.id,
          titulo: pregunta.codigo
            ? `${pregunta.codigo} · ${pregunta.texto}`
            : pregunta.texto,
          valor: resultadoAbierto.total_respuestas.toString(),
          dato: "",
          descripcion:
            resultadoAbierto.total_respuestas === 1
              ? "Respuesta cualitativa recogida"
              : "Respuestas cualitativas recogidas",
        };
      }

      return null;
    })
    .filter(
      (
        indicador,
      ): indicador is NonNullable<typeof indicador> =>
        indicador !== null,
    );

  // ============================================================
  // FIN INDICADORES EJECUTIVOS GENÉRICOS
  // ============================================================
  
  // ============================================================
  // ESTADOS DE CARGA / ERROR
  // ============================================================

  if (cargando) {
    return <p>Cargando resultados...</p>;
  }

  if (error || !campo || !precision || !diagnostico) {
    return (
      <div>
        <h3>Resultados y Analytics</h3>

        <p>
          {error ||
            "No se encontraron resultados para esta investigación."}
        </p>
      </div>
    );
  }

  // ============================================================
  // FUNCIONES AUXILIARES
  // ============================================================

  function porcentaje(valor: number | null) {
    if (valor === null) {
      return "No disponible";
    }

    return `${valor.toFixed(1)}%`;
  }

  function numero(valor: number | null) {
    if (valor === null) {
      return "No disponible";
    }

    return valor.toLocaleString("es-AR");
  }

  // ============================================================
  // CÁLCULO - DISPONIBILIDAD DE RESULTADOS
  // ============================================================

  const hayResultados = campo.total_participaciones > 0;

  // ============================================================
  // FIN CÁLCULO - DISPONIBILIDAD DE RESULTADOS
  // ============================================================

  // ============================================================
  // ESTADO VACÍO
  // La investigación existe, pero todavía no produjo datos
  // ============================================================

  if (!hayResultados) {
    return (
      <div className="resultado-vacio">
        <div className="resultado-vacio-icono">06</div>

        <div className="resultado-vacio-contenido">
          <p className="dashboard-eyebrow">Resultados</p>

          <h3>Resultados aún no disponibles</h3>

          <p>
            La investigación está configurada, pero todavía no se
            registraron participaciones para analizar.
          </p>

          <div className="resultado-vacio-estado">
            Esperando datos del trabajo de campo
          </div>
        </div>
      </div>
    );
  }

  // ============================================================
  // RENDER PRINCIPAL
  // ============================================================

  return (
    <div>
        {/* ========================================================
        MÚLTIPLES INSTRUMENTOS
        ======================================================== */}
      {multiplesInstrumentos && (
        <section className="resultado-estado-instrumentos">
          <h3>Múltiples instrumentos utilizados</h3>

          <p>
            Esta investigación registra trabajo de campo realizado con más de
            una encuesta.
          </p>

          <p>
            Los resultados no se combinan automáticamente para evitar mezclar
            respuestas provenientes de instrumentos diferentes.
          </p>
        </section>
      )}      
      {/* == RESULTADOS DE UN ÚNICO INSTRUMENTO == */}
    {!multiplesInstrumentos && (
      <>
        {/* == LECTURA EJECUTIVA == */}

      <section className="resultado-lectura-ejecutiva">
        <div className="resultado-lectura-header">
          <div>
            <p className="dashboard-eyebrow">
              Lectura ejecutiva
            </p>

            <h3>Principales resultados</h3>

            <p>
              Síntesis de los principales indicadores obtenidos en la
              investigación.
            </p>
          </div>
        </div>

        {indicadoresEjecutivos.length > 0 ? (
          <div className="resultado-indicadores">
            {indicadoresEjecutivos
            .slice(0, 3)
            .map((indicador) => (
              <div
                key={indicador.preguntaId}
                className="resultado-indicador"
              >
                <p className="dashboard-eyebrow">
                  {indicador.titulo}
                </p>

                <div className="resultado-indicador-valor">
                  {indicador.valor}

                  {indicador.dato && (
                    <span> {indicador.dato}</span>
                  )}
                </div>

                <p className="resultado-indicador-descripcion">
                  {indicador.descripcion}
                </p>
              </div>
            ))}
          </div>
        ) : (
          <p>
            Todavía no hay indicadores disponibles para resumir.
          </p>
        )}
      </section>

      {/* =======================================================
          RESULTADOS GENÉRICOS
          Respeta el orden real de las preguntas de la encuesta
         ======================================================= */}

      {[...preguntas]
        .sort((a, b) => a.orden - b.orden)
        .map((pregunta) => {
          const resultado = resultadosPorPregunta[pregunta.id];

          if (!resultado) {
            return null;
          }

          // =====================================================
          // OPCIÓN ÚNICA
          // =====================================================

          if (pregunta.tipo === "OPCION_UNICA") {
            const resultadoOpcion =
              resultado as AnalyticsPreguntaOpcionUnica;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Opción única
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respuestas: {resultadoOpcion.total_respuestas}
                </p>

                {resultadoOpcion.total_respuestas === 0 ? (
                  <p>
                    No hay respuestas registradas para esta pregunta.
                  </p>
                ) : (
                  <div className="detail-grid">
                    {resultadoOpcion.distribucion.map((opcion) => (
                      <div
                        key={opcion.opcion_id}
                        className="detail-card"
                      >
                        <p className="dashboard-eyebrow">
                          {opcion.cantidad}{" "}
                          {opcion.cantidad === 1
                            ? "respuesta"
                            : "respuestas"}
                        </p>

                        <h3>{opcion.texto}</h3>

                        <p>
                          <strong>
                            {opcion.porcentaje.toFixed(1)}%
                          </strong>
                        </p>

                        <div className="resultado-barra">
                          <div
                            className="resultado-barra-valor"
                            style={{
                              width: `${opcion.porcentaje}%`,
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          }

          // =====================================================
          // ESCALA
          // =====================================================

          if (pregunta.tipo === "ESCALA") {
            const resultadoNumerico =
              resultado as AnalyticsPreguntaNumerica;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Escala
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respuestas: {resultadoNumerico.total_respuestas}
                </p>

                {resultadoNumerico.total_respuestas === 0 ? (
                  <p>
                    No hay respuestas registradas para esta pregunta.
                  </p>
                ) : (
                  <>
                    <div className="resultado-numerico-principal">
                      <p className="dashboard-eyebrow">
                        Promedio
                      </p>

                      <div className="resultado-numerico-valor">
                        {resultadoNumerico.promedio === null
                          ? "—"
                          : resultadoNumerico.promedio.toFixed(1)}

                        {resultadoNumerico.valor_max_configurado !==
                          null && (
                          <span>
                            {" "}
                            /{" "}
                            {
                              resultadoNumerico.valor_max_configurado
                            }
                          </span>
                        )}
                      </div>

                      <p>
                        Basado en{" "}
                        {resultadoNumerico.total_respuestas}{" "}
                        {resultadoNumerico.total_respuestas === 1
                          ? "respuesta"
                          : "respuestas"}
                        .
                      </p>
                    </div>

                    <div className="detail-grid">
                      <div className="detail-card">
                        <strong>Mediana</strong>

                        <p>
                          {resultadoNumerico.mediana === null
                            ? "No disponible"
                            : resultadoNumerico.mediana.toFixed(1)}
                        </p>
                      </div>

                      <div className="detail-card">
                        <strong>Mínimo observado</strong>

                        <p>
                          {resultadoNumerico.minimo ??
                            "No disponible"}
                        </p>
                      </div>

                      <div className="detail-card">
                        <strong>Máximo observado</strong>

                        <p>
                          {resultadoNumerico.maximo ??
                            "No disponible"}
                        </p>
                      </div>
                    </div>
                  </>
                )}
              </div>
            );
          }
          // =====================================================
          // NUMÉRICA
          // =====================================================

          if (pregunta.tipo === "NUMERICA") {
            const resultadoNumerico =
              resultado as AnalyticsPreguntaNumerica;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Respuesta numérica
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respuestas: {resultadoNumerico.total_respuestas}
                </p>

                {resultadoNumerico.total_respuestas === 0 ? (
                  <p>
                    No hay respuestas registradas para esta pregunta.
                  </p>
                ) : (
                  <>
                    <div className="resultado-numerico-principal">
                      <p className="dashboard-eyebrow">
                        Promedio
                      </p>

                      <div className="resultado-numerico-valor">
                        {resultadoNumerico.promedio === null
                          ? "—"
                          : resultadoNumerico.promedio.toLocaleString(
                              "es-AR",
                              {
                                maximumFractionDigits: 2,
                              },
                            )}
                      </div>

                      <p>
                        Basado en{" "}
                        {resultadoNumerico.total_respuestas}{" "}
                        {resultadoNumerico.total_respuestas === 1
                          ? "respuesta"
                          : "respuestas"}
                        .
                      </p>
                    </div>

                    <div className="detail-grid">
                      <div className="detail-card">
                        <strong>Mediana</strong>

                        <p>
                          {resultadoNumerico.mediana === null
                            ? "No disponible"
                            : resultadoNumerico.mediana.toLocaleString(
                                "es-AR",
                                {
                                  maximumFractionDigits: 2,
                                },
                              )}
                        </p>
                      </div>

                      <div className="detail-card">
                        <strong>Mínimo observado</strong>

                        <p>
                          {resultadoNumerico.minimo === null
                            ? "No disponible"
                            : resultadoNumerico.minimo.toLocaleString(
                                "es-AR",
                              )}
                        </p>
                      </div>

                      <div className="detail-card">
                        <strong>Máximo observado</strong>

                        <p>
                          {resultadoNumerico.maximo === null
                            ? "No disponible"
                            : resultadoNumerico.maximo.toLocaleString(
                                "es-AR",
                              )}
                        </p>
                      </div>
                    </div>
                  </>
                )}
              </div>
            );
          }

          // =====================================================
          // ABIERTA CORTA
          // =====================================================

            if (
                pregunta.tipo === "ABIERTA_CORTA" ||
                pregunta.tipo === "ABIERTA_LARGA"
                ) {
            const resultadoAbierto =
              resultado as AnalyticsPreguntaAbierta;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Respuesta abierta
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respuestas: {resultadoAbierto.total_respuestas}
                </p>

                {resultadoAbierto.total_respuestas === 0 ||
                resultadoAbierto.respuestas.length === 0 ? (
                  <p>
                    No hay respuestas abiertas registradas para esta
                    pregunta.
                  </p>
                ) : (
                  <div className="resultado-respuestas-abiertas">
                    {resultadoAbierto.respuestas.map(
                      (respuesta, index) => (
                        <div
                          key={respuesta.respuesta_id}
                          className="resultado-respuesta-abierta"
                        >
                          <span className="resultado-respuesta-numero">
                            {index + 1}
                          </span>

                          <p>“{respuesta.texto}”</p>
                        </div>
                      ),
                    )}
                  </div>
                )}
              </div>
            );
          }
          // =====================================================
          // SÍ / NO
          // =====================================================

          if (pregunta.tipo === "SI_NO") {
            const resultadoSiNo =
              resultado as AnalyticsPreguntaSiNo;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Sí / No
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respuestas: {resultadoSiNo.total_respuestas}
                </p>

                {resultadoSiNo.total_respuestas === 0 ? (
                  <p>
                    No hay respuestas registradas para esta pregunta.
                  </p>
                ) : (
                  <div className="detail-grid">
                    <div className="detail-card">
                      <p className="dashboard-eyebrow">
                        {resultadoSiNo.si.cantidad}{" "}
                        {resultadoSiNo.si.cantidad === 1
                          ? "respuesta"
                          : "respuestas"}
                      </p>

                      <h3>Sí</h3>

                      <p>
                        <strong>
                          {resultadoSiNo.si.porcentaje.toFixed(1)}%
                        </strong>
                      </p>

                      <div className="resultado-barra">
                        <div
                          className="resultado-barra-valor"
                          style={{
                            width: `${resultadoSiNo.si.porcentaje}%`,
                          }}
                        />
                      </div>
                    </div>

                    <div className="detail-card">
                      <p className="dashboard-eyebrow">
                        {resultadoSiNo.no.cantidad}{" "}
                        {resultadoSiNo.no.cantidad === 1
                          ? "respuesta"
                          : "respuestas"}
                      </p>

                      <h3>No</h3>

                      <p>
                        <strong>
                          {resultadoSiNo.no.porcentaje.toFixed(1)}%
                        </strong>
                      </p>

                      <div className="resultado-barra">
                        <div
                          className="resultado-barra-valor"
                          style={{
                            width: `${resultadoSiNo.no.porcentaje}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          }
          // =====================================================
          // OPCIÓN MÚLTIPLE
          // =====================================================

          if (pregunta.tipo === "OPCION_MULTIPLE") {
            const resultadoMultiple =
              resultado as AnalyticsPreguntaOpcionMultiple;

            return (
              <div key={pregunta.id}>
                <hr className="detail-divider" />

                <p className="dashboard-eyebrow">
                  Opción múltiple
                </p>

                <h3>
                  {pregunta.codigo
                    ? `${pregunta.codigo} · ${pregunta.texto}`
                    : pregunta.texto}
                </h3>

                <p>
                  Respondentes:{" "}
                  {resultadoMultiple.total_respuestas}
                  {" · "}
                  Selecciones:{" "}
                  {resultadoMultiple.total_selecciones}
                </p>

                {resultadoMultiple.total_respuestas === 0 ? (
                  <p>
                    No hay respuestas registradas para esta pregunta.
                  </p>
                ) : (
                  <>
                    <div className="detail-grid">
                      {resultadoMultiple.opciones.map((opcion) => (
                        <div
                          key={opcion.opcion_id}
                          className="detail-card"
                        >
                          <p className="dashboard-eyebrow">
                            {opcion.cantidad}{" "}
                            {opcion.cantidad === 1
                              ? "selección"
                              : "selecciones"}
                          </p>

                          <h3>{opcion.texto}</h3>

                          <p>
                            <strong>
                              {opcion.porcentaje_respondentes.toFixed(
                                1,
                              )}
                              %
                            </strong>{" "}
                            de los respondentes
                          </p>

                          <div className="resultado-barra">
                            <div
                              className="resultado-barra-valor"
                              style={{
                                width: `${Math.min(
                                  opcion.porcentaje_respondentes,
                                  100,
                                )}%`,
                              }}
                            />
                          </div>

                          <p>
                            {opcion.porcentaje_selecciones.toFixed(
                              1,
                            )}
                            % de las selecciones
                          </p>
                        </div>
                      ))}
                    </div>

                    <p className="resultado-lectura-nota">
                      En preguntas de opción múltiple, una persona
                      puede seleccionar más de una alternativa. Por
                      eso el porcentaje de respondentes y el
                      porcentaje de selecciones representan medidas
                      diferentes.
                    </p>
                  </>
                )}
              </div>
            );
          }

          return null;
      {/* == FIN RESULTADOS GENÉRICOS == */}                  
        })}
      </>
    )}

      {/* =======================================================
          FICHA METODOLÓGICA
         ======================================================= */}

      <hr className="detail-divider" />

      <div className="resultado-metodologia-header">
        <div>
          <p className="dashboard-eyebrow">Metodología</p>

          <h3>Ficha metodológica</h3>

          <p>
            Información técnica sobre el trabajo de campo, la muestra
            y la precisión de los resultados.
          </p>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={() =>
            setMostrarMetodologia(!mostrarMetodologia)
          }
        >
          {mostrarMetodologia
            ? "Ocultar ficha metodológica"
            : "Ver ficha metodológica"}
        </button>
      </div>

      {mostrarMetodologia && (
        <div className="resultado-metodologia-detalle">
          <h3>Resumen de campo</h3>

          <div className="detail-grid">
            <div>
              <strong>Participaciones</strong>
              <p>{campo.total_participaciones}</p>
            </div>

            <div>
              <strong>Completadas</strong>
              <p>{campo.completadas}</p>
            </div>

            <div>
              <strong>Tasa de completitud</strong>
              <p>{porcentaje(campo.tasa_completitud)}</p>
            </div>

            <div>
              <strong>Tasa de contacto</strong>
              <p>{porcentaje(campo.tasa_contacto)}</p>
            </div>
          </div>

          <hr className="detail-divider" />

          <h3>Estado del trabajo de campo</h3>

          <div className="detail-grid">
            <div>
              <strong>Pendientes</strong>
              <p>{campo.pendientes}</p>
            </div>

            <div>
              <strong>Contactadas</strong>
              <p>{campo.contactadas}</p>
            </div>

            <div>
              <strong>Iniciadas</strong>
              <p>{campo.iniciadas}</p>
            </div>

            <div>
              <strong>Rechazadas</strong>
              <p>{campo.rechazadas}</p>
            </div>

            <div>
              <strong>No responde</strong>
              <p>{campo.no_responde}</p>
            </div>

            <div>
              <strong>Abandonadas</strong>
              <p>{campo.abandonadas}</p>
            </div>

            <div>
              <strong>Inhabilitadas</strong>
              <p>{campo.inhabilitadas}</p>
            </div>
          </div>

          <hr className="detail-divider" />

          <h3>Precisión muestral</h3>

          <div className="detail-grid">
            <div>
              <strong>Modo</strong>
              <p>{precision.modo.replaceAll("_", " ")}</p>
            </div>

            <div>
              <strong>Universo</strong>
              <p>{numero(precision.tamano_universo)}</p>
            </div>

            <div>
              <strong>N observado</strong>
              <p>{numero(precision.n_observado)}</p>
            </div>

            <div>
              <strong>N requerido</strong>
              <p>{numero(precision.n_requerido_objetivo)}</p>
            </div>

            <div>
              <strong>Nivel de confianza</strong>

              <p>
                {precision.nivel_confianza === null
                  ? "No disponible"
                  : `${precision.nivel_confianza}%`}
              </p>
            </div>

            <div>
              <strong>Margen de error estimado</strong>

              <p>
                {porcentaje(
                  precision.margen_error_estimado,
                )}
              </p>
            </div>

            <div>
              <strong>Nivel de precisión</strong>

              <p>
                {precision.nivel_precision?.replaceAll(
                  "_",
                  " ",
                ) ?? "No disponible"}
              </p>
            </div>

            <div>
              <strong>Avance estadístico</strong>

              <p>
                {porcentaje(
                  precision.avance_requerimiento_estadistico_porcentaje,
                )}
              </p>
            </div>
          </div>

          <hr className="detail-divider" />

          <h3>Diagnóstico metodológico</h3>

          <div className="detail-grid">
            <div>
              <strong>Precisión</strong>
              <p>
                {diagnostico.precision.replaceAll("_", " ")}
              </p>
            </div>

            <div>
              <strong>Cobertura del marco</strong>

              <p>
                {diagnostico.cobertura_marco.replaceAll(
                  "_",
                  " ",
                )}
              </p>
            </div>

            <div>
              <strong>Factibilidad</strong>

              <p>
                {diagnostico.factibilidad.replaceAll("_", " ")}
              </p>
            </div>

            <div>
              <strong>Representatividad</strong>

              <p>
                {diagnostico.representatividad.replaceAll(
                  "_",
                  " ",
                )}
              </p>
            </div>

            <div>
              <strong>Cobertura del marco</strong>

              <p>
                {porcentaje(
                  diagnostico.cobertura_marco_porcentaje,
                )}
              </p>
            </div>

            <div>
              <strong>Tasa de elegibilidad</strong>

              <p>
                {porcentaje(
                  diagnostico.tasa_elegibilidad_porcentaje,
                )}
              </p>
            </div>
          </div>

          {precision.advertencias.length > 0 && (
            <>
              <hr className="detail-divider" />

              <h3>Advertencias de precisión</h3>

              {precision.advertencias.map(
                (advertencia, index) => (
                  <p key={`${advertencia}-${index}`}>
                    {advertencia}
                  </p>
                ),
              )}
            </>
          )}

          {diagnostico.alertas.length > 0 && (
            <>
              <hr className="detail-divider" />

              <h3>Alertas metodológicas</h3>

              {diagnostico.alertas.map((alerta) => (
                <div
                  key={`${alerta.codigo}-${alerta.mensaje}`}
                  style={{ marginBottom: "12px" }}
                >
                  <strong>
                    {alerta.severidad} · {alerta.codigo}
                  </strong>

                  <p>{alerta.mensaje}</p>
                </div>
              ))}
            </>
          )}
        </div>
      )}

      {/* =======================================================
          FIN FICHA METODOLÓGICA
         ======================================================= */}
    </div>
  );
}