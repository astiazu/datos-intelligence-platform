# app\services\generador_sintesis_contexto_inicial_service.py

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.hallazgo_contexto_proyecto_repository import (
    HallazgoContextoProyectoRepository,
)
from app.repositories.plan_investigacion_contexto_repository import (
    PlanInvestigacionContextoRepository,
)
from app.repositories.proyecto_repository import (
    ProyectoRepository,
)
from app.schemas.sintesis_contexto_inicial import (
    SintesisContextoInicialResultado,
)
from app.services.sintetizador_contexto_gemini import (
    GeminiSintetizadorContextoInicial,
)


class GeneradorSintesisContextoInicialService:

    def __init__(self):
        self.contexto_repository = (
            ContextoInicialProyectoRepository()
        )
        self.proyecto_repository = ProyectoRepository()
        self.plan_repository = (
            PlanInvestigacionContextoRepository()
        )
        self.hallazgo_repository = (
            HallazgoContextoProyectoRepository()
        )
        self.sintetizador = (
            GeminiSintetizadorContextoInicial()
        )

    def generar(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> SintesisContextoInicialResultado:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto inicial no encontrado",
            )

        if contexto.estado == "APROBADO":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto inicial ya está aprobado "
                    "y no puede regenerarse."
                ),
            )

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            contexto.proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        plan = self.plan_repository.obtener_actual_por_contexto(
            db,
            contexto.id,
        )

        if not plan:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto inicial no tiene un plan "
                    "de investigación."
                ),
            )

        hallazgos = (
            self.hallazgo_repository.listar_por_contexto(
                db,
                contexto.id,
            )
        )

        if not hallazgos:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto inicial no tiene hallazgos "
                    "documentados."
                ),
            )

        hallazgos_entrada = []

        for hallazgo in hallazgos:
            hallazgos_entrada.append(
                {
                    "id": str(hallazgo.id),
                    "contenido": hallazgo.contenido,
                    "categoria": hallazgo.categoria,
                    "incertidumbre": hallazgo.incertidumbre,
                    "fuentes": [
                        {
                            "id": str(fuente.id),
                            "titulo": fuente.titulo,
                            "url": fuente.url,
                            "tipo": fuente.tipo,
                            "publicado_en": (
                                fuente.publicado_en.isoformat()
                                if fuente.publicado_en
                                else None
                            ),
                            "consultado_en": (
                                fuente.consultado_en.isoformat()
                                if fuente.consultado_en
                                else None
                            ),
                            "metadatos": fuente.metadatos,
                        }
                        for fuente in hallazgo.fuentes
                    ],
                }
            )

        resultado = self.sintetizador.sintetizar(
            objeto_analisis=contexto.objeto_analisis,
            ambito=contexto.ambito,
            proposito=contexto.proposito,
            marco_analisis=proyecto.marco_analisis,
            objetivo_plan=plan.objetivo,
            preguntas=plan.preguntas,
            ejes=plan.ejes,
            hallazgos=hallazgos_entrada,
        )

        contexto.sintesis = resultado.sintesis
        contexto.informe_estructurado = resultado.model_dump(mode="json")
        self.contexto_repository.guardar(
            db,
            contexto,
        )

        return resultado