// .\frontend\src\pages\EscuchaDetallePage.tsx

import {
  useEffect,
  useState,
} from "react";

import type {
  Cliente,
  Proyecto,
  EscuchaResumen,
  Fuente,
  ContextoFuente,
  Ingesta,
} from "../types";

import {
  obtenerFuentesPorCliente,
} from "../api/fuentes";

import {
  obtenerContextosPorFuente,
} from "../api/contextos";

import {
  obtenerContextosPorEscucha,
  vincularContextoAEscucha,
} from "../api/escuchasContextos";

import type {
  EscuchaContexto,
} from "../api/escuchasContextos";

import {
  importarPdfEnContexto,
  obtenerIngesta,
} from "../api/ingestas";

import {
  actualizarEscucha,
} from "../api/escuchas";

type EscuchaDetallePageProps = {
  cliente: Cliente;
  proyecto?: Proyecto | null;
  escucha: EscuchaResumen;
  onEscuchaActualizada: (
    escucha: EscuchaResumen
  ) => void;  
  onVolver: () => void;
  textoVolver?: string;
  onAbrirEvidencia: (
    fuente: Fuente,
    contexto: ContextoFuente
  ) => void;
  onAbrirResultado: (
    fuente: Fuente,
    contexto: ContextoFuente,
    ingesta: Ingesta
  ) => void;
};

type Evidencia = {
  fuente: Fuente;
  contexto: ContextoFuente;
};


