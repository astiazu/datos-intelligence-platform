// frontend\src\pages\InformeContextoInicialPage.tsx

import { useState } from "react";

import type {
  ContextoInicialProyecto,
  FuenteContextoProyecto,
  HallazgoContextoProyecto,
} from "../api/contextoInicialProyecto";

import {
  aprobarContextoInicial,
  generarInformeContextoInicial,
  obtenerContextoInicialPorProyecto,
} from "../api/contextoInicialProyecto";

import { InformeContextoInicial } from "../components/informes/InformeContextoInicial";

type InformeContextoInicialPageProps = {
  contextoInicial: ContextoInicialProyecto;
  fuentes: FuenteContextoProyecto[];
  hallazgos: HallazgoContextoProyecto[];
  onVolver: () => void;
};

export function InformeContextoInicialPage({
  contextoInicial,
  fuentes,
  hallazgos,
  onVolver,
}: InformeContextoInicialPageProps) {
  const [contexto, setContexto] =
    useState<ContextoInicialProyecto>(contextoInicial);

  const [procesando, setProcesando] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const [mensaje, setMensaje] =
    useState<string | null>(null);

  const estaAprobado =
    contexto.estado === "APROBADO";

  async function recargarContexto(
    token: string
  ) {
    const actualizado =
      await obtenerContextoInicialPorProyecto(
        contexto.proyecto_id,
        token
      );

    setContexto(actualizado);
  }

  async function regenerarInforme() {
    if (estaAprobado) {
      return;
    }

    const confirmar = window.confirm(
      "¿Regenerar el informe T0?\n\n" +
        "La síntesis y el informe estructurado actuales " +
        "serán reemplazados por una nueva generación basada " +
        "en la evidencia disponible."
    );

    if (!confirmar) {
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setProcesando(true);
    setError(null);
    setMensaje(null);

    try {
      await generarInformeContextoInicial(
        contexto.id,
        token
      );

      await recargarContexto(token);

      setMensaje(
        "El informe T0 fue regenerado correctamente."
      );
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo regenerar el informe T0."
      );
    } finally {
      setProcesando(false);
    }
  }

  async function aprobarInforme() {
    if (estaAprobado) {
      return;
    }

    const confirmar = window.confirm(
      "¿Aprobar el estado inicial T0?\n\n" +
        "Una vez aprobado quedará cerrado como línea base " +
        "del proyecto y no podrá modificarse."
    );

    if (!confirmar) {
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setProcesando(true);
    setError(null);
    setMensaje(null);

    try {
      const actualizado =
        await aprobarContextoInicial(
          contexto.id,
          token
        );

      setContexto(actualizado);

      setMensaje(
        "T0 aprobado. La línea base del proyecto quedó cerrada."
      );
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo aprobar el estado inicial T0."
      );
    } finally {
      setProcesando(false);
    }
  }

  return (
    <div className="informe-contexto-inicial-page">
      <div className="informe-contexto-inicial-page__ui">
        <header className="investigacion-header">
          <div>
            <p className="dashboard-eyebrow">
              Proyecto · Línea base T0
            </p>

            <h1 className="dashboard-title">
              Informe inicial
            </h1>

            <p className="dashboard-user">
              {contexto.objeto_analisis}
            </p>
          </div>

          <div
            className="informe-contexto-inicial-page__acciones"
            style={{
              display: "flex",
              gap: "0.75rem",
              alignItems: "center",
              flexWrap: "wrap",
            }}
          >
            <button
              type="button"
              className="secondary-button"
              onClick={onVolver}
              disabled={procesando}
            >
              ← Volver al proyecto
            </button>

            <button
              type="button"
              className="secondary-button"
              onClick={() => window.print()}
              disabled={procesando}
            >
              Imprimir informe
            </button>

            {!estaAprobado && (
              <>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={regenerarInforme}
                  disabled={procesando}
                >
                  {procesando
                    ? "Procesando..."
                    : "Regenerar informe"}
                </button>

                <button
                  type="button"
                  className="primary-button"
                  onClick={aprobarInforme}
                  disabled={procesando}
                >
                  Aprobar T0
                </button>
              </>
            )}
          </div>
        </header>

        {estaAprobado && (
          <section className="dashboard-section">
            <p>
              <strong>T0 aprobado.</strong>{" "}
              Esta línea base quedó cerrada
              {contexto.aprobado_en
                ? ` el ${new Date(
                    contexto.aprobado_en
                  ).toLocaleString("es-AR")}.`
                : "."}
            </p>
          </section>
        )}

        {error && (
          <section className="dashboard-section">
            <p>{error}</p>
          </section>
        )}

        {mensaje && (
          <section className="dashboard-section">
            <p>{mensaje}</p>
          </section>
        )}
      </div>

      <div className="informe-contexto-inicial-page__documento">
        <InformeContextoInicial
          contexto={contexto}
          fuentes={fuentes}
          hallazgos={hallazgos}
        />
      </div>
    </div>
  );
}