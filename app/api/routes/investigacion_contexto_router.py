# app/api/routes/investigacion_contexto_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.investigacion_contexto import (
    InvestigacionContextoCreate,
    InvestigacionContextoRead,
    InvestigacionContextoUpdate,
)
from app.services.investigacion_contexto_service import (
    InvestigacionContextoService,
)
from app.services.investigacion_service import InvestigacionService
from app.services.proyecto_service import ProyectoService


router = APIRouter(
    prefix="/investigaciones-contextos",
    tags=["Investigaciones - Contextos"],
)

service = InvestigacionContextoService()
investigacion_service = InvestigacionService()
proyecto_service = ProyectoService()


def _verificar_acceso_investigacion(
    db: Session,
    usuario: Usuario,
    investigacion_id: UUID,
    roles_permitidos=None,
):
    investigacion = investigacion_service.obtener(
        db,
        investigacion_id,
    )

    proyecto = proyecto_service.obtener(
        db,
        investigacion.proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
        roles_permitidos=roles_permitidos,
    )

    return investigacion


@router.get(
    "/investigacion/{investigacion_id}",
    response_model=list[InvestigacionContextoRead],
)
def listar_contextos_por_investigacion(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return service.listar_por_investigacion(
        db,
        investigacion_id,
    )


@router.get(
    "/investigacion/{investigacion_id}/contexto/{contexto_id}",
    response_model=InvestigacionContextoRead,
)
def obtener_vinculo(
    investigacion_id: UUID,
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return service.obtener(
        db,
        investigacion_id,
        contexto_id,
    )


@router.post(
    "",
    response_model=InvestigacionContextoRead,
    status_code=status.HTTP_201_CREATED,
)
def vincular_contexto(
    data: InvestigacionContextoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_investigacion(
        db,
        usuario,
        data.investigacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.crear(
        db,
        data,
    )


@router.patch(
    "/investigacion/{investigacion_id}/contexto/{contexto_id}",
    response_model=InvestigacionContextoRead,
)
def actualizar_vinculo(
    investigacion_id: UUID,
    contexto_id: UUID,
    data: InvestigacionContextoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        investigacion_id,
        contexto_id,
        data,
    )


@router.delete(
    "/investigacion/{investigacion_id}/contexto/{contexto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def desvincular_contexto(
    investigacion_id: UUID,
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    service.desvincular(
        db,
        investigacion_id,
        contexto_id,
    )
