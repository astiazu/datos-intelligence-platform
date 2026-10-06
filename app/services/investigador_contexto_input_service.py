# app\services\investigador_contexto_input_service.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.plan_investigacion_contexto_repository import (
    PlanInvestigacionContextoRepository,
)
from app.schemas.investigador_contexto import (
    DocumentoInvestigadorContexto,
    InvestigadorContextoInput,
)
from app.services.corpus_contexto_service import CorpusContextoService


class InvestigadorContextoInputService:
    """
    Construye el input controlado que DATOS entrega
    al proveedor de IA.

    No ejecuta IA.
    No modifica evidencia.
    No genera hallazgos.
    """

    def __init__(self) -> None:
        self.contextos = ContextoInicialProyectoRepository()
        self.planes = PlanInvestigacionContextoRepository()
        self.corpus = CorpusContextoService()

    def construir(
        self,
        db: Session,
        contexto_id: UUID,
        plan_id: UUID,
    ) -> InvestigadorContextoInput:

        contexto = self.contextos.obtener_por_id(
            db,
            contexto_id,
        )

        if contexto is None:
            raise ValueError(
                f"Contexto Inicial inexistente: {contexto_id}"
            )

        plan = self.planes.obtener_por_id(
            db,
            plan_id,
        )

        if plan is None:
            raise ValueError(
                f"Plan de Investigación inexistente: {plan_id}"
            )

        if plan.contexto_id != contexto.id:
            raise ValueError(
                "El Plan de Investigación no pertenece "
                "al Contexto Inicial indicado."
            )

        corpus = self.corpus.construir(
            db,
            contexto_inicial_id=contexto.id,
            plan_id=plan.id,
        )

        documentos = [
            DocumentoInvestigadorContexto(
                contenido_id=documento.contenido_id,
                ingesta_id=documento.ingesta_id,
                contexto_fuente_id=documento.contexto_fuente_id,
                fuente_id=documento.fuente_id,
                fuente=documento.fuente,
                url=documento.url,
                titulo=documento.titulo,
                texto=documento.texto,
                fecha_origen=documento.fecha_origen,
                autor=documento.autor,
                consulta=documento.consulta,
                eje=documento.eje,
                pregunta=documento.pregunta,
            )
            for documento in corpus
        ]

        return InvestigadorContextoInput(
            contexto_id=contexto.id,
            plan_id=plan.id,
            objeto_analisis=contexto.objeto_analisis,
            ambito=contexto.ambito,
            proposito=contexto.proposito,
            objetivo=plan.objetivo,
            preguntas=list(plan.preguntas or []),
            ejes=list(plan.ejes or []),
            criterios_fuente=list(plan.criterios_fuente or []),
            exclusiones=list(plan.exclusiones or []),
            documentos=documentos,
        )