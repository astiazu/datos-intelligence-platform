// frontend\src\pages\ProyectoDetallePage.tsx

import type {
  Cliente,
  Proyecto,
  EscuchaResumen,  
} from "../types";

import { useEffect, useState } from "react";
import { actualizarProyecto } from "../api/proyectos";

import {
  obtenerContextoInicialPorProyecto,
  obtenerFuentesContexto,
  obtenerHallazgosContexto,
  type ContextoInicialProyecto,
  type FuenteContextoProyecto,
  type HallazgoContextoProyecto,
} from "../api/contextoInicialProyecto";

import { InvestigacionesProyecto } from "./InvestigacionesProyecto";
import { EscuchasProyecto } from "./EscuchasProyecto";
import { ObservacionesDigitalesProyecto } from "./ObservacionesDigitalesProyecto";

import type { ObservacionDigital, } from "../api/observacionesDigitales";

import { GraficoEvolucionProyecto } from "../components/proyectos/GraficoEvolucionProyecto";
import type { InvestigacionResumen } from "../types";

type ProyectoDetallePageProps = {
  cliente: Cliente;
  proyecto: Proyecto;
  onVolver: () => void;

  onProyectoActualizado: (
    proyecto: Proyecto
  ) => void;

  onAbrirInvestigacion: (
    investigacion: InvestigacionResumen
  ) => void;

  onAbrirEscucha: (
    escucha: EscuchaResumen
  ) => void;

  onAbrirObservacionDigital: (
    observacion: ObservacionDigital
  ) => void;

  onAbrirInformeContextoInicial: (
    contexto: ContextoInicialProyecto,
    fuentes: FuenteContextoProyecto[],
    hallazgos: HallazgoContextoProyecto[]
  ) => void;
};

