// B6.24 · Presentación exploratoria. No adquiere datos ni invoca IA.
import type { RespuestaBusquedaDigital } from "../api/busquedaDigital";

type Props = {
  resultado: RespuestaBusquedaDigital;
  lecturas: number;
  conInteracciones: number;
  conVistas: number;
  procesando: boolean;
};

export default function RadarConversacionInicial({
  resultado, lecturas, conInteracciones, conVistas, procesando,
}: Props) {
  const referencias = resultado.resultados ?? [];
  const descripciones = referencias.filter((r) => Boolean(r.descripcion?.trim())).length;
  const terminos = (resultado.temas_calientes ?? []).slice(0, 12);
  const formato = (n: number) => n.toLocaleString("es-AR");

  return (
    <section className="informe-flash__seccion" aria-label="Radar de Conversación · panorama inicial">
      <p className="informe-flash__eyebrow">DATOS · Radar de Conversación</p>
      <h2>Primer panorama digital</h2>
      <p className="informe-flash__descripcion">
        Diagnóstico exploratorio de la presencia digital de la búsqueda. Separa
        referencias publicadas, métricas disponibles y conversación efectivamente
        recuperada. No equivale a un estudio de opinión pública.
      </p>
      {procesando && (
        <p className="informe-flash__advertencia">
          Las métricas siguen actualizándose. Para conservar un corte estable,
          imprimí cuando finalice el procesamiento.
        </p>
      )}
      <div className="informe-flash__metricas">
        <div className="informe-flash__metrica">
          <span className="informe-flash__metrica-label">Referencias identificadas</span>
          <strong className="informe-flash__metrica-valor">{formato(referencias.length)}</strong>
          <small className="informe-flash__metrica-nota">No son menciones ni publicaciones únicas verificadas</small>
        </div>
        <div className="informe-flash__metrica">
          <span className="informe-flash__metrica-label">Con descripción</span>
          <strong className="informe-flash__metrica-valor">{formato(descripciones)}</strong>
          <small className="informe-flash__metrica-nota">Fragmentos; no necesariamente contenido original</small>
        </div>
        <div className="informe-flash__metrica">
          <span className="informe-flash__metrica-label">Lecturas de métricas</span>
          <strong className="informe-flash__metrica-valor">{formato(lecturas)}</strong>
          <small className="informe-flash__metrica-nota">Sobre {formato(referencias.length)} enlaces candidatos</small>
        </div>
        <div className="informe-flash__metrica">
          <span className="informe-flash__metrica-label">Conversaciones analizadas</span>
          <strong className="informe-flash__metrica-valor">N/D</strong>
          <small className="informe-flash__metrica-nota">Este flujo no acredita textos de comentarios y respuestas</small>
        </div>
      </div>
      <div className="informe-flash__grid" style={{ marginTop: 16 }}>
        <div className="informe-flash__panel">
          <h3>01 · Territorio temático</h3>
          {terminos.length ? (
            <p>{terminos.map((t) => `${t.termino} (${formato(t.frecuencia)})`).join(" · ")}</p>
          ) : <p className="informe-flash__sin-datos">Sin términos disponibles.</p>}
          <p className="informe-flash__descripcion">
            Frecuencias calculadas sobre títulos y descripciones; no miden
            conversación, adhesión ni relevancia social.
          </p>
        </div>
        <div className="informe-flash__panel">
          <h3>02 · Actores en escena</h3>
          <p className="informe-flash__sin-datos">
            Sin identificación semántica auditada de actores, roles y destinatarios.
          </p>
          <p className="informe-flash__descripcion">
            Las menciones en títulos no permiten atribuir posiciones a personas u organizaciones.
          </p>
        </div>
        <div className="informe-flash__panel">
          <h3>03 · Narrativas y conversación</h3>
          <p className="informe-flash__sin-datos">
            No hay clasificación verificable de comentarios, respuestas, sentimiento
            ni acuerdos/desacuerdos en este flujo de Búsqueda Digital.
          </p>
          <p className="informe-flash__descripcion">
            {formato(conInteracciones)} registros tienen cifras de interacción y {formato(conVistas)}
            tienen visualizaciones. Las métricas no revelan el contenido de lo conversado.
          </p>
        </div>
        <div className="informe-flash__panel">
          <h3>04 · Hallazgos y límites</h3>
          <p>
            La evidencia permite describir exposición digital y términos recurrentes
            dentro de los enlaces encontrados. No permite estimar sentimiento,
            perfiles demográficos, usuarios únicos, coordinación de cuentas ni picos horarios
            de conversación.
          </p>
          <p className="informe-flash__descripcion">
            La ausencia de datos no se interpreta como ausencia de actividad.
          </p>
        </div>
      </div>
      <p className="informe-flash__advertencia" style={{ marginTop: 16 }}>
        <strong>Estado de cobertura:</strong> inventario y métricas parciales disponibles.
        No se ha acreditado que se agotaran las vías de recuperación de contenido
        original, comentarios y respuestas. Este Radar no utiliza porcentajes de
        sentimiento ni datos de audiencia de informes de terceros.
      </p>
    </section>
  );
}
