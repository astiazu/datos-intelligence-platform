# app/api/routes/conocimiento_contexto_proyecto.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.fuente_contexto_proyecto import (
    FuenteContextoProyectoCreate,
    FuenteContextoProyectoRead,
)
from app.schemas.hallazgo_contexto_proyecto import (
    HallazgoContextoProyectoCreate,
    HallazgoContextoProyectoRead,
)
from app.services.fuente_contexto_proyecto_service import (
    FuenteContextoProyectoService,
)
from app.services.hallazgo_contexto_proyecto_service import (
    HallazgoContextoProyectoService,
)


router = APIRouter(
    prefix="/conocimiento-contexto-proyecto",
    tags=["Conocimiento de contexto de proyecto"],
)

fuente_service = FuenteContextoProyectoService()
hallazgo_service = HallazgoContextoProyectoService()


@router.get(
    "/{contexto_id}/fuentes",
    response_model=list[FuenteContextoProyectoRead],
)
def listar_fuentes(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = fuente_service.contexto_repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return fuente_service.listar_por_contexto(
            db,
            contexto_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        contexto.proyecto.cliente_id,
    )

    return fuente_service.listar_por_contexto(
        db,
        contexto_id,
    )


@router.post(
    "/fuentes",
    response_model=FuenteContextoProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_fuente(
    data: FuenteContextoProyectoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = fuente_service.contexto_repository.obtener_por_id(
        db,
        data.contexto_id,
    )

    if not contexto:
        return fuente_service.crear(
            db,
            data,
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

    return fuente_service.crear(
        db,
        data,
    )


@router.get(
    "/{contexto_id}/hallazgos",
    response_model=list[HallazgoContextoProyectoRead],
)
def listar_hallazgos(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = hallazgo_service.contexto_repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return hallazgo_service.listar_por_contexto(
            db,
            contexto_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        contexto.proyecto.cliente_id,
    )

    return hallazgo_service.listar_por_contexto(
        db,
        contexto_id,
    )


@router.post(
    "/hallazgos",
    response_model=HallazgoContextoProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_hallazgo(
    data: HallazgoContextoProyectoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = hallazgo_service.contexto_repository.obtener_por_id(
        db,
        data.contexto_id,
    )

    if not contexto:
        return hallazgo_service.crear(
            db,
            data,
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

    return hallazgo_service.crear(
        db,
        data,
    )