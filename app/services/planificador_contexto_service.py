# app\services\planificador_contexto_service.py

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.schemas.planificador_contexto import (
    GenerarPlanContextoRequest,
    PlanificadorContextoInput,
    PropuestaPlanInvestigacion,
)

from app.models.plan_investigacion_contexto import (
    PlanInvestigacionContexto,
)
from app.repositories.plan_investigacion_contexto_repository import (
    PlanInvestigacionContextoRepository,
)

from app.services.planificador_contexto_gemini import (
    GeminiPlanificadorContexto,
)
from app.services.planificador_contexto_openai import (
    OpenAIPlanificadorContexto,
)
from app.services.planificador_contexto_provider import (
    PlanificadorNoDisponibleError,
)
from app.services.planificador_contexto_selector import (
    PlanificadorContextoSelector,
)
class PlanificadorContextoService:

    def __init__(self):
        self.contexto_repository = (
            ContextoInicialProyectoRepository()
        )
        self.plan_repository = (
            PlanInvestigacionContextoRepository()
        )
        
        self.planificador = PlanificadorContextoSelector(
            [
                GeminiPlanificadorContexto(),
                OpenAIPlanificadorContexto(),
            ]
        )
        
    def generar_propuesta_mock(
        self,
        entrada: PlanificadorContextoInput,
    ) -> PropuestaPlanInvestigacion:
        """
        Implementación determinista temporal.

        Valida el circuito del Planificador sin depender
        todavía de un proveedor de IA.
        """

        return PropuestaPlanInvestigacion(
            objetivo=(
                "Construir un conocimiento inicial "
                f"trazable sobre {entrada.objeto_analisis}"
            ),
            preguntas=[
                (
                    "¿Qué información pública documentada "
                    "permite comprender inicialmente el "
                    "objeto de análisis?"
                ),
                (
                    "¿Qué antecedentes, actores, temas o "
                    "acontecimientos resultan relevantes "
                    "para el propósito del proyecto?"
                ),
                (
                    "¿Qué contradicciones, vacíos o "
                    "incertidumbres aparecen en la "
                    "información disponible?"
                ),
            ],
            ejes=[
                "antecedentes",
                "actores",
                "temas",
                "acontecimientos",
                "contradicciones",
                "incertidumbres",
            ],
            criterios_fuente=[
                (
                    "Priorizar fuentes identificables "
                    "y con procedencia verificable"
                ),
                (
                    "Distinguir afirmaciones de las fuentes "
                    "de hechos suficientemente documentados"
                ),
            ],
            exclusiones=[
                (
                    "Inferencias sobre información que no "
                    "esté respaldada por evidencia"
                ),
                "Duplicados sin aporte informativo adicional",
            ],
        )

    def construir_entrada(
        self,
        db: Session,
        request: GenerarPlanContextoRequest,
    ) -> PlanificadorContextoInput:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            request.contexto_id,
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
                    "No se puede generar un nuevo plan "
                    "sobre un contexto inicial aprobado"
                ),
            )

        return PlanificadorContextoInput(
            contexto_id=contexto.id,
            objeto_analisis=contexto.objeto_analisis,
            ambito=contexto.ambito,
            proposito=contexto.proposito,
        )

    def generar_plan(
        self,
        db: Session,
        request: GenerarPlanContextoRequest,
    ) -> PlanInvestigacionContexto:

        entrada = self.construir_entrada(
            db,
            request,
        )

        try:
            propuesta, proveedor = self.planificador.generar(
                entrada,
            )
        except PlanificadorNoDisponibleError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        plan = PlanInvestigacionContexto(
            contexto_id=entrada.contexto_id,
            estado="BORRADOR",
            proveedor=proveedor.nombre,
            modelo=proveedor.modelo,
            objetivo=propuesta.objetivo,
            preguntas=propuesta.preguntas,
            ejes=propuesta.ejes,
            criterios_fuente=propuesta.criterios_fuente,
            exclusiones=propuesta.exclusiones,
        )

        return self.plan_repository.crear(
            db,
            plan,
        )    