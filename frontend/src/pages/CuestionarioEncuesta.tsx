import {
  useEffect,
  useState,
} from "react";

import type {
  EncuestaSeccion,
  Pregunta,
  PreguntaOpcion,
} from "../types";

import {
  obtenerPreguntasPorEncuesta,
  obtenerOpcionesPregunta,
  crearPregunta,
  editarPregunta,  
  crearOpcionPregunta,
} from "../api/preguntas";

type CuestionarioEncuestaProps = {
  encuestaId: string;
  secciones: EncuestaSeccion[];
  editable: boolean;  
};

type OpcionesPorPregunta = Record<
  string,
  PreguntaOpcion[]
>;

export function CuestionarioEncuesta({
  encuestaId,
  secciones,
  editable,
}: CuestionarioEncuestaProps) {
  const [
    preguntas,
    setPreguntas,
  ] = useState<Pregunta[]>([]);

  const [
    opciones,
    setOpciones,
  ] = useState<OpcionesPorPregunta>({});

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  // -- ESTADO: NUEVA PREGUNTA --
  const [
    seccionNuevaPreguntaId,
    setSeccionNuevaPreguntaId,
  ] = useState<string | null>(null);
  // ------------------------------------------------------
  // DATOS: NUEVA PREGUNTA
  // ------------------------------------------------------

  const [textoNuevaPregunta, setTextoNuevaPregunta] =
    useState("");

  const [tipoNuevaPregunta, setTipoNuevaPregunta] =
    useState("SI_NO");

  const [obligatoriaNuevaPregunta, setObligatoriaNuevaPregunta] =
    useState(false);

  const [guardandoPregunta, setGuardandoPregunta] =
    useState(false);

  const [errorNuevaPregunta, setErrorNuevaPregunta] =
    useState("");
// ------------------------------------------------------
// EDICIÓN DE PREGUNTA
// ------------------------------------------------------

const [preguntaEditandoId, setPreguntaEditandoId] =
  useState<string | null>(null);

const [textoEdicionPregunta, setTextoEdicionPregunta] =
  useState("");

const [tipoEdicionPregunta, setTipoEdicionPregunta] =
  useState("");

const [obligatoriaEdicionPregunta, setObligatoriaEdicionPregunta] =
  useState(false);

const [guardandoEdicionPregunta, setGuardandoEdicionPregunta] =
  useState(false);

const [errorEdicionPregunta, setErrorEdicionPregunta] =
  useState("");

// ------------------------------------------------------
// NUEVA OPCIÓN DE PREGUNTA
// ------------------------------------------------------

const [preguntaAgregandoOpcionId, setPreguntaAgregandoOpcionId] =
  useState<string | null>(null);

const [textoNuevaOpcion, setTextoNuevaOpcion] =
  useState("");

const [guardandoNuevaOpcion, setGuardandoNuevaOpcion] =
  useState(false);

const [errorNuevaOpcion, setErrorNuevaOpcion] =
  useState("");

  useEffect(() => {
    async function cargarCuestionario() {
      const token =
        localStorage.getItem("access_token");

      if (!token) {
        setError(
          "No se encontró la sesión."
        );
        setCargando(false);
        return;
      }

      try {
        const preguntasData =
          await obtenerPreguntasPorEncuesta(
            encuestaId,
            token
          );

        const preguntasOrdenadas = [
          ...preguntasData,
        ].sort(
          (a, b) => a.orden - b.orden
        );

        setPreguntas(
          preguntasOrdenadas
        );

        const resultados =
          await Promise.all(
            preguntasOrdenadas.map(
              async (pregunta) => {
                // Una pregunta inactiva debe seguir
                // visible en el editor para poder
                // reactivarla, pero el backend no
                // permite consultar sus opciones.
                if (!pregunta.activo) {
                  return [
                    pregunta.id,
                    [],
                  ] as const;
                }

                const opcionesPregunta =
                  await obtenerOpcionesPregunta(
                    pregunta.id,
                    token
                  );

                return [
                  pregunta.id,
                  [...opcionesPregunta].sort(
                    (a, b) =>
                      a.orden - b.orden
                  ),
                ] as const;
              }
            )
          );

        const mapaOpciones =
          Object.fromEntries(
            resultados
          ) as OpcionesPorPregunta;

        setOpciones(mapaOpciones);
      } catch {
        setError(
          "No se pudo cargar el cuestionario."
        );
      } finally {
        setCargando(false);
      }
    }

    cargarCuestionario();
  }, [encuestaId]);
// ------------------------------------------------------
// CREAR PREGUNTA
// ------------------------------------------------------

async function handleCrearPregunta(
  seccion: EncuestaSeccion
) {
  const token =
    localStorage.getItem("access_token");

  if (!token) {
    setErrorNuevaPregunta(
      "No se encontró la sesión."
    );
    return;
  }

    if (!textoNuevaPregunta.trim()) {
      setErrorNuevaPregunta(
        "El texto de la pregunta es obligatorio."
      );
      return;
    }

    setGuardandoPregunta(true);
    setErrorNuevaPregunta("");

    try {
      const nuevaPregunta =
        await crearPregunta(
          encuestaId,
          {
            seccion_id: seccion.id,
            texto: textoNuevaPregunta.trim(),
            tipo: tipoNuevaPregunta,
            orden:
              preguntas.length === 0
                ? 1
                : Math.max(
                    ...preguntas.map(
                      (pregunta) =>
                        pregunta.orden
                    )
                  ) + 1,
            obligatoria:
              obligatoriaNuevaPregunta,
          },
          token
        );

      setPreguntas((actuales) =>
        [...actuales, nuevaPregunta].sort(
          (a, b) => a.orden - b.orden
        )
      );

      setOpciones((actuales) => ({
        ...actuales,
        [nuevaPregunta.id]: [],
      }));

      setTextoNuevaPregunta("");
      setTipoNuevaPregunta("SI_NO");
      setObligatoriaNuevaPregunta(false);
      setSeccionNuevaPreguntaId(null);

    } catch {
      setErrorNuevaPregunta(
        "No se pudo crear la pregunta."
      );
    } finally {
      setGuardandoPregunta(false);
    }
  }
  // ------------------------------------------------------
  // EDITAR / GUARDAR PREGUNTA
  // ------------------------------------------------------

  function handleEditarPregunta(
    pregunta: Pregunta
  ) {
    if (preguntaEditandoId === pregunta.id) {
      setPreguntaEditandoId(null);
      setErrorEdicionPregunta("");
      return;
    }

    setPreguntaEditandoId(pregunta.id);
    setTextoEdicionPregunta(pregunta.texto);
    setTipoEdicionPregunta(pregunta.tipo);
    setObligatoriaEdicionPregunta(
      pregunta.obligatoria
    );
    setErrorEdicionPregunta("");
  }

  async function handleGuardarEdicionPregunta(
    pregunta: Pregunta
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      setErrorEdicionPregunta(
        "No se encontró la sesión."
      );
      return;
    }

    if (!textoEdicionPregunta.trim()) {
      setErrorEdicionPregunta(
        "El texto de la pregunta es obligatorio."
      );
      return;
    }

    setGuardandoEdicionPregunta(true);
    setErrorEdicionPregunta("");

    try {
      const preguntaActualizada =
        await editarPregunta(
          pregunta.id,
          {
            texto: textoEdicionPregunta.trim(),
            tipo: tipoEdicionPregunta,
            obligatoria:
              obligatoriaEdicionPregunta,
          },
          token
        );

      setPreguntas((actuales) =>
        actuales
          .map((item) =>
            item.id === preguntaActualizada.id
              ? preguntaActualizada
              : item
          )
          .sort(
            (a, b) => a.orden - b.orden
          )
      );

      setPreguntaEditandoId(null);

    } catch {
      setErrorEdicionPregunta(
        "No se pudo guardar la pregunta."
      );
    } finally {
      setGuardandoEdicionPregunta(false);
    }
  }  
  // ------------------------------------------------------
  // ACTIVAR / DESACTIVAR PREGUNTA
  // ------------------------------------------------------

  async function handleCambiarEstadoPregunta(
    pregunta: Pregunta
  ) {
    const token =
      localStorage.getItem("access_token");

    if (!token) {
      return;
    }

    try {
      const preguntaActualizada =
        await editarPregunta(
          pregunta.id,
          {
            activo: !pregunta.activo,
          },
          token
        );

      setPreguntas((actuales) =>
        actuales.map((item) =>
          item.id === preguntaActualizada.id
            ? preguntaActualizada
            : item
        )
      );
    } catch {
      setError(
        "No se pudo cambiar el estado de la pregunta."
      );
    }
  }  
  if (cargando) {
    return (
      <p>Cargando cuestionario...</p>
    );
  }

  if (error) {
    return <p>{error}</p>;
  }

  if (
    preguntas.length === 0 &&
    secciones.length === 0
  ) {
    return (
      <p>
        Esta versión todavía no tiene
        preguntas registradas.
      </p>
    );
  }

  const preguntasSinSeccion =
    preguntas.filter(
      (pregunta) =>
        pregunta.seccion_id === null
    );
  
  // CREAR OPCIÓN DE PREGUNTA
  async function handleCrearOpcion(
    pregunta: Pregunta
  ) {
    const token = localStorage.getItem("access_token");

    if (!token) return;

    const texto = textoNuevaOpcion.trim();

    if (!texto) {
      setErrorNuevaOpcion(
        "Ingresá el texto de la opción."
      );
      return;
    }

    setGuardandoNuevaOpcion(true);
    setErrorNuevaOpcion("");

    try {
      const opcionesActuales =
        opciones[pregunta.id] ?? [];

      const siguienteOrden =
        opcionesActuales.length === 0
          ? 1
          : Math.max(
              ...opcionesActuales.map(
                (opcion) => opcion.orden
              )
            ) + 1;

      const nuevaOpcion =
        await crearOpcionPregunta(
          pregunta.id,
          {
            // Valor interno automático.
            // El usuario sólo escribe el texto visible.
            valor: `OPCION_${siguienteOrden}`,
            texto,
            orden: siguienteOrden,
            es_otro: false,
          },
          token
        );

      setOpciones((actuales) => ({
        ...actuales,
        [pregunta.id]: [
          ...(actuales[pregunta.id] ?? []),
          nuevaOpcion,
        ],
      }));

      setTextoNuevaOpcion("");
      setPreguntaAgregandoOpcionId(null);
    } catch {
      setErrorNuevaOpcion(
        "No se pudo crear la opción."
      );
    } finally {
      setGuardandoNuevaOpcion(false);
    }
  }

  function handleIniciarAgregarOpcion(
    preguntaId: string
  ) {
    setPreguntaAgregandoOpcionId(preguntaId);
    setTextoNuevaOpcion("");
    setErrorNuevaOpcion("");
  }

  function handleCancelarAgregarOpcion() {
    setPreguntaAgregandoOpcionId(null);
    setTextoNuevaOpcion("");
    setErrorNuevaOpcion("");
  }  

  return (
    <div className="cuestionario">
      {secciones.map((seccion) => {
        const preguntasSeccion =
          preguntas.filter(
            (pregunta) =>
              pregunta.seccion_id ===
              seccion.id
          );

        if (
          preguntasSeccion.length === 0 &&
          !editable
        ) {
          return null;
        }

        return (
          <section
            className="cuestionario-seccion"
            key={seccion.id}
          >
            <div className="cuestionario-seccion-header">
              <span>
                Sección {seccion.orden}
              </span>

              <h3>
                {seccion.titulo}
              </h3>

              {seccion.descripcion && (
                <p>
                  {seccion.descripcion}
                </p>
              )}
              {editable && seccion.activo && (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() =>
                    setSeccionNuevaPreguntaId(
                      (actual) =>
                        actual === seccion.id
                          ? null
                          : seccion.id
                    )
                  }
                >
                  {seccionNuevaPreguntaId === seccion.id
                    ? "Cancelar"
                    : "+ Agregar pregunta"}
                </button>
              )}

              {seccionNuevaPreguntaId === seccion.id && (
                <div
                  className="detail-card"
                  style={{ marginTop: "12px" }}
                >
                  <h4>Nueva pregunta</h4>

                  <label>
                    Texto de la pregunta
                    <input
                      type="text"
                      value={textoNuevaPregunta}
                      onChange={(event) =>
                        setTextoNuevaPregunta(
                          event.target.value
                        )
                      }
                      placeholder="Escriba la pregunta"
                    />
                  </label>

                  <label>
                    Tipo de pregunta
                    <select
                      value={tipoNuevaPregunta}
                      onChange={(event) =>
                        setTipoNuevaPregunta(
                          event.target.value
                        )
                      }
                    >
                      <option value="SI_NO">
                        Sí / No
                      </option>

                      <option value="OPCION_UNICA">
                        Opción única
                      </option>

                      <option value="OPCION_MULTIPLE">
                        Opción múltiple
                      </option>

                      <option value="ESCALA">
                        Escala
                      </option>

                      <option value="NUMERICA">
                        Numérica
                      </option>

                      <option value="ABIERTA_CORTA">
                        Abierta corta
                      </option>

                      <option value="ABIERTA_LARGA">
                        Abierta larga
                      </option>
                    </select>
                  </label>

                  <label>
                    <input
                      type="checkbox"
                      checked={obligatoriaNuevaPregunta}
                      onChange={(event) =>
                        setObligatoriaNuevaPregunta(
                          event.target.checked
                        )
                      }
                    />
                    Pregunta obligatoria
                  </label>
                  {errorNuevaPregunta && (
                    <p>{errorNuevaPregunta}</p>
                  )}

                  <button
                    type="button"
                    className="primary-button"
                    disabled={guardandoPregunta}
                    onClick={() =>
                      handleCrearPregunta(seccion)
                    }
                  >
                    {guardandoPregunta
                      ? "Guardando..."
                      : "Guardar pregunta"}
                  </button>
                </div>
              )}
            </div>

              {preguntasSeccion.map(
                (pregunta) => (
                  <PreguntaVisual
                    key={pregunta.id}
                    pregunta={pregunta}
                    opciones={
                      opciones[pregunta.id] ?? []
                    }
                    editable={editable}
                    preguntaEditandoId={
                      preguntaEditandoId
                    }
                    textoEdicionPregunta={
                      textoEdicionPregunta
                    }
                    setTextoEdicionPregunta={
                      setTextoEdicionPregunta
                    }
                    tipoEdicionPregunta={
                      tipoEdicionPregunta
                    }
                    setTipoEdicionPregunta={
                      setTipoEdicionPregunta
                    }
                    obligatoriaEdicionPregunta={
                      obligatoriaEdicionPregunta
                    }
                    setObligatoriaEdicionPregunta={
                      setObligatoriaEdicionPregunta
                    }
                    guardandoEdicionPregunta={
                      guardandoEdicionPregunta
                    }
                    errorEdicionPregunta={
                      errorEdicionPregunta
                    }
                    onEditar={
                      handleEditarPregunta
                    }
                    onGuardar={
                      handleGuardarEdicionPregunta
                    }
                    onCambiarEstado={
                      handleCambiarEstadoPregunta
                    }
                    preguntaAgregandoOpcionId={
                      preguntaAgregandoOpcionId
                    }
                    textoNuevaOpcion={
                      textoNuevaOpcion
                    }
                    setTextoNuevaOpcion={
                      setTextoNuevaOpcion
                    }
                    guardandoNuevaOpcion={
                      guardandoNuevaOpcion
                    }
                    errorNuevaOpcion={
                      errorNuevaOpcion
                    }
                    onIniciarAgregarOpcion={
                      handleIniciarAgregarOpcion
                    }
                    onCancelarAgregarOpcion={
                      handleCancelarAgregarOpcion
                    }
                    onCrearOpcion={
                      handleCrearOpcion
                    }                    
                  />
                )
              )}
          </section>
        );
      })}

      {preguntasSinSeccion.length >
        0 && (
        <section className="cuestionario-seccion">
          <div className="cuestionario-seccion-header">
            <h3>
              Preguntas generales
            </h3>
          </div>

          {preguntasSinSeccion.map(
            (pregunta) => (
              <PreguntaVisual
                key={pregunta.id}
                pregunta={pregunta}
                opciones={
                  opciones[pregunta.id] ?? []
                }
                editable={editable}
                preguntaEditandoId={preguntaEditandoId}
                textoEdicionPregunta={textoEdicionPregunta}
                setTextoEdicionPregunta={setTextoEdicionPregunta}
                tipoEdicionPregunta={tipoEdicionPregunta}
                setTipoEdicionPregunta={setTipoEdicionPregunta}
                obligatoriaEdicionPregunta={obligatoriaEdicionPregunta}
                setObligatoriaEdicionPregunta={setObligatoriaEdicionPregunta}
                guardandoEdicionPregunta={guardandoEdicionPregunta}
                errorEdicionPregunta={errorEdicionPregunta}
                onEditar={handleEditarPregunta}
                onGuardar={handleGuardarEdicionPregunta}
                onCambiarEstado={handleCambiarEstadoPregunta}
                preguntaAgregandoOpcionId={preguntaAgregandoOpcionId}
                textoNuevaOpcion={textoNuevaOpcion}
                setTextoNuevaOpcion={setTextoNuevaOpcion}
                guardandoNuevaOpcion={guardandoNuevaOpcion}
                errorNuevaOpcion={errorNuevaOpcion}
                onIniciarAgregarOpcion={handleIniciarAgregarOpcion}
                onCancelarAgregarOpcion={handleCancelarAgregarOpcion}
                onCrearOpcion={handleCrearOpcion}                
              />
            )
          )}
        </section>
      )}
    </div>
  );
}

