// frontend\src\components\evidenciass\EvidenciasAdmitidasFlash.tsx


import type {
  MetricasDigitales,
  ResultadoCoordinacionDigital,
} from "../../api/busquedaDigital";

type EvidenciaFlash =
  ResultadoCoordinacionDigital["evidencias"][number] & {
    titulo_inventario?: string;
    descripcion_inventario?: string;
    verificacion_marco?: {
      estado?: string;
      fundamento?: string;
      facetas?: string;
    };
  };

type Props = {
  coordinacion: ResultadoCoordinacionDigital | null;
  consultando: boolean;
  metricasRanking: Record<string, MetricasDigitales>;
};

const numero = (n: number) => n.toLocaleString("es-AR");

function tieneMetricas(
  m: MetricasDigitales | null | undefined,
): boolean {
  return Boolean(
    m &&
      [
        m.me_gusta,
        m.comentarios,
        m.compartidos,
        m.visualizaciones,
      ].some(
        (v) => typeof v === "number" && Number.isFinite(v),
      ),
  );
}

function valor(n: number | null | undefined): string {
  return n == null ? "N/D" : numero(n);
}

export function EvidenciasAdmitidasFlash({
  coordinacion,
  consultando,
  metricasRanking,
}: Props) {
  const evidencias = (
    coordinacion?.evidencias_informe_flash ?? []
  ) as EvidenciaFlash[];

  const metricaDe = (
    evidencia: EvidenciaFlash,
  ): MetricasDigitales | null =>
    metricasRanking[evidencia.url] ??
    (tieneMetricas(evidencia.datos) ? evidencia.datos : null);

  const conDatos = evidencias.filter((e) =>
    tieneMetricas(metricaDe(e)),
  ).length;

  const pendientes = evidencias.length - conDatos;

  return (
    <section className="informe-flash__seccion">
      <h2>Evidencias admitidas por el Marco</h2>

      {!coordinacion ? (
        <p role="status">
          {consultando
            ? "Recuperando el inventario coordinado..."
            : "El coordinador no devolvió datos; no se pueden presentar admisiones."}
        </p>
      ) : (
        <>
          <p className="informe-flash__descripcion">
            Inventario completo:{" "}
            {numero(coordinacion.inventario_total)} enlaces ·
            admisiones contextuales:{" "}
            {numero(evidencias.length)} · con métricas
            numéricas: {numero(conDatos)} · pendientes
            de datos: {numero(pendientes)} · otros
            hallazgos conservados:{" "}
            {numero(
              coordinacion.inventario_total -
                evidencias.length,
            )}.
            Las admisiones no certifican identidad
            ni autorizan atribuir impacto.
          </p>

          <details style={{ marginTop: 16 }}>
            <summary
              style={{
                cursor: "pointer",
                fontWeight: 700,
              }}
            >
              Ver las {numero(evidencias.length)} evidencias
              admitidas preliminarmente por el Marco
            </summary>

            <div style={{ marginTop: 16 }}>
              {evidencias.length === 0 && (
                <p className="informe-flash__sin-datos">
                  No hay evidencias admitidas
                  preliminarmente.
                </p>
              )}

              {evidencias.map((e, indice) => {
                const m = metricaDe(e);

                return (
                  <article
                    key={e.url}
                    className="informe-flash__panel"
                    style={{ marginBottom: 12 }}
                  >
                    <h3>
                      {indice + 1}. {e.plataforma} ·{" "}
                      {e.titulo_inventario || e.url}
                    </h3>

                    <p>
                      <a
                        href={e.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Abrir evidencia original
                      </a>
                    </p>

                    {e.descripcion_inventario && (
                      <p>{e.descripcion_inventario}</p>
                    )}

                    <p className="informe-flash__descripcion">
                      Faceta:{" "}
                      {e.verificacion_marco?.facetas ||
                        "No determinada"}{" "}
                      · fundamento:{" "}
                      {e.verificacion_marco?.fundamento ||
                        "No informado"}{" "}
                      · recuperación:{" "}
                      {e.estado_recuperacion} · fuente:{" "}
                      {e.procedencia_recuperacion ||
                        "No informada"}.
                    </p>

                    <p className="informe-flash__descripcion">
                      Autor informado:{" "}
                      {m?.autor || "N/D"} · Publicación:{" "}
                      {m?.publicado_en || "N/D"} ·
                      visualizaciones:{" "}
                      {valor(m?.visualizaciones)} ·
                      me gusta: {valor(m?.me_gusta)} ·
                      comentarios: {valor(m?.comentarios)} ·
                      compartidos: {valor(m?.compartidos)}.
                    </p>
                  </article>
                );
              })}
            </div>
          </details>
        </>
      )}
    </section>
  );
}




