# app/services/coordinador_reinspeccion_documental_service.py

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.repositories.publicacion_digital_repository import PublicacionDigitalRepository
from app.services.buscador_contexto_provider import DocumentoNoRecuperableError
from app.services.buscador_contexto_web import BuscadorContextoWeb
from app.services.reinspeccion_documental_service import ReinspeccionDocumentalService


@dataclass(frozen=True)
class DiagnosticoReinspeccion:
    publicacion_id: UUID
    url: str
    recuperacion: str
    comparacion: str  # SIN_CAMBIOS, MODIFICADO, SIN_BASE_COMPARABLE o NO_APLICA
    evidencia_anterior_id: UUID | None
    recuperado_en: datetime | None
    hash_anterior: str | None
    hash_actual: str | None
    motivo: str | None
    incorporacion: str = "NO_EVALUADA"


@dataclass(frozen=True)
class LoteReinspeccionDocumental:
    ejecucion_id: UUID
    diagnosticos: list[DiagnosticoReinspeccion]
    estadisticas: dict[str, int]


class CoordinadorReinspeccionDocumentalService:
    """Reinspecciona URLs conocidas sin persistir, admitir ni interpretar evidencia.

    La ejecución debe existir y estar EN_PROCESO. El servicio NO cambia su estado.
    El resultado es volátil: la auditoría persistente queda para una etapa posterior.
    """

    def __init__(self) -> None:
        self.publicaciones = PublicacionDigitalRepository()
        self.buscador = BuscadorContextoWeb()
        self.comparacion = ReinspeccionDocumentalService()

    def ejecutar(
        self,
        db: Session,
        ejecucion_id: UUID,
        limite: int = 20,
    ) -> LoteReinspeccionDocumental:
        if limite < 1:
            raise ValueError("El límite debe ser mayor que cero.")

        ejecucion = db.get(EjecucionObservacionDigital, ejecucion_id)
        if ejecucion is None:
            raise ValueError("La ejecución no existe.")
        if ejecucion.estado != "EN_PROCESO":
            raise ValueError("La ejecución debe estar EN_PROCESO.") 

        publicaciones = self.publicaciones.listar_para_reinspeccion(
            db=db,
            observacion_digital_id=ejecucion.observacion_digital_id,
            limite=limite,
        )
        diagnosticos: list[DiagnosticoReinspeccion] = []
        estadisticas = {
            "seleccionadas": len(publicaciones),
            "recuperadas": 0,
            "no_recuperables": 0,
            "sin_cambios": 0,
            "modificadas": 0,
            "sin_base_comparable": 0,
        }

        for publicacion in publicaciones:
            url = publicacion.url_canonica
            if not url:
                raise ValueError("La publicación seleccionada no tiene URL.")
            try:
                documento = self.buscador.recuperar(url)
            except DocumentoNoRecuperableError as exc:
                estadisticas["no_recuperables"] += 1
                diagnosticos.append(DiagnosticoReinspeccion(
                    publicacion_id=publicacion.id,
                    url=url,
                    recuperacion="NO_RECUPERABLE",
                    comparacion="NO_APLICA",
                    evidencia_anterior_id=None,
                    recuperado_en=None,
                    hash_anterior=None,
                    hash_actual=None,
                    motivo=str(exc)[:500],
                ))
                continue

            resultado = self.comparacion.comparar_con_anterior(
                db=db,
                publicacion_id=publicacion.id,
                ejecucion_actual_id=ejecucion_id,
                contenido_actual=documento.contenido,
            )
            estado = resultado.comparacion.estado
            estadisticas["recuperadas"] += 1
            estadisticas[{
                "SIN_CAMBIOS": "sin_cambios",
                "MODIFICADO": "modificadas",
                "SIN_BASE_COMPARABLE": "sin_base_comparable",
            }[estado]] += 1
            diagnosticos.append(DiagnosticoReinspeccion(
                publicacion_id=publicacion.id,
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




