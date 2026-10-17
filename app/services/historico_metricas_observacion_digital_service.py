"""Serie de métricas O1…On. Solo lectura; sin inferir valores ausentes."""
from __future__ import annotations
from uuid import UUID
from sqlalchemy.orm import Session
from app.repositories.historico_metricas_observacion_digital_repository import HistoricoMetricasObservacionDigitalRepository
from app.services.comparacion_metricas_observacion_digital import CAMPOS, comparar_metricas


class HistoricoMetricasObservacionDigitalService:
    def __init__(self):
        self.repository = HistoricoMetricasObservacionDigitalRepository()

    def obtener(self, db: Session, observacion_digital_id: UUID, publicacion_id: UUID | None = None) -> list[dict]:
        filas = self.repository.listar(db, observacion_digital_id, publicacion_id)
        resultado = []
        anterior_por_publicacion = {}
        for pub_id, url, ejec_id, corte, estado, fecha, *valores in filas:
            metricas = dict(zip(CAMPOS, valores))
            anterior = anterior_por_publicacion.get(pub_id)
            # No saltar cortes sin medición: si falta O2, O1->O3 NO es consecutivo.
            consecutivo = anterior is not None and corte == anterior['numero_corte'] + 1
            cambios = comparar_metricas(anterior['metricas'], metricas) if consecutivo else None
            resultado.append({
                'publicacion_id': str(pub_id), 'url_canonica': url,
                'ejecucion_id': str(ejec_id), 'numero_corte': corte,
                'estado_ejecucion': estado, 'observado_en': fecha.isoformat() if fecha else None,
                'metricas': metricas,
                'comparacion_con_corte': anterior['numero_corte'] if consecutivo else None,
                'cambios': {k: {'anterior': v.anterior, 'actual': v.actual,
                                'diferencia': v.diferencia, 'estado': v.estado}
                            for k, v in cambios.items()} if cambios else None,
            })
            anterior_por_publicacion[pub_id] = {'numero_corte': corte, 'metricas': metricas}
        return resultado

    def obtener_capturas_sociales(self, observacion_digital_id: UUID) -> list[dict]:
        """Serie de snapshots por publicación, independiente de la serie O1…On.

        Solo lectura: utiliza el listado existente y el comparador transversal.
        No presupone que las intervenciones visibles sean las mismas en cada captura.
        """
        from app.services.capturas_sociales_service import listar

        campos = (
            "reacciones_publicacion", "comentarios_publicacion",
            "compartidos_publicacion", "reacciones_comentarios",
            "reacciones_respuestas",
        )
        registros = []
        for captura in listar(observacion_digital_id):
            identidad = captura.get("identidad_publicacion")
            datos = captura.get("metricas_interaccion")
            if not identidad or not isinstance(datos, dict):
                continue

            metricas_publicacion = datos.get("metricas") or {}
            niveles = datos.get("interacciones_por_nivel") or {}

            def contador(nombre: str) -> int | None:
                item = metricas_publicacion.get(nombre) or {}
                valor = item.get("valor")
                return valor if item.get("estado") == "OBSERVADO" and type(valor) is int and valor >= 0 else None

            def suma_visible(nivel: str) -> int | None:
                item = niveles.get(nivel) or {}
                # Cero observado solo si se inspeccionaron intervenciones del nivel;
                # ausencia de contadores no significa cero.
                con = item.get("con_contador")
                valor = item.get("reacciones_observadas")
                return valor if type(con) is int and con > 0 and type(valor) is int and valor >= 0 else None

            fecha = datos.get("fecha_captura") or captura.get("recibida_en")
            registros.append({
                "captura_id": captura.get("captura_id"),
                "identidad_publicacion": identidad,
                "fecha_captura": fecha,
                "metricas": {
                    "reacciones_publicacion": contador("reacciones"),
                    "comentarios_publicacion": contador("comentarios"),
                    "compartidos_publicacion": contador("compartidos"),
                    "reacciones_comentarios": suma_visible("COMENTARIO"),
                    "reacciones_respuestas": suma_visible("RESPUESTA"),
                },
                "cobertura": {
                    nivel: {
                        clave: (niveles.get(nivel) or {}).get(clave)
                        for clave in ("intervenciones", "con_contador", "sin_contador")
                    }
                    for nivel in ("COMENTARIO", "RESPUESTA")
                },
            })

        registros.sort(key=lambda r: (
            r["identidad_publicacion"], r["fecha_captura"] or "", r["captura_id"] or ""
        ))
        anterior_por_publicacion = {}
        for registro in registros:
            identidad = registro["identidad_publicacion"]
            anterior = anterior_por_publicacion.get(identidad)
            cambios = comparar_metricas(
                anterior["metricas"], registro["metricas"], campos=campos
            ) if anterior else None
            registro["comparacion_con_captura"] = anterior["captura_id"] if anterior else None
            registro["cambios"] = {
                clave: {
                    "anterior": valor.anterior, "actual": valor.actual,
                    "diferencia": valor.diferencia, "estado": valor.estado,
                }
                for clave, valor in cambios.items()
            } if cambios else None
            registro["advertencia"] = (
                "Las diferencias de sumas visibles pueden reflejar distinta cobertura "
                "de comentarios y respuestas; no equivalen necesariamente a crecimiento neto."
            )
            anterior_por_publicacion[identidad] = registro
        return registros