export function EscuchaDetallePage({
  cliente,
  proyecto,
  escucha,
  onEscuchaActualizada,
  onVolver,
  textoVolver = "← Volver a escuchas",
  onAbrirEvidencia,
  onAbrirResultado,
}: EscuchaDetallePageProps)  {
  const [evidencias, setEvidencias] =
    useState<Evidencia[]>([]);

  const [vinculos, setVinculos] =
    useState<EscuchaContexto[]>([]);

  const [mostrarDisponibles, setMostrarDisponibles] =
    useState(false);

  const [cargando, setCargando] =
    useState(true);

  const [vinculandoId, setVinculandoId] =
    useState<string | null>(null);

  const [error, setError] =
    useState<string | null>(null);

  const [mostrarNuevaCaptura, setMostrarNuevaCaptura] =
    useState(false);

  const [contextoCapturaId, setContextoCapturaId] =
    useState("");

  const [archivoPdf, setArchivoPdf] =
    useState<File | null>(null);

  const [fechaCaptura, setFechaCaptura] =
    useState("");

  const [procesandoCaptura, setProcesandoCaptura] =
    useState(false);

  const [marcoAnalisis, setMarcoAnalisis] =
    useState(escucha.marco_analisis ?? "");

  const [guardandoMarco, setGuardandoMarco] =
    useState(false);

  const [mensajeMarco, setMensajeMarco] =
    useState<string | null>(null);
    
async function handleGuardarMarco() {
  const token =
    localStorage.getItem("access_token");

  if (!token) {
    setMensajeMarco(
      "No se encontró la sesión."
    );
    return;
  }

  setGuardandoMarco(true);
  setMensajeMarco(null);

try {
  const escuchaActualizada =
    await actualizarEscucha(
      escucha.id,
      {
        marco_analisis:
          marcoAnalisis.trim() || null,
      },
      token
    );

  onEscuchaActualizada(
    escuchaActualizada
  );

  setMarcoAnalisis(
    escuchaActualizada.marco_analisis ?? ""
  );

  setMensajeMarco(
    "Marco de interpretación guardado."
  );
  } catch (err) {
    setMensajeMarco(
      err instanceof Error
        ? err.message
        : "No se pudo guardar el Marco de interpretación."
    );
  } finally {
    setGuardandoMarco(false);
  }
}    
  useEffect(() => {
    async function cargar() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      setCargando(true);
      setError(null);

      try {
        const [
          fuentes,
          vinculosActuales,
        ] = await Promise.all([
          obtenerFuentesPorCliente(
            cliente.id,
            token
          ),
          obtenerContextosPorEscucha(
            escucha.id,
            token
          ),
        ]);

        const contextosPorFuente =
          await Promise.all(
            fuentes.map(async (fuente) => {
              const contextos =
                await obtenerContextosPorFuente(
                  fuente.id,
                  token
                );

              return contextos.map(
                (contexto): Evidencia => ({
                  fuente,
                  contexto,
                })
              );
            })
          );

        setEvidencias(
          contextosPorFuente.flat()
        );

        setVinculos(vinculosActuales);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "No se pudieron cargar las evidencias."
        );
      } finally {
        setCargando(false);
      }
    }

    cargar();
  }, [cliente.id, escucha.id]);


  const idsVinculados = new Set(
    vinculos.map(
      (vinculo) => vinculo.contexto_id
    )
  );


  const evidenciasVinculadas =
    evidencias.filter((evidencia) =>
      idsVinculados.has(
        evidencia.contexto.id
      )
    );


  const evidenciasDisponibles =
    evidencias.filter((evidencia) =>
      !idsVinculados.has(
        evidencia.contexto.id
      )
    );


  async function handleVincular(
    evidencia: Evidencia
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No se encontró la sesión.");
      return;
    }

    setVinculandoId(
      evidencia.contexto.id
    );
    setError(null);

    try {
      const nuevoVinculo =
        await vincularContextoAEscucha(
          {
            escucha_id: escucha.id,
            contexto_id:
              evidencia.contexto.id,
          },
          token
        );

      setVinculos((actuales) => [
        ...actuales,
        nuevoVinculo,
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo vincular la evidencia."
      );
    } finally {
      setVinculandoId(null);
    }
  }


  async function handleProcesarNuevaCaptura() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No se encontró la sesión.");
      return;
    }

    const evidencia = evidencias.find(
      (item) => item.contexto.id === contextoCapturaId
    );

    if (!evidencia) {
      setError("Seleccioná el contexto observado.");
      return;
    }

    if (!archivoPdf) {
      setError("Seleccioná un archivo PDF.");
      return;
    }

    if (!fechaCaptura) {
      setError("Indicá la fecha y hora de captura.");
      return;
    }

    setProcesandoCaptura(true);
    setError(null);

    try {
      const fechaIso = new Date(fechaCaptura).toISOString();

      const resultadoImportacion = await importarPdfEnContexto(
        evidencia.contexto.id,
        archivoPdf,
        fechaIso,
        token
      );

      const nuevaIngesta = await obtenerIngesta(
        resultadoImportacion.ingesta_id,
        token
      );

      if (!idsVinculados.has(evidencia.contexto.id)) {
        const nuevoVinculo = await vincularContextoAEscucha(
          {
            escucha_id: escucha.id,
            contexto_id: evidencia.contexto.id,
          },
          token
        );

        setVinculos((actuales) => [
          ...actuales,
          nuevoVinculo,
        ]);
      }

      setArchivoPdf(null);
      setFechaCaptura("");
      setContextoCapturaId("");
      setMostrarNuevaCaptura(false);

      onAbrirResultado(
        evidencia.fuente,
        evidencia.contexto,
        nuevaIngesta
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo procesar la nueva captura."
      );
    } finally {
      setProcesandoCaptura(false);
    }
  }


  return (
    <div>
      <header className="dashboard-header">
        <p className="dashboard-eyebrow">
          Escucha
        </p>

        <h1 className="dashboard-title">
          {escucha.nombre}
        </h1>

        <p className="dashboard-user">
          {cliente.nombre}
          {proyecto
            ? ` · ${proyecto.nombre}`
            : " · Escucha exploratoria"}
        </p>
      </header>


      <section className="dashboard-section">
        <h2>Información de la escucha</h2>

        <p>
          <strong>Descripción:</strong>{" "}
          {escucha.descripcion ||
            "Sin descripción"}
        </p>

        <p>
          <strong>Estado:</strong>{" "}
          {proyecto
            ? "Vinculada a proyecto"
            : "Exploratoria · sin proyecto"}
        </p>

        <p>
          <strong>Proyecto:</strong>{" "}
          {proyecto
            ? proyecto.nombre
            : "Sin proyecto asociado"}
        </p>
        <div
          style={{
            marginTop: "20px",
            display: "grid",
            gap: "8px",
          }}
        >
          <label htmlFor="marco-interpretacion">
            <strong>Marco de interpretación</strong>
          </label>

          <p
            style={{
              margin: 0,
              opacity: 0.75,
            }}
          >
            Define cómo debe interpretarse la evidencia
            de esta Escucha en particular.
          </p>

          <textarea
            id="marco-interpretacion"
            value={marcoAnalisis}
            onChange={(event) => {
              setMarcoAnalisis(event.target.value);
              setMensajeMarco(null);
            }}
            disabled={guardandoMarco}
            rows={8}
            placeholder="Escribí el Marco de interpretación de esta Escucha..."
            style={{
              width: "100%",
              boxSizing: "border-box",
              padding: "12px",
              resize: "vertical",
            }}
          />

          <div>
            <button
              type="button"
              onClick={handleGuardarMarco}
              disabled={guardandoMarco}
              style={{
                padding: "10px 16px",
                cursor: guardandoMarco
                  ? "default"
                  : "pointer",
                fontWeight: 700,
              }}
            >
              {guardandoMarco
                ? "Guardando..."
                : "Guardar Marco de interpretación"}
            </button>
          </div>

          {mensajeMarco && (
            <p
              style={{
                margin: 0,
                opacity: 0.85,
              }}
            >
              {mensajeMarco}
            </p>
          )}
        </div>
        <p>
          <strong>Creada:</strong>{" "}
          {new Date(
            escucha.creado_en
          ).toLocaleDateString("es-AR")}
        </p>

        <button
          type="button"
          onClick={onVolver}
          style={{
            marginTop: "20px",
            padding: "10px 16px",
            cursor: "pointer",
          }}
        >
          {textoVolver}
        </button>
      </section>


      <section
        className="dashboard-section"
        style={{ marginTop: "24px" }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "16px",
            flexWrap: "wrap",
          }}
        >
          <h2>Evidencias de la escucha</h2>

          <div
            style={{
              display: "flex",
              gap: "10px",
              flexWrap: "wrap",
            }}
          >
            <button
              type="button"
              onClick={() =>
                setMostrarNuevaCaptura(
                  (actual) => !actual
                )
              }
              style={{
                padding: "10px 16px",
                cursor: "pointer",
                fontWeight: 700,
              }}
            >
              {mostrarNuevaCaptura
                ? "Cerrar nueva captura"
                : "+ Analizar nueva evidencia"}
            </button>

            <button
              type="button"
              onClick={() =>
                setMostrarDisponibles(
                  (actual) => !actual
                )
              }
              style={{
                padding: "10px 16px",
                cursor: "pointer",
              }}
            >
              {mostrarDisponibles
                ? "Cerrar evidencias existentes"
                : "Usar evidencia existente"}
            </button>
          </div>
        </div>


        {mostrarNuevaCaptura && (
          <div
            style={{
              marginTop: "20px",
              padding: "18px",
              border: "1px solid rgba(255,255,255,0.12)",
              borderRadius: "10px",
            }}
          >
            <h3 style={{ marginTop: 0 }}>
              Nueva captura
            </h3>

            <p style={{ opacity: 0.75 }}>
              Seleccioná el contexto observado al que pertenece
              esta nueva captura. Se creará una nueva Ingesta;
              no un nuevo Contexto.
            </p>

            <label
              style={{
                display: "grid",
                gap: "6px",
                marginTop: "14px",
              }}
            >
              <span>Contexto observado</span>
              <select
                value={contextoCapturaId}
                onChange={(event) =>
                  setContextoCapturaId(event.target.value)
                }
                disabled={procesandoCaptura}
                style={{ padding: "10px" }}
              >
                <option value="">
                  Seleccionar contexto...
                </option>
                {evidencias.map(({ fuente, contexto }) => (
                  <option
                    key={contexto.id}
                    value={contexto.id}
                  >
                    {fuente.nombre} · {contexto.titulo || "Contexto sin título"}
                  </option>
                ))}
              </select>
            </label>

            <label
              style={{
                display: "grid",
                gap: "6px",
                marginTop: "14px",
              }}
            >
              <span>Archivo PDF</span>
              <input
                type="file"
                accept="application/pdf,.pdf"
                disabled={procesandoCaptura}
                onChange={(event) =>
                  setArchivoPdf(
                    event.target.files?.[0] ?? null
                  )
                }
              />
            </label>

            <label
              style={{
                display: "grid",
                gap: "6px",
                marginTop: "14px",
              }}
            >
              <span>Fecha y hora de captura</span>
              <input
                type="datetime-local"
                value={fechaCaptura}
                disabled={procesandoCaptura}
                onChange={(event) =>
                  setFechaCaptura(event.target.value)
                }
                style={{ padding: "10px" }}
              />
            </label>

            <button
              type="button"
              onClick={handleProcesarNuevaCaptura}
              disabled={procesandoCaptura}
              style={{
                marginTop: "18px",
                padding: "10px 16px",
                cursor: procesandoCaptura
                  ? "default"
                  : "pointer",
                fontWeight: 700,
              }}
            >
              {procesandoCaptura
                ? "Procesando..."
                : "Procesar nueva captura"}
            </button>
          </div>
        )}


        {error && (
          <p style={{ marginTop: "16px" }}>
            {error}
          </p>
        )}


        {cargando ? (
          <p>Cargando evidencias...</p>
        ) : evidenciasVinculadas.length === 0 ? (
          <p>
            Todavía no hay evidencias vinculadas
            a esta escucha.
          </p>
        ) : (
          <div
            style={{
              display: "grid",
              gap: "12px",
              marginTop: "16px",
            }}
          >
            {evidenciasVinculadas.map(
              ({ fuente, contexto }) => (
                <article
                  key={contexto.id}
                  style={{
                    border:
                      "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "10px",
                    padding: "16px",
                  }}
                >
                  <p
                    style={{
                      margin: "0 0 6px",
                      opacity: 0.7,
                    }}
                  >
                    {fuente.nombre}
                  </p>

                  <h3
                    style={{
                      margin: "0 0 8px",
                    }}
                  >
                    {contexto.titulo ||
                      "Contexto sin título"}
                  </h3>

                  {contexto.descripcion && (
                    <p
                      style={{
                        margin: 0,
                      }}
                    >
                      {contexto.descripcion}
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={() =>
                      onAbrirEvidencia(
                        fuente,
                        contexto
                      )
                    }
                    style={{
                      marginTop: "12px",
                      padding: "8px 14px",
                      cursor: "pointer",
                    }}
                  >
                    Abrir evidencia
                  </button>
                </article>
              )
            )}
          </div>
        )}


        {mostrarDisponibles && (
          <div
            style={{
              marginTop: "28px",
              paddingTop: "20px",
              borderTop:
                "1px solid rgba(255,255,255,0.12)",
            }}
          >
            <h3>
              Evidencias disponibles
            </h3>

            {evidenciasDisponibles.length === 0 ? (
              <p>
                No hay otras evidencias disponibles
                para este cliente.
              </p>
            ) : (
              <div
                style={{
                  display: "grid",
                  gap: "12px",
                  marginTop: "16px",
                }}
              >
                {evidenciasDisponibles.map(
                  ({ fuente, contexto }) => (
                    <article
                      key={contexto.id}
                      style={{
                        border:
                          "1px solid rgba(255,255,255,0.12)",
                        borderRadius: "10px",
                        padding: "16px",
                      }}
                    >
                      <p
                        style={{
                          margin: "0 0 6px",
                          opacity: 0.7,
                        }}
                      >
                        {fuente.nombre}
                      </p>

                      <h3
                        style={{
                          margin: "0 0 8px",
                        }}
                      >
                        {contexto.titulo ||
                          "Contexto sin título"}
                      </h3>

                      {contexto.descripcion && (
                        <p>
                          {contexto.descripcion}
                        </p>
                      )}

                      <button
                        type="button"
                        disabled={
                          vinculandoId ===
                          contexto.id
                        }
                        onClick={() =>
                          handleVincular({
                            fuente,
                            contexto,
                          })
                        }
                        style={{
                          marginTop: "10px",
                          padding: "8px 14px",
                          cursor:
                            vinculandoId ===
                            contexto.id
                              ? "default"
                              : "pointer",
                        }}
                      >
                        {vinculandoId ===
                        contexto.id
                          ? "Vinculando..."
                          : "Vincular"}
                      </button>
                    </article>
                  )
                )}
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
} 