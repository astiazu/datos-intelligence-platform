
import { useState } from "react";

export type EstadoInsightsFlash = {
  texto: string;
  aprobado: boolean;
};

type Props = {
  onAprobacionCambio?: (aprobado: boolean) => void;
  onEstadoCambio?: (estado: EstadoInsightsFlash) => void;
};

export function InsightsFlashEjecutivo({
  onAprobacionCambio,
  onEstadoCambio,
}: Props) {
  const [texto, setTexto] = useState("");
  const [aprobado, setAprobado] = useState(false);

  const actualizarTexto = (valor: string) => {
  setTexto(valor);
  setAprobado(false);

  onAprobacionCambio?.(false);
  onEstadoCambio?.({
      texto: valor,
      aprobado: false,
    });
  };

  const cambiarAprobacion = (valor: boolean) => {
    if (valor && !texto.trim()) return;

    setAprobado(valor);
    onAprobacionCambio?.(valor);

    onEstadoCambio?.({
      texto,
      aprobado: valor,
    });
  };

  const hallazgos = texto
    .split("\n")
    .map((linea) => linea.trim())
    .filter(Boolean);

  return (
    <section className="informe-flash__seccion">
      <h2>Insights de la conversación</h2>

      <div className="insights-flash-editor">
        <p>
          Redactá los principales hallazgos a partir
          de las evidencias acreditadas.
          Utilizá una línea por hallazgo.
        </p>

        <textarea
          value={texto}
          onChange={(event) =>
            actualizarTexto(event.target.value)
          }
          rows={8}
          placeholder="Escribí aquí los hallazgos del análisis..."
          style={{
            width: "100%",
            padding: 12,
            boxSizing: "border-box",
          }}
        />

        <label style={{ display: "block", marginTop: 12 }}>
          <input
            type="checkbox"
            checked={aprobado}
            disabled={!texto.trim()}
            onChange={(event) =>
              cambiarAprobacion(event.target.checked)
            }
          />{" "}
          He revisado los hallazgos y apruebo
          su incorporación al informe ejecutivo.
        </label>
      </div>

      <div className="insights-flash-impresion">
        <h3>Principales hallazgos</h3>

        {aprobado ? (
          <ul>
            {hallazgos.map((hallazgo, indice) => (
              <li key={indice}>{hallazgo}</li>
            ))}
          </ul>
        ) : (
          <p>
            Hallazgos pendientes de revisión y aprobación.
          </p>
        )}
      </div>

      <style>{`
        @media print {
          .insights-flash-editor {
            display: none !important;
          }

          .insights-flash-impresion li {
            margin-bottom: 10px;
            break-inside: avoid;
          }
        }

        @media screen {
          .insights-flash-impresion {
            margin-top: 20px;
          }
        }
      `}</style>
    </section>
  );
}
