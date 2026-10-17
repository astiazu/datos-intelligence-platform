# app/services/coordinador_reinspeccion_persistente_service.py
from __future__ import annotations

from uuid import UUID

from app.core.database import SessionLocal
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.repositories.publicacion_digital_repository import PublicacionDigitalRepository
from app.services.buscador_contexto_provider import DocumentoNoRecuperableError
from app.services.buscador_contexto_web import BuscadorContextoWeb
from app.services.coordinador_reinspeccion_documental_service import (
    DiagnosticoReinspeccion,
    LoteReinspeccionDocumental,
)
from app.services.reinspeccion_documental_service import ReinspeccionDocumentalService
from app.services.transacciones_reinspeccion_documental_service import (
    TransaccionesReinspeccionDocumentalService,
)


class CoordinadorReinspeccionPersistenteService:
    """Audita reinspecciones e incorpora evidencia documental por corte.

    No recibe una sesión externa: evita confirmar cambios de otros servicios.
    Una excepción inesperada se propaga y deja el intento INICIADO para
    recuperación explícita; nunca se confunde con NO_RECUPERABLE.
    """

    def __init__(self, session_factory=SessionLocal) -> None:
        self.session_factory = session_factory
        self.publicaciones = PublicacionDigitalRepository()
        self.buscador = BuscadorContextoWeb()
        self.comparacion = ReinspeccionDocumentalService()
        self.transacciones = TransaccionesReinspeccionDocumentalService(
            session_factory=session_factory
        )

    def ejecutar(self, *, ejecucion_id: UUID, limite: int = 20) -> LoteReinspeccionDocumental:
        if limite < 1:
            raise ValueError("El límite debe ser mayor que cero.")

        # Materializar solo identificadores y URLs; cerrar la sesión antes de HTTP.
        with self.session_factory() as db:
            ejecucion = db.get(EjecucionObservacionDigital, ejecucion_id)
            if ejecucion is None:
                raise ValueError("La ejecución no existe.")
            if ejecucion.estado != "EN_PROCESO":
                raise ValueError("La ejecución debe estar EN_PROCESO.")
            seleccion = self.publicaciones.listar_para_reinspeccion(
                db=db,
                observacion_digital_id=ejecucion.observacion_digital_id,
                limite=limite,
            )
            publicaciones = [(p.id, p.url_canonica) for p in seleccion]

        diagnosticos: list[DiagnosticoReinspeccion] = []
        estadisticas = {
            "seleccionadas": len(publicaciones),
            "recuperadas": 0,
            "no_recuperables": 0,
            "sin_cambios": 0,
            "modificadas": 0,
            "sin_base_comparable": 0,
        }

        for publicacion_id, url in publicaciones:
            if not url:
                raise ValueError("La publicación seleccionada no tiene URL.")

            # Commit independiente: queda registro incluso ante caída del proceso.
            intento_id = self.transacciones.iniciar(
                ejecucion_id=ejecucion_id,
                publicacion_id=publicacion_id,
                url_solicitada=url,
            )

            try:
                # Sin sesión ni bloqueo de base abiertos durante HTTP.
                documento = self.buscador.recuperar(url)
            except DocumentoNoRecuperableError as exc:
                motivo = str(exc)[:500]
                self.transacciones.finalizar(
                    intento_id=intento_id,
                    estado="FALLIDO",
                    estado_recuperacion="NO_RECUPERABLE",
                    motivo=motivo,
                )
                estadisticas["no_recuperables"] += 1
                diagnosticos.append(DiagnosticoReinspeccion(
                    publicacion_id=publicacion_id,
                    url=url,
                    recuperacion="NO_RECUPERABLE",
                    comparacion="NO_APLICA",
                    evidencia_anterior_id=None,
                    recuperado_en=None,
                    hash_anterior=None,
                    hash_actual=None,
                    motivo=motivo,
                ))
                continue

            # La comparación es de solo lectura y usa una sesión breve propia.
            # Una excepción inesperada deja el intento INICIADO (auditable).
            with self.session_factory() as db:
                resultado = self.comparacion.comparar_con_anterior(
                    db=db,
                    publicacion_id=publicacion_id,
                    ejecucion_actual_id=ejecucion_id,
                    contenido_actual=documento.contenido,
                )

            estado = resultado.comparacion.estado
            # Evidencia del corte actual y auditoría se confirman juntas.
            # También se incorpora cuando SIN_CAMBIOS: es una nueva observación.
            self.transacciones.incorporar_y_finalizar(
                intento_id=intento_id,
                contenido=documento.contenido,
                estado_comparacion=estado,
                evidencia_anterior_id=resultado.evidencia_anterior_id,
                url_recuperada=getattr(documento, "url_final", None),
                hash_anterior=resultado.comparacion.hash_anterior,
                hash_actual=resultado.comparacion.hash_actual,
            )
            estadisticas["recuperadas"] += 1
            estadisticas[{
                "SIN_CAMBIOS": "sin_cambios",
                "MODIFICADO": "modificadas",
                "SIN_BASE_COMPARABLE": "sin_base_comparable",
            }[estado]] += 1
            diagnosticos.append(DiagnosticoReinspeccion(
                publicacion_id=publicacion_id,
                url=url,
                recuperacion="RECUPERADA",
                comparacion=estado,
                evidencia_anterior_id=resultado.evidencia_anterior_id,
                recuperado_en=documento.recuperado_en,
                hash_anterior=resultado.comparacion.hash_anterior,
                hash_actual=resultado.comparacion.hash_actual,
                motivo=None,
            ))

        return LoteReinspeccionDocumental(
            ejecucion_id=ejecucion_id,
            diagnosticos=diagnosticos,
            estadisticas=estadisticas,
        )
