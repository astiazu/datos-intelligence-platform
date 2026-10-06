# app\api\routes\planes_investigacion_contexto.py

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.planificador_contexto import (
    GenerarPlanContextoRequest,
)
from app.schemas.plan_investigacion_contexto import (
    PlanInvestigacionContextoRead,
)
from app.services.planificador_contexto_service import (
    PlanificadorContextoService,
)


router = APIRouter(
    prefix="/planes-investigacion-contexto",
    tags=["Planes de investigación de contexto"],
)

service = PlanificadorContextoService()


@router.post(
    "/generar",
    response_model=PlanInvestigacionContextoRead,
)
def generar_plan(
    request: GenerarPlanContextoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.contexto_repository.obtener_por_id(
        db,
        request.contexto_id,
    )

    if not contexto:
        return service.generar_plan(
            db,
            request,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        contexto.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.generar_plan(
        db,
        request,
    )


@router.get(
    "/contexto/{contexto_id}/actual",
    response_model=PlanInvestigacionContextoRead | None,
)
def obtener_plan_actual(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.contexto_repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return service.construir_entrada(
            db,
            GenerarPlanContextoRequest(
                contexto_id=contexto_id,
            ),
        )

    verificar_acceso_cliente(
        db,
        usuario,
        contexto.proyecto.cliente_id,
    )

    return service.plan_repository.obtener_actual_por_contexto(
        db,
        contexto_id,
    )