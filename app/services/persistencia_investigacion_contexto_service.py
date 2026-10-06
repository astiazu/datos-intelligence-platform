# app\services\persistencia_investigacion_contexto_service.py

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.schemas.fuente_contexto_proyecto import (
    FuenteContextoProyectoCreate,
)
from app.schemas.hallazgo_contexto_proyecto import (
    HallazgoContextoProyectoCreate,
)
from app.schemas.investigador_contexto import (
    InvestigadorContextoInput,
    ResultadoInvestigacionContexto,
)
from app.services.fuente_contexto_proyecto_service import (
    FuenteContextoProyectoService,
)
from app.services.hallazgo_contexto_proyecto_service import (
    HallazgoContextoProyectoService,
)
from app.services.validador_investigacion_contexto_service import (
    ResultadoValidacionInvestigacion,
)


@dataclass
class ResultadoPersistenciaInvestigacionContexto:
    fuentes_creadas: int
    hallazgos_creados: int
    fuente_ids: list[UUID]
    hallazgo_ids: list[UUID]


class PersistenciaInvestigacionContextoService:
    """
    Convierte un resultado VALIDADO del Investigador en
    conocimiento documental del Contexto Inicial.

    No investiga.
    No interpreta.
    No valida semánticamente.
    No aprueba T0.
    """

    def __init__(self):
        self.fuente_service = FuenteContextoProyectoService()
        self.hallazgo_service = HallazgoContextoProyectoService()

    def persistir(
        self,
        db: Session,
        contexto_id: UUID,
        plan_id: UUID,
        entrada: InvestigadorContextoInput,
        resultado: ResultadoInvestigacionContexto,
        validacion: ResultadoValidacionInvestigacion,
    ) -> ResultadoPersistenciaInvestigacionContexto:

        if not validacion.valido:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No se puede persistir una investigación "
                    "que no superó la validación de DATOS."
                ),
            )

        if entrada.contexto_id != contexto_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto de la entrada no coincide con "
                    "el contexto que se intenta persistir."
                ),
            )

        if entrada.plan_id != plan_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El plan de la entrada no coincide con "
                    "el plan que se intenta persistir."
                ),
            )

        documentos = {
            documento.contenido_id: documento
            for documento in entrada.documentos
        }

        # Una FuenteContextoProyecto por contenido físico
        # efectivamente utilizado por los hallazgos.
        fuentes_por_contenido: dict[UUID, UUID] = {}

        fuente_ids_creadas: list[UUID] = []
        hallazgo_ids_creados: list[UUID] = []

        for hallazgo in resultado.hallazgos:

            fuente_ids_hallazgo: list[UUID] = []

            for evidencia in hallazgo.evidencias:
                contenido_id = evidencia.contenido_id

                fuente_contexto_id = fuentes_por_contenido.get(
                    contenido_id
                )

                if fuente_contexto_id is None:
                    documento = documentos.get(contenido_id)

                    if documento is None:
                        # Esto no debería ocurrir después de B4,
                        # pero mantenemos una defensa local.
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail=(
                                "La evidencia validada no existe "
                                "en el corpus de entrada: "
                                f"{contenido_id}"
                            ),
                        )

                    if not documento.url:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail=(
                                "No se puede crear una fuente de "
                                "contexto sin URL para el contenido "
                                f"{contenido_id}"
                            ),
                        )

                    fuente = self.fuente_service.crear(
                        db,
                        FuenteContextoProyectoCreate(
                            contexto_id=contexto_id,
                            url=str(documento.url),
                            titulo=documento.titulo,
                            tipo=documento.fuente,
                            publicado_en=documento.fecha_origen,
                            metadatos={
                                "origen": (
                                    "investigacion_contexto_web"
                                ),
                                "plan_id": str(plan_id),
                                "contenido_id": str(
                                    documento.contenido_id
                                ),
                                "ingesta_id": str(
                                    documento.ingesta_id
                                ),
                                "contexto_fuente_id": str(
                                    documento.contexto_fuente_id
                                ),
                                "fuente_id": str(
                                    documento.fuente_id
                                ),
                                "consulta": documento.consulta,
                                "eje": documento.eje,
                                "pregunta": documento.pregunta,
                            },
                        ),
                    )

                    fuente_contexto_id = fuente.id

                    fuentes_por_contenido[
                        contenido_id
                    ] = fuente_contexto_id

                    fuente_ids_creadas.append(
                        fuente_contexto_id
                    )

                fuente_ids_hallazgo.append(
                    fuente_contexto_id
                )

            incertidumbre = self._construir_incertidumbre(
                hallazgo.nivel_certeza
            )

            hallazgo_persistido = self.hallazgo_service.crear(
                db,
                HallazgoContextoProyectoCreate(
                    contexto_id=contexto_id,
                    contenido=hallazgo.contenido,
                    categoria=hallazgo.categoria,
                    incertidumbre=incertidumbre,
                    fuente_ids=fuente_ids_hallazgo,
                ),
            )

            hallazgo_ids_creados.append(
                hallazgo_persistido.id
            )

        return ResultadoPersistenciaInvestigacionContexto(
            fuentes_creadas=len(fuente_ids_creadas),
            hallazgos_creados=len(hallazgo_ids_creados),
            fuente_ids=fuente_ids_creadas,
            hallazgo_ids=hallazgo_ids_creados,
        )

    @staticmethod
    def _construir_incertidumbre(
        nivel_certeza: str,
    ) -> str | None:
        """
        El campo persistente actual es incertidumbre.

        Sólo trasladamos información cuando existe
        incertidumbre epistemológica real.

        DOCUMENTADO no genera incertidumbre.
        """

        if nivel_certeza == "DOCUMENTADO":
            return None

        if nivel_certeza == "PARCIAL":
            return "Respaldo documental parcial."

        if nivel_certeza == "CONTRADICTORIO":
            return (
                "El corpus contiene evidencia contradictoria "
                "relacionada con este hallazgo."
            )

        if nivel_certeza == "INCIERTO":
            return (
                "La evidencia disponible no permite establecer "
                "el hallazgo con suficiente certeza documental."
            )

        return None