type PreguntaVisualProps = {
  pregunta: Pregunta;
  opciones: PreguntaOpcion[];

  editable: boolean;

  preguntaEditandoId: string | null;

  textoEdicionPregunta: string;
  setTextoEdicionPregunta: React.Dispatch<
    React.SetStateAction<string>
  >;

  tipoEdicionPregunta: string;
  setTipoEdicionPregunta: React.Dispatch<
    React.SetStateAction<string>
  >;

  obligatoriaEdicionPregunta: boolean;
  setObligatoriaEdicionPregunta: React.Dispatch<
    React.SetStateAction<boolean>
  >;

  guardandoEdicionPregunta: boolean;
  errorEdicionPregunta: string;

  onEditar: (pregunta: Pregunta) => void;

  onGuardar: (
    pregunta: Pregunta
  ) => Promise<void>;
  
  onCambiarEstado: (
    pregunta: Pregunta
  ) => Promise<void>;
  preguntaAgregandoOpcionId: string | null;
  textoNuevaOpcion: string;
  setTextoNuevaOpcion: (valor: string) => void;
  guardandoNuevaOpcion: boolean;
  errorNuevaOpcion: string;
  onIniciarAgregarOpcion: (preguntaId: string) => void;
  onCancelarAgregarOpcion: () => void;
  onCrearOpcion: (pregunta: Pregunta) => Promise<void>;
};