export function ProyectoDetallePage({
  cliente,
  proyecto,
  onVolver,
  onProyectoActualizado,  
  onAbrirInvestigacion,
  onAbrirEscucha,  
  onAbrirObservacionDigital,
  onAbrirInformeContextoInicial,
}: ProyectoDetallePageProps) {
  // Nuevo: acepto el contexto
  const [marcoAnalisis, setMarcoAnalisis] =
    useState(proyecto.marco_analisis ?? "");

  const [guardandoMarco, setGuardandoMarco] =
    useState(false);

  const [errorMarco, setErrorMarco] =
    useState<string | null>(null);

  const [marcoGuardado, setMarcoGuardado] =
    useState(false);

  const [contextoInicial, setContextoInicial] =
    useState<ContextoInicialProyecto | null>(null);

  const [fuentesContexto, setFuentesContexto] =
    useState<FuenteContextoProyecto[]>([]);

  const [hallazgosContexto, setHallazgosContexto] =
    useState<HallazgoContextoProyecto[]>([]);

  const [cargandoContexto, setCargandoContexto] =
    useState(true);

  const [errorContexto, setErrorContexto] =
    useState<string | null>(null);
        
  useEffect(() => {
    setMarcoAnalisis(
      proyecto.marco_analisis ?? ""
    );
  }, [proyecto.id, proyecto.marco_analisis]);

  useEffect(() => {
    void cargarContextoInicial();
  }, [proyecto.id]);

  async function cargarContextoInicial() {
    const token = localStorage.getItem("access_token");

    if (!token) {
      setErrorContexto("No hay una sesión activa.");
      setCargandoContexto(false);
      return;
    }

    setCargandoContexto(true);
    setErrorContexto(null);

    try {
      const contexto =
        await obtenerContextoInicialPorProyecto(
          proyecto.id,
          token
        );

      const [fuentes, hallazgos] =
        await Promise.all([
          obtenerFuentesContexto(contexto.id, token),
          obtenerHallazgosContexto(contexto.id, token),
        ]);

      setContextoInicial(contexto);
      setFuentesContexto(fuentes);
      setHallazgosContexto(hallazgos);
    } catch (error) {
      setContextoInicial(null);
      setFuentesContexto([]);
      setHallazgosContexto([]);

      setErrorContexto(
        error instanceof Error
          ? error.message
          : "No se pudo cargar el contexto inicial."
      );
    } finally {
      setCargandoContexto(false);
    }
  }  
  async function guardarMarcoAnalisis() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorMarco(
        "No hay una sesión activa."
      );
      return;
    }

    setGuardandoMarco(true);
    setErrorMarco(null);
    setMarcoGuardado(false);

    try {
      const proyectoActualizado =
        await actualizarProyecto(
          proyecto.id,
          {
            marco_analisis:
              marcoAnalisis.trim() || null,
          },
          token
        );

      onProyectoActualizado(
        proyectoActualizado
      );

      setMarcoGuardado(true);
    } catch (error) {
      setErrorMarco(
        error instanceof Error
          ? error.message
          : "No se pudo guardar el marco de análisis."
      );
    } finally {
      setGuardandoMarco(false);
    }
  }  
  // Fin del contexto
  return (
    <div>
      <header className="dashboard-header">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: "24px",
          }}
        >
          <div>
            <p className="dashboard-eyebrow">
              Proyecto
            </p>

            <h1 className="dashboard-title">
              {proyecto.nombre}
            </h1>

            <p className="dashboard-user">
              {cliente.nombre}
            </p>
          </div>

          <button
            type="button"
            className="secondary-button"
            onClick={onVolver}
          >
            ← Volver a proyectos
          </button>
        </div>
      </header>
      
      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p
          style={{
            margin: 0,
            fontSize: "0.8rem",
            fontWeight: 700,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            opacity: 0.65,
          }}
        >
          Línea base · T0
        </p>

        <h2 style={{ marginTop: "8px" }}>
          Contexto inicial
        </h2>

        {cargandoContexto ? (
          <p>Cargando contexto inicial...</p>
        ) : contextoInicial ? (
          <>
            <p style={{ maxWidth: "760px" }}>
              Estado inicial de conocimiento construido para{" "}
              <strong>{contextoInicial.objeto_analisis}</strong>.
            </p>

            <div
              style={{
                display: "flex",
                gap: "24px",
                flexWrap: "wrap",
                marginTop: "16px",
              }}
            >
              <span>
                <strong>Estado:</strong>{" "}
                {contextoInicial.estado}
              </span>

              <span>
                <strong>Fuentes:</strong>{" "}
                {fuentesContexto.length}
              </span>

              <span>
                <strong>Hallazgos:</strong>{" "}
                {hallazgosContexto.length}
              </span>
            </div>

            {contextoInicial.sintesis ? (
              <div style={{ marginTop: "20px" }}>
                <h3>Síntesis inicial</h3>

                <p
                  style={{
                    maxWidth: "900px",
                    whiteSpace: "pre-wrap",
                  }}
                >
                  {contextoInicial.sintesis}
                </p>
              </div>
            ) : (
              <p
                style={{
                  marginTop: "20px",
                  opacity: 0.75,
                }}
              >
                La evidencia documental fue incorporada y
                analizada. La síntesis inicial todavía está
                pendiente de construcción y revisión.
              </p>
            )}

            <div style={{ marginTop: "20px" }}>
              <h3>Base documental</h3>

              <p style={{ opacity: 0.75 }}>
                {fuentesContexto.length} fuentes documentales y{" "}
                {hallazgosContexto.length} hallazgos forman
                actualmente la base de conocimiento de T0.
              </p>
            </div>
            
            <button
              type="button"
              className="primary-button"
              onClick={() =>
                onAbrirInformeContextoInicial(
                  contextoInicial,
                  fuentesContexto,
                  hallazgosContexto
                )
              }
            >
              Revisar informe T0
            </button>

          </>
        ) : (
          <p>
            {errorContexto ||
              "Todavía no existe un contexto inicial para este proyecto."}
          </p>
        )}
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <h2>Identidad del proyecto</h2>

        <p style={{ maxWidth: "760px" }}>
          {proyecto.descripcion ||
            "Este proyecto todavía no tiene una descripción definida."}
        </p>

        <div
          style={{
            display: "flex",
            gap: "24px",
            flexWrap: "wrap",
            marginTop: "16px",
            fontSize: "0.9rem",
            opacity: 0.75,
          }}
        >
          <span>
            <strong>Cliente:</strong> {cliente.nombre}
          </span>

          <span>
            <strong>Inicio:</strong>{" "}
            {new Date(
              proyecto.creado_en
            ).toLocaleDateString("es-AR")}
          </span>
        </div>
      </section>
      
      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <h2>Marco de análisis</h2>

        <p>
          Explicá en lenguaje natural qué querés
          comprender en este proyecto. DATOS utilizará
          este marco para orientar el análisis de la
          información vinculada al proyecto.
        </p>

        <textarea
          value={marcoAnalisis}
          onChange={(event) => {
            setMarcoAnalisis(event.target.value);
            setMarcoGuardado(false);
          }}
          placeholder="Ej.: ¿Qué queremos conocer o analizar en este proyecto?"
          rows={7}
          style={{
            width: "100%",
            boxSizing: "border-box",
            marginTop: "12px",
            padding: "12px",
            resize: "vertical",
          }}
        />

        <div
          style={{
            marginTop: "12px",
            display: "flex",
            alignItems: "center",
            gap: "12px",
          }}
        >
          <button
            type="button"
            onClick={guardarMarcoAnalisis}
            disabled={guardandoMarco}
            style={{
              padding: "10px 16px",
              cursor: guardandoMarco
                ? "default"
                : "pointer",
            }}
          >
            {guardandoMarco
              ? "Guardando..."
              : "Guardar marco"}
          </button>

          {marcoGuardado && (
            <span>
              Marco guardado.
            </span>
          )}
        </div>

        {errorMarco && (
          <p style={{ marginTop: "12px" }}>
            {errorMarco}
          </p>
        )}
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p
          style={{
            margin: 0,
            fontSize: "0.8rem",
            fontWeight: 700,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            opacity: 0.65,
          }}
        >
          Evidencia y producción
        </p>

        <h2 style={{ marginTop: "8px" }}>
          Trabajos del proyecto
        </h2>

        <p
          style={{
            maxWidth: "760px",
            marginBottom: "24px",
            opacity: 0.75,
          }}
        >
          Desde acá se incorporan y consultan los distintos trabajos
          que aportan conocimiento al proyecto.
        </p>

        <div>
          <InvestigacionesProyecto
            proyecto={proyecto}
            onAbrirInvestigacion={onAbrirInvestigacion}
          />
        </div>

        <div style={{ marginTop: "24px" }}>
          <EscuchasProyecto
            proyecto={proyecto}
            onAbrirEscucha={onAbrirEscucha}
          />
          <ObservacionesDigitalesProyecto
            proyecto={proyecto}
            onAbrirObservacion={
              onAbrirObservacionDigital
            }
          />          
        </div>
      </section>

      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <p
          style={{
            margin: 0,
            fontSize: "0.8rem",
            fontWeight: 700,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            opacity: 0.65,
          }}
        >
          Conocimiento integrado
        </p>

        <h2 style={{ marginTop: "8px" }}>
          Inteligencia del proyecto
        </h2>

        <p
          style={{
            maxWidth: "760px",
            marginBottom: "24px",
            opacity: 0.75,
          }}
        >
          DATOS integrará el conocimiento producido por las distintas
          fuentes y trabajos del proyecto para comprender su estado
          actual y su evolución.
        </p>

        <div className="dashboard-cards">
          <article className="dashboard-card">
            <h3>Estado actual</h3>

            <p>
              Lectura integrada del conocimiento disponible sobre el
              objeto de análisis.
            </p>

            <button
              type="button"
              disabled
              style={{
                marginTop: "12px",
                padding: "10px 16px",
                cursor: "not-allowed",
                opacity: 0.6,
              }}
            >
              Ver análisis
            </button>
          </article>

          <article
            className="dashboard-card"
            style={{
              gridColumn: "1 / -1",
            }}
          >
            <h3>Evolución</h3>

            <p>
              Cambios, persistencias y transformaciones observadas
              entre los distintos cortes de conocimiento del proyecto.
            </p>

            <GraficoEvolucionProyecto
              proyectoId={proyecto.id}
            />
          </article>

          <article className="dashboard-card">
            <h3>Informe del proyecto</h3>

            <p>
              Síntesis integrada y trazable del conocimiento acumulado
              en el proyecto.
            </p>

            <button
              type="button"
              disabled
              style={{
                marginTop: "12px",
                padding: "10px 16px",
                cursor: "not-allowed",
                opacity: 0.6,
              }}
            >
              Ver informe
            </button>
          </article>
        </div>
      </section>      
    </div>
  );
}