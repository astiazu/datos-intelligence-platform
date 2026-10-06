// frontend\src\pages\InformeEscuchaPage.tsx

import { useEffect, useRef, useState } from "react";

import type {
  Cliente,
  Fuente,
  ContextoFuente,
  Ingesta,
} from "../types";

import type { ResultadoSemanticoPersistido, } from "../api/resultadosIngesta";
import {
  obtenerPresentacionSemantica,
} from "../api/resultadosIngesta";

import type {
  PresentacionSemantica,
} from "../api/resultadosIngesta";
import { InformeEscucha } from "../components/informes/InformeEscucha";

type InformeEscuchaPageProps = {
  cliente: Cliente;
  escuchaId: string;
  fuente: Fuente;
  contexto: ContextoFuente;
  ingesta: Ingesta;
  resultadoSemantico: ResultadoSemanticoPersistido;
  onVolver: () => void;
};

export function InformeEscuchaPage({
  cliente,
  escuchaId,  
  fuente,
  contexto,
  ingesta,
  resultadoSemantico,
  onVolver,
}: InformeEscuchaPageProps) {
  const [presentacion, setPresentacion] =
    useState<PresentacionSemantica | null>(null);

  const [cargandoPresentacion, setCargandoPresentacion] =
    useState(true);

  const [errorPresentacion, setErrorPresentacion] =
    useState("");

  const ingestaSolicitadaRef = useRef<string | null>(null);

  const clavePresentacion =
    `${escuchaId}:${ingesta.id}`;

  useEffect(() => {
    async function cargarPresentacion() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setErrorPresentacion("No se encontró la sesión.");
        setCargandoPresentacion(false);
        return;
      }

      try {
        setCargandoPresentacion(true);
        setErrorPresentacion("");

        const data = await obtenerPresentacionSemantica(
          ingesta.id,
          escuchaId,
          token,
        );

        setPresentacion(data);
      } catch (err) {
        setErrorPresentacion(
          err instanceof Error
            ? err.message
            : "No se pudo generar la presentación.",
        );
      } finally {
        setCargandoPresentacion(false);
      }
    }

    if (
      ingestaSolicitadaRef.current ===
      clavePresentacion
    ) {
      return;
    }

    ingestaSolicitadaRef.current =
      clavePresentacion;

    cargarPresentacion();
  }, [clavePresentacion, ingesta.id, escuchaId]);

  return (
    <div className="informe-escucha-page">
      {/* =====================================================
          CONTEXTO DE LA APLICACIÓN
          Visible en pantalla, oculto al imprimir.
      ===================================================== */}
      <div className="informe-escucha-page__ui">
        <header className="investigacion-header">
          <div>
            <p className="dashboard-eyebrow">
              Escucha · Presentación e Informe
            </p>

            <h1 className="dashboard-title">
              {contexto.titulo ?? "Informe de escucha"}
            </h1>

            <p className="dashboard-user">
              {fuente.nombre} · {cliente.nombre}
            </p>
          </div>

          <div
            className="informe-escucha-page__acciones"
            style={{
              display: "flex",
              gap: "0.75rem",
              alignItems: "center",
            }}
          >
            <button
              type="button"
              className="secondary-button"
              onClick={onVolver}
            >
              ← Volver a resultados
            </button>

            <button
              type="button"
              className="primary-button"
              onClick={() => window.print()}
            >
              Imprimir informe
            </button>
          </div>
        </header>

        <section className="dashboard-section">
          <p className="dashboard-eyebrow">
            Presentación de resultados
          </p>

          <h2>Informe de la captura</h2>

          <p className="resultados-explicacion">
            Síntesis, visualizaciones y evidencias del análisis
            realizado sobre esta captura.
          </p>

          <div
            className="dashboard-cards"
            style={{ marginTop: "1.5rem" }}
          >
            <article className="dashboard-card">
              <span className="card-label">
                Fecha de captura
              </span>

              <h3>
                {new Date(
                  ingesta.fecha_captura,
                ).toLocaleDateString()}
              </h3>

              <p>
                Evidencia correspondiente a esta captura.
              </p>
            </article>

            <article className="dashboard-card">
              <span className="card-label">
                Fuente
              </span>

              <h3>{fuente.nombre}</h3>

              <p>
                Origen de la evidencia analizada.
              </p>
            </article>
          </div>
        </section>
      </div>

      {/* =====================================================
          ESTADOS DE CARGA
          No forman parte del documento imprimible.
      ===================================================== */}
      {cargandoPresentacion && (
        <section className="dashboard-section informe-escucha-page__estado">
          <p>Generando presentación de resultados...</p>
        </section>
      )}

      {errorPresentacion && (
        <section className="dashboard-section informe-escucha-page__estado">
          <p>{errorPresentacion}</p>
        </section>
      )}

      {/* =====================================================
          DOCUMENTO
      ===================================================== */}
      {presentacion && (
        <div className="informe-escucha-page__documento">
          <InformeEscucha
            resultadoSemantico={resultadoSemantico}
            presentacion={presentacion}
          />
        </div>
      )}
    </div>
  );
}