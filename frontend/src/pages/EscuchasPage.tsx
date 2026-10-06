// frontend\src\pages\EscuchasPage.tsx
import { useEffect, useMemo, useState } from "react";

import type {
  Cliente,
  EscuchaResumen,
  Proyecto,
} from "../types";

import {
  actualizarEscucha,
  crearEscucha,
  obtenerEscuchasPorCliente,
} from "../api/escuchas";

import {
  obtenerProyectosPorCliente,
} from "../api/proyectos";


type FiltroEscucha =
  | "todas"
  | "exploratorias"
  | "vinculadas";


type EscuchasPageProps = {
  cliente: Cliente;
  onAbrirEscucha: (
    escucha: EscuchaResumen
  ) => void;
  onAbrirBiblioteca: () => void;
};


export function EscuchasPage({
  cliente,
  onAbrirEscucha,
  onAbrirBiblioteca,
}: EscuchasPageProps) {
  const [escuchas, setEscuchas] =
    useState<EscuchaResumen[]>([]);

  const [proyectos, setProyectos] =
    useState<Proyecto[]>([]);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [filtro, setFiltro] =
    useState<FiltroEscucha>("todas");

  const [
    mostrarFormulario,
    setMostrarFormulario,
  ] = useState(false);

  const [nombre, setNombre] =
    useState("");

  const [descripcion, setDescripcion] =
    useState("");

  const [creando, setCreando] =
    useState(false);

  const [
    proyectoElegidoPorEscucha,
    setProyectoElegidoPorEscucha,
  ] = useState<Record<string, string>>({});

  const [
    escuchaVinculando,
    setEscuchaVinculando,
  ] = useState<string | null>(null);


  useEffect(() => {
    void cargarDatos();
  }, [cliente.id]);


  async function cargarDatos() {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      setCargando(false);
      return;
    }

    setCargando(true);
    setError(null);

    try {
      const [
        escuchasData,
        proyectosData,
      ] = await Promise.all([
        obtenerEscuchasPorCliente(
          cliente.id,
          token
        ),
        obtenerProyectosPorCliente(
          cliente.id,
          token
        ),
      ]);

      setEscuchas(escuchasData);
      setProyectos(proyectosData);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudieron cargar los datos de escucha."
      );
    } finally {
      setCargando(false);
    }
  }


  const proyectosPorId = useMemo(() => {
    const mapa = new Map<string, Proyecto>();

    for (const proyecto of proyectos) {
      mapa.set(proyecto.id, proyecto);
    }

    return mapa;
  }, [proyectos]);


  const escuchasFiltradas = useMemo(() => {
    if (filtro === "exploratorias") {
      return escuchas.filter(
        (escucha) =>
          escucha.proyecto_id === null
      );
    }

    if (filtro === "vinculadas") {
      return escuchas.filter(
        (escucha) =>
          escucha.proyecto_id !== null
      );
    }

    return escuchas;
  }, [escuchas, filtro]);


  const cantidadExploratorias =
    escuchas.filter(
      (escucha) =>
        escucha.proyecto_id === null
    ).length;

  const cantidadVinculadas =
    escuchas.length -
    cantidadExploratorias;


  async function guardarEscucha() {
    const nombreLimpio = nombre.trim();

    if (!nombreLimpio) {
      setError(
        "Ingresá un nombre para la escucha."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setCreando(true);
    setError(null);

    try {
      const nuevaEscucha =
        await crearEscucha(
          {
            cliente_id: cliente.id,
            proyecto_id: null,
            nombre: nombreLimpio,
            descripcion:
              descripcion.trim() || null,
          },
          token
        );

      setEscuchas((actuales) => [
        nuevaEscucha,
        ...actuales,
      ]);

      setNombre("");
      setDescripcion("");
      setMostrarFormulario(false);

      /*
       * La dejamos visible inmediatamente
       * como exploratoria.
       */
      setFiltro("todas");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo crear la escucha."
      );
    } finally {
      setCreando(false);
    }
  }


  async function vincularAProyecto(
    escucha: EscuchaResumen
  ) {
    const proyectoId =
      proyectoElegidoPorEscucha[
        escucha.id
      ];

    if (!proyectoId) {
      setError(
        "Seleccioná un proyecto antes de vincular la escucha."
      );
      return;
    }

    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setError("No hay una sesión activa.");
      return;
    }

    setEscuchaVinculando(escucha.id);
    setError(null);

    try {
      const actualizada =
        await actualizarEscucha(
          escucha.id,
          {
            proyecto_id: proyectoId,
          },
          token
        );

      setEscuchas((actuales) =>
        actuales.map((item) =>
          item.id === escucha.id
            ? actualizada
            : item
        )
      );

      setProyectoElegidoPorEscucha(
        (actuales) => {
          const copia = { ...actuales };

          delete copia[escucha.id];

          return copia;
        }
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo vincular la escucha al proyecto."
      );
    } finally {
      setEscuchaVinculando(null);
    }
  }


  return (
    <div>
      <header className="investigacion-header">
        <div>
          <p className="dashboard-eyebrow">
            Escucha
          </p>

          <h1 className="dashboard-title">
            Mis escuchas
          </h1>

          <p className="dashboard-user">
            {cliente.nombre}
          </p>
        </div>
      </header>


      <section className="dashboard-section">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "16px",
            flexWrap: "wrap",
          }}
        >
          <div>
            <p className="dashboard-eyebrow">
              Observación y análisis
            </p>

            <h2>Escuchas del cliente</h2>

            <p>
              Creá escuchas exploratorias o
              trabajá con las ya vinculadas a
              proyectos.
            </p>
          </div>

          <button
            type="button"
            onClick={() => {
              setMostrarFormulario(
                (actual) => !actual
              );

              setError(null);
            }}
            style={{
              padding: "10px 16px",
              cursor: "pointer",
            }}
          >
            {mostrarFormulario
              ? "Cancelar"
              : "+ Nueva escucha"}
          </button>
        </div>


        {mostrarFormulario && (
          <div
            style={{
              marginTop: "20px",
              padding: "18px",
              border:
                "1px solid #cbd5e1",
              borderRadius: "10px",
              background: "#f8fafc",
            }}
          >
            <h3>
              Nueva escucha exploratoria
            </h3>

            <p>
              Se crea sin proyecto. Podrás
              asociarla más adelante sin perder
              sus evidencias.
            </p>

            <label>
              Nombre

              <input
                type="text"
                value={nombre}
                onChange={(event) =>
                  setNombre(
                    event.target.value
                  )
                }
                maxLength={200}
                style={{
                  display: "block",
                  width: "100%",
                  boxSizing: "border-box",
                  marginTop: "6px",
                  padding: "10px",
                }}
              />
            </label>

            <label
              style={{
                display: "block",
                marginTop: "14px",
              }}
            >
              Descripción

              <textarea
                value={descripcion}
                onChange={(event) =>
                  setDescripcion(
                    event.target.value
                  )
                }
                rows={4}
                style={{
                  display: "block",
                  width: "100%",
                  boxSizing: "border-box",
                  marginTop: "6px",
                  padding: "10px",
                  resize: "vertical",
                }}
              />
            </label>

            <button
              type="button"
              onClick={guardarEscucha}
              disabled={creando}
              style={{
                marginTop: "16px",
                padding: "10px 16px",
                cursor: creando
                  ? "default"
                  : "pointer",
              }}
            >
              {creando
                ? "Creando..."
                : "Crear escucha"}
            </button>
          </div>
        )}


        {error && (
          <div
            style={{
              marginTop: "16px",
              padding: "12px 14px",
              borderRadius: "8px",
              background: "#fff7ed",
              border: "1px solid #fdba74",
              color: "#9a3412",
            }}
          >
            {error}
          </div>
        )}


        <div
          style={{
            display: "flex",
            gap: "8px",
            flexWrap: "wrap",
            marginTop: "24px",
          }}
        >
          <button
            type="button"
            onClick={() =>
              setFiltro("todas")
            }
            disabled={
              filtro === "todas"
            }
          >
            Todas ({escuchas.length})
          </button>

          <button
            type="button"
            onClick={() =>
              setFiltro(
                "exploratorias"
              )
            }
            disabled={
              filtro ===
              "exploratorias"
            }
          >
            Exploratorias (
            {cantidadExploratorias})
          </button>

          <button
            type="button"
            onClick={() =>
              setFiltro(
                "vinculadas"
              )
            }
            disabled={
              filtro ===
              "vinculadas"
            }
          >
            Vinculadas (
            {cantidadVinculadas})
          </button>
        </div>


        {cargando ? (
          <p style={{ marginTop: "20px" }}>
            Cargando escuchas...
          </p>
        ) : escuchasFiltradas.length === 0 ? (
          <p style={{ marginTop: "20px" }}>
            No hay escuchas para este filtro.
          </p>
        ) : (
          <div
            className="dashboard-cards"
            style={{
              marginTop: "20px",
            }}
          >
            {escuchasFiltradas.map(
              (escucha) => {
                const vinculada =
                  escucha.proyecto_id !== null;

                const proyecto =
                  escucha.proyecto_id
                    ? proyectosPorId.get(
                        escucha.proyecto_id
                      )
                    : null;

                const vinculando =
                  escuchaVinculando ===
                  escucha.id;

                return (
                  <article
                    key={escucha.id}
                    className="dashboard-card"
                    style={{
                      position: "relative",
                      overflow: "hidden",

                      border: vinculada
                        ? "2px solid #10b981"
                        : "2px solid #f59e0b",

                      borderLeft: vinculada
                        ? "8px solid #10b981"
                        : "8px solid #f59e0b",

                      background: vinculada
                        ? "#ecfdf5"
                        : "#fffbeb",

                      boxShadow: vinculada
                        ? "0 4px 14px rgba(16, 185, 129, 0.12)"
                        : "0 4px 14px rgba(245, 158, 11, 0.12)",
                    }}
                  >
                    <span
                      style={{
                        display:
                          "inline-block",
                        marginBottom: "12px",
                        padding: "5px 9px",
                        borderRadius: "999px",

                        background: vinculada
                          ? "#d1fae5"
                          : "#fef3c7",

                        color: vinculada
                          ? "#065f46"
                          : "#92400e",

                        border: vinculada
                          ? "1px solid #6ee7b7"
                          : "1px solid #fcd34d",

                        fontSize: "12px",
                        fontWeight: 800,
                        letterSpacing:
                          "0.04em",
                      }}
                    >
                      {vinculada
                        ? "● VINCULADA"
                        : "● EXPLORATORIA · SIN PROYECTO"}
                    </span>


                    <h3
                      style={{
                        marginTop: 0,
                      }}
                    >
                      {escucha.nombre}
                    </h3>


                    <p>
                      {escucha.descripcion ||
                        "Sin descripción"}
                    </p>


                    <p>
                      <strong>
                        Proyecto:
                      </strong>{" "}

                      {vinculada
                        ? proyecto?.nombre ||
                          "Proyecto asociado"
                        : "Sin proyecto asociado"}
                    </p>


                    <p>
                      <strong>
                        Creada:
                      </strong>{" "}

                      {new Date(
                        escucha.creado_en
                      ).toLocaleDateString(
                        "es-AR"
                      )}
                    </p>


                    {!vinculada && (
                      <div
                        style={{
                          marginTop: "16px",
                          padding: "12px",
                          borderRadius: "8px",
                          background:
                            "rgba(255,255,255,0.70)",
                          border:
                            "1px solid #fde68a",
                        }}
                      >
                        <strong>
                          Vincular a proyecto
                        </strong>

                        {proyectos.length === 0 ? (
                          <p
                            style={{
                              marginBottom: 0,
                            }}
                          >
                            Este cliente todavía
                            no tiene proyectos.
                          </p>
                        ) : (
                          <>
                            <select
                              value={
                                proyectoElegidoPorEscucha[
                                  escucha.id
                                ] || ""
                              }
                              onChange={(
                                event
                              ) => {
                                setProyectoElegidoPorEscucha(
                                  (
                                    actuales
                                  ) => ({
                                    ...actuales,
                                    [escucha.id]:
                                      event
                                        .target
                                        .value,
                                  })
                                );
                              }}
                              style={{
                                display:
                                  "block",
                                width: "100%",
                                marginTop:
                                  "8px",
                                padding:
                                  "9px",
                              }}
                            >
                              <option value="">
                                Seleccionar
                                proyecto...
                              </option>

                              {proyectos.map(
                                (item) => (
                                  <option
                                    key={
                                      item.id
                                    }
                                    value={
                                      item.id
                                    }
                                  >
                                    {
                                      item.nombre
                                    }
                                  </option>
                                )
                              )}
                            </select>

                            <button
                              type="button"
                              onClick={() =>
                                void vincularAProyecto(
                                  escucha
                                )
                              }
                              disabled={
                                vinculando
                              }
                              style={{
                                marginTop:
                                  "8px",
                                padding:
                                  "9px 12px",
                                cursor:
                                  vinculando
                                    ? "default"
                                    : "pointer",
                              }}
                            >
                              {vinculando
                                ? "Vinculando..."
                                : "Vincular"}
                            </button>
                          </>
                        )}
                      </div>
                    )}


                    <button
                      type="button"
                      onClick={() =>
                        onAbrirEscucha(
                          escucha
                        )
                      }
                      style={{
                        marginTop: "16px",
                        padding:
                          "10px 14px",
                        cursor: "pointer",
                      }}
                    >
                      Abrir escucha
                    </button>
                  </article>
                );
              }
            )}
          </div>
        )}
      </section>


      <section
        className="dashboard-section"
        style={{
          marginTop: "24px",
        }}
      >
        <p className="dashboard-eyebrow">
          Evidencia
        </p>

        <h2>
          Biblioteca de evidencias
        </h2>

        <p>
          Administrá las fuentes, contextos y
          capturas disponibles para las
          escuchas de este cliente.
        </p>

        <button
          type="button"
          onClick={onAbrirBiblioteca}
          style={{
            marginTop: "12px",
            padding: "10px 16px",
            cursor: "pointer",
          }}
        >
          Abrir biblioteca
        </button>
      </section>
    </div>
  );
}