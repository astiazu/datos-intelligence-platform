import type { EjecucionIndiceExterno } from "../../api/historialIndicesExternos";

type Props = {
  historialIndices: EjecucionIndiceExterno[];
  cargandoHistorial: boolean;
  errorHistorial: string | null;
  procesando: boolean;
  onActualizar: () => void;
  onAbrir: (item: EjecucionIndiceExterno) => void;
  onActualizarMetricas: (item: EjecucionIndiceExterno) => void;
};

export function HistorialInvestigaciones({
  historialIndices,
  cargandoHistorial,
  errorHistorial,
  procesando,
  onActualizar,
  onAbrir,
  onActualizarMetricas,
}: Props) {
  // Una tarjeta por investigación (Marco y período); conservar el historial original.
  const informesVigentes = Array.from(
    historialIndices.reduce((porInvestigacion, item) => {
      const clave = JSON.stringify([
        item.marco.consulta.trim().replace(/\s+/g, " ").toLocaleLowerCase(),
        item.marco.periodo.desde,
        item.marco.periodo.hasta,
      ]);
      const anterior = porInvestigacion.get(clave);
      const fechaActual = Date.parse(item.guardado_en);
      const fechaAnterior = anterior ? Date.parse(anterior.guardado_en) : -Infinity;
      if (!anterior || (Number.isFinite(fechaActual) &&
          (!Number.isFinite(fechaAnterior) || fechaActual > fechaAnterior)) ||
          (fechaActual === fechaAnterior && item.ejecucion_id > anterior.ejecucion_id)) {
        porInvestigacion.set(clave, item);
      }
      return porInvestigacion;
    }, new Map<string, EjecucionIndiceExterno>()).values(),
  ).sort((a, b) => (Date.parse(b.guardado_en) || 0) - (Date.parse(a.guardado_en) || 0));

  return (
        <div style={{ borderTop: "1px solid #d1d5db", paddingTop: 20, marginBottom: 24 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <div>
              <h2 style={{ margin: 0 }}>Informes guardados</h2>
              <p style={{ margin: "6px 0 0", color: "#64748b", fontSize: 13 }}>
                Última actualización de cada investigación. Las versiones anteriores se conservan para auditoría.
              </p>
            </div>
            <button type="button" disabled={cargandoHistorial} onClick={onActualizar}>
              {cargandoHistorial ? "Consultando..." : "Actualizar listado"}
            </button>
          </div>
          {errorHistorial && <p role="alert" style={{ color: "#b42318" }}>{errorHistorial}</p>}
          {historialIndices.length === 0 && !cargandoHistorial && <p>No hay informes archivados todavía.</p>}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 330px), 1fr))", gap: 14, marginTop: 16 }}>
            {informesVigentes.map((item) => {
              const partesMarco = item.marco.consulta.split(";").map((parte) => parte.trim());
              const entidad = partesMarco[0] || "Investigación sin título";
              const descripcion = partesMarco.slice(1).filter(Boolean).join(" · ");
              return (
                <article key={item.ejecucion_id} style={{ padding: 16, border: "1px solid #dce3eb", borderRadius: 12, background: "#fff", boxShadow: "0 2px 8px rgba(15, 23, 42, 0.05)", display: "flex", flexDirection: "column", gap: 10, minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 10 }}>
                    <h3 style={{ margin: 0, fontSize: 17, lineHeight: 1.3, overflowWrap: "anywhere" }}>{entidad}</h3>
                    <span style={{ flexShrink: 0, fontSize: 11, fontWeight: 600, padding: "4px 8px", borderRadius: 20, background: "#e8f3ee", color: "#226747" }}>Vigente</span>
                  </div>
                  {descripcion && <p title={item.marco.consulta} style={{ margin: 0, color: "#526174", fontSize: 12, lineHeight: 1.5, overflow: "hidden", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflowWrap: "anywhere" }}>{descripcion}</p>}
                  <div style={{ display: "flex", gap: 12, flexWrap: "wrap", fontSize: 12, color: "#526174" }}>
                    <span><strong style={{ color: "#172b4d" }}>{item.total_publicaciones_flash}</strong> publicaciones</span>
                    <span>Actualizado: {new Date(item.guardado_en).toLocaleString("es-AR", { hourCycle: "h23" })}</span>
                  </div>
                  <p style={{ margin: 0, color: "#64748b", fontSize: 11 }}>
                    {item.consolidacion?.tipo === "RECONSTRUCCION_OFFLINE"
                      ? `${item.consolidacion.evidencias_admitidas_total ?? item.total_indice} evidencias admitidas · ${item.consolidacion.evidencias_originales_meta_ai ?? 0} originales Meta AI · ${item.consolidacion.evidencias_descubiertas_datos ?? 0} descubiertas por DATOS · ${item.consolidacion.evidencias_admitidas_historicas_recuperadas ?? 0} recuperadas del historial`
                      : `${item.total_indice} del índice externo · ${item.total_youtube_complementarios} YouTube complementarios`}
                  </p>
                  <p style={{ margin: 0, color: "#64748b", fontSize: 11 }}>
                    Período: {item.marco.periodo.desde} al {item.marco.periodo.hasta}
                  </p>
                  <div
                    style={{
                      display: "flex",
                      gap: 8,
                      flexWrap: "wrap",
                      marginTop: "auto",
                    }}
                  >
                    <button
                      type="button"
                      disabled={cargandoHistorial || procesando}
                      onClick={() => onAbrir(item)}
                      style={{
                        padding: "8px 12px",
                        borderRadius: 7,
                        cursor: cargandoHistorial || procesando ? "wait" : "pointer",
                      }}
                    >
                      Abrir informe
                    </button>

                    <button
                      type="button"
                      disabled={cargandoHistorial || procesando}
                      onClick={() => onActualizarMetricas(item)}
                      style={{
                        padding: "8px 12px",
                        borderRadius: 7,
                        cursor: cargandoHistorial || procesando ? "wait" : "pointer",
                      }}
                    >
                      Actualizar métricas
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>

  );
}