function PreguntaVisual({
  pregunta,
  opciones,
  editable,
  preguntaEditandoId,
  textoEdicionPregunta,
  setTextoEdicionPregunta,
  tipoEdicionPregunta,
  setTipoEdicionPregunta,
  obligatoriaEdicionPregunta,
  setObligatoriaEdicionPregunta,
  guardandoEdicionPregunta,
  errorEdicionPregunta,
  onEditar,
  onGuardar,
  onCambiarEstado,
  preguntaAgregandoOpcionId,
  textoNuevaOpcion,
  setTextoNuevaOpcion,
  guardandoNuevaOpcion,
  errorNuevaOpcion,
  onIniciarAgregarOpcion,
  onCancelarAgregarOpcion,
  onCrearOpcion,  
}: PreguntaVisualProps) {
  const estaEditando =
    preguntaEditandoId === pregunta.id;

  return (
    <article className="pregunta-card">
      {estaEditando ? (
        <div className="detail-card">
          <h4>Editar pregunta</h4>

          <label>
            Texto de la pregunta
            <input
              type="text"
              value={textoEdicionPregunta}
              onChange={(event) =>
                setTextoEdicionPregunta(event.target.value)
              }
              placeholder="Escriba la pregunta"
            />
          </label>

          <label>
            Tipo de pregunta
            <select
              value={tipoEdicionPregunta}
              onChange={(event) =>
                setTipoEdicionPregunta(event.target.value)
              }
            >
              <option value="SI_NO">Sí / No</option>
              <option value="OPCION_UNICA">Opción única</option>
              <option value="OPCION_MULTIPLE">Opción múltiple</option>
              <option value="ESCALA">Escala</option>
              <option value="NUMERICA">Numérica</option>
              <option value="ABIERTA_CORTA">Abierta corta</option>
              <option value="ABIERTA_LARGA">Abierta larga</option>
            </select>
          </label>

          <label>
            <input
              type="checkbox"
              checked={obligatoriaEdicionPregunta}
              onChange={(event) =>
                setObligatoriaEdicionPregunta(event.target.checked)
              }
            />
            Pregunta obligatoria
          </label>

          {errorEdicionPregunta && (
            <p>{errorEdicionPregunta}</p>
          )}

          <div>
            <button
              type="button"
              className="primary-button"
              disabled={guardandoEdicionPregunta}
              onClick={() => onGuardar(pregunta)}
            >
              {guardandoEdicionPregunta
                ? "Guardando..."
                : "Guardar cambios"}
            </button>

            <button
              type="button"
              className="secondary-button"
              disabled={guardandoEdicionPregunta}
              onClick={() => onEditar(pregunta)}
            >
              Cancelar
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="pregunta-header">
            <span className="pregunta-numero">
              {pregunta.orden}
            </span>

            <div>
              <h4>{pregunta.texto}</h4>

              <div className="pregunta-meta">
                <span>{pregunta.tipo}</span>

                {pregunta.codigo && (
                  <span>
                    Código:{" "}
                    {pregunta.codigo}
                  </span>
                )}

                {!pregunta.activo && (
                  <span>Inactiva</span>
                )}
              </div>
            </div>

            {editable && (
              <div>
                {pregunta.activo && (
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() =>
                      onEditar(pregunta)
                    }
                  >
                    Editar
                  </button>
                )}

                <button
                  type="button"
                  className="secondary-button"
                  onClick={() =>
                    onCambiarEstado(pregunta)
                  }
                >
                  {pregunta.activo
                    ? "Desactivar"
                    : "Activar"}
                </button>
              </div>
            )}
          </div>

          {pregunta.ayuda && (
            <p className="pregunta-ayuda">
              {pregunta.ayuda}
            </p>
          )}

          {opciones.length > 0 && (
            <div className="pregunta-opciones">
              {opciones.map((opcion) => (
                <div
                  className="pregunta-opcion"
                  key={opcion.id}
                >
                  <span className="opcion-radio">○</span>
                  <span>{opcion.texto}</span>

                  {opcion.es_otro && (
                    <small>Otro</small>
                  )}
                </div>
              ))}
            </div>
          )}
          {editable &&
            pregunta.activo &&
            (pregunta.tipo === "OPCION_UNICA" ||
              pregunta.tipo === "OPCION_MULTIPLE") && (
              <div className="pregunta-opciones-editor">
                {preguntaAgregandoOpcionId === pregunta.id ? (
                  <div className="detail-card">
                    <label>
                      Texto de la opción
                      <input
                        type="text"
                        value={textoNuevaOpcion}
                        onChange={(event) =>
                          setTextoNuevaOpcion(event.target.value)
                        }
                        placeholder="Ej.: Muy buena"
                        autoFocus
                      />
                    </label>

                    {errorNuevaOpcion && (
                      <p>{errorNuevaOpcion}</p>
                    )}

                    <div>
                      <button
                        type="button"
                        className="primary-button"
                        disabled={guardandoNuevaOpcion}
                        onClick={() =>
                          onCrearOpcion(pregunta)
                        }
                      >
                        {guardandoNuevaOpcion
                          ? "Guardando..."
                          : "Guardar opción"}
                      </button>

                      <button
                        type="button"
                        className="secondary-button"
                        disabled={guardandoNuevaOpcion}
                        onClick={onCancelarAgregarOpcion}
                      >
                        Cancelar
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() =>
                      onIniciarAgregarOpcion(pregunta.id)
                    }
                  >
                    + Agregar opción
                  </button>
                )}
              </div>
            )}
          {(pregunta.valor_min !== null ||
            pregunta.valor_max !== null) && (
            <p className="pregunta-rango">
              Rango:{" "}
              {pregunta.valor_min ?? "sin mínimo"}{" "}
              →{" "}
              {pregunta.valor_max ?? "sin máximo"}
            </p>
          )}
        </>
      )}
    </article>
  );
}