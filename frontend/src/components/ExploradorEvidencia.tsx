// frontend\src\components\ExploradorEvidencia.tsx
import {
  useEffect,
  useMemo,
  useState,
} from "react";

import type {
  ContextoFuente,
  Contenido,
  Ingesta,
} from "../types";

import {
  obtenerContenidosPorIngesta,
} from "../api/contenidos";


type ExploradorEvidenciaProps = {
  contexto: ContextoFuente;
  ingesta: Ingesta;
};


const REGISTROS_POR_PAGINA = 50;


function obtenerInteraccionVisible(
  contenido: Contenido,
): string | null {
  const interacciones = contenido.interacciones;

  if (!interacciones) {
    return null;
  }

  const valor = interacciones["visible_raw"];

  if (
    typeof valor === "string" ||
    typeof valor === "number"
  ) {
    return String(valor);
  }

  return null;
}


export function ExploradorEvidencia({
  contexto,
  ingesta,
}: ExploradorEvidenciaProps) {
  const [contenidos, setContenidos] =
    useState<Contenido[]>([]);

  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  const [busqueda, setBusqueda] = useState("");
  const [tipo, setTipo] = useState("TODOS");
  const [pagina, setPagina] = useState(1);


  useEffect(() => {
    async function cargarContenidos() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError("No se encontró la sesión.");
        setCargando(false);
        return;
      }

      try {
        const data =
          await obtenerContenidosPorIngesta(
            ingesta.id,
            token,
          );

        setContenidos(data);
      } catch {
        setError(
          "No se pudo cargar la evidencia de la ingesta.",
        );
      } finally {
        setCargando(false);
      }
    }

    cargarContenidos();
  }, [ingesta.id]);


  const contenidosFiltrados = useMemo(() => {
    const termino =
      busqueda.trim().toLocaleLowerCase();

    return contenidos.filter((contenido) => {
      const coincideTipo =
        tipo === "TODOS" ||
        contenido.tipo === tipo;

      if (!coincideTipo) {
        return false;
      }

      if (!termino) {
        return true;
      }

      const texto =
        contenido.texto_original ?? "";

      const autor =
        contenido.autor_visible_original ?? "";

      const respondeA =
        contenido.responde_a_visible ?? "";

      return (
        texto.toLocaleLowerCase().includes(termino) ||
        autor.toLocaleLowerCase().includes(termino) ||
        respondeA.toLocaleLowerCase().includes(termino)
      );
    });
  }, [contenidos, busqueda, tipo]);


  useEffect(() => {
    setPagina(1);
  }, [busqueda, tipo]);


  const totalPaginas = Math.max(
    1,
    Math.ceil(
      contenidosFiltrados.length /
        REGISTROS_POR_PAGINA,
    ),
  );

  const inicio =
    (pagina - 1) * REGISTROS_POR_PAGINA;

  const fin = Math.min(
    inicio + REGISTROS_POR_PAGINA,
    contenidosFiltrados.length,
  );

  const contenidosPagina =
    contenidosFiltrados.slice(inicio, fin);


  return (
    <section className="dashboard-section">
      <div>
        <p className="dashboard-eyebrow">
          Evidencia del contexto
        </p>

        <h2>
          {contexto.titulo ??
            "Explorador de evidencia"}
        </h2>

        <p>
          Contenidos originales recuperados de la
          fuente. La evidencia se conserva separada
          de cualquier interpretación posterior.
        </p>
      </div>


      {cargando && (
        <p>Cargando evidencia...</p>
      )}


      {!cargando && error && (
        <p>{error}</p>
      )}


      {!cargando && !error && (
        <>
          <div className="evidencia-toolbar">
            <input
              type="search"
              value={busqueda}
              onChange={(event) =>
                setBusqueda(event.target.value)
              }
              placeholder="Buscar por texto, autor o respuesta..."
              className="evidencia-busqueda"
            />

            <select
              value={tipo}
              onChange={(event) =>
                setTipo(event.target.value)
              }
              className="evidencia-filtro"
            >
              <option value="TODOS">
                Todos los tipos
              </option>

              <option value="COMENTARIO">
                Comentarios
              </option>

              <option value="RESPUESTA">
                Respuestas
              </option>
            </select>
          </div>


          <div className="evidencia-resumen">
            <strong>
              {contenidosFiltrados.length}
            </strong>{" "}
            de {contenidos.length} contenidos
          </div>


          {contenidosFiltrados.length === 0 ? (
            <p>
              No se encontraron contenidos con los
              filtros seleccionados.
            </p>
          ) : (
            <>
              <div className="evidencia-lista">
                {contenidosPagina.map((contenido) => {
                  const interaccion =
                    obtenerInteraccionVisible(
                      contenido,
                    );

                  return (
                    <article
                      key={contenido.id}
                      className="evidencia-fila"
                    >
                      <div className="evidencia-autor">
                        <strong>
                          {contenido
                            .autor_visible_original ??
                            "Autor no identificado"}
                        </strong>

                        <span>
                          {contenido.tipo}
                        </span>
                      </div>


                      <div className="evidencia-contenido">
                        {contenido.responde_a_visible && (
                          <div className="evidencia-respuesta">
                            ↳ Responde a{" "}
                            {
                              contenido
                                .responde_a_visible
                            }
                          </div>
                        )}

                        <p>
                          {contenido.texto_original ??
                            "Sin texto recuperado"}
                        </p>
                      </div>


                      <div className="evidencia-datos">
                        {contenido
                          .fecha_visible_original && (
                          <span>
                            {
                              contenido
                                .fecha_visible_original
                            }
                          </span>
                        )}

                        {interaccion !== null && (
                          <span>
                            Visible: {interaccion}
                          </span>
                        )}

                        <span>
                          {
                            contenido
                              .confianza_extraccion
                          }
                        </span>

                        {contenido.editado && (
                          <span>Editado</span>
                        )}

                        {contenido.truncado && (
                          <span>Truncado</span>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>


              <div className="evidencia-paginacion">
                <span>
                  {inicio + 1}–{fin} de{" "}
                  {contenidosFiltrados.length}
                </span>

                <div>
                  <button
                    type="button"
                    className="secondary-button"
                    disabled={pagina === 1}
                    onClick={() =>
                      setPagina((actual) =>
                        Math.max(1, actual - 1),
                      )
                    }
                  >
                    ← Anterior
                  </button>

                  <span>
                    Página {pagina} de {totalPaginas}
                  </span>

                  <button
                    type="button"
                    className="secondary-button"
                    disabled={
                      pagina === totalPaginas
                    }
                    onClick={() =>
                      setPagina((actual) =>
                        Math.min(
                          totalPaginas,
                          actual + 1,
                        ),
                      )
                    }
                  >
                    Siguiente →
                  </button>
                </div>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
