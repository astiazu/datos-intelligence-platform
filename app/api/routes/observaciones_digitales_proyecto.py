# app/api/routes/observaciones_digitales_proyecto.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.observacion_digital_proyecto import (
    ObservacionDigitalProyectoCreate,
    ObservacionDigitalProyectoRead,
    ObservacionDigitalProyectoUpdate,
)
from app.services.observacion_digital_proyecto_service import (
    ObservacionDigitalProyectoService,
)


router = APIRouter(
    prefix="/observaciones-digitales-proyecto",
    tags=["Observaciones digitales de proyecto"],
)

service = ObservacionDigitalProyectoService()


@router.get(
    "/proyecto/{proyecto_id}",
    response_model=list[ObservacionDigitalProyectoRead],
)
def listar_observaciones_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.proyecto_repository.obtener_por_id(
        db,
        proyecto_id,
    )

    if not proyecto:
        return service.listar_por_proyecto(
            db,
            proyecto_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return service.listar_por_proyecto(
        db,
        proyecto_id,
    )


@router.get(
    "/{observacion_id}",
    response_model=ObservacionDigitalProyectoRead,
)
def obtener_observacion(
    observacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(
        db,
        observacion_id,
    )

    if not observacion:
        return service.obtener_por_id(
            db,
            observacion_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )

    return observacion


@router.post(
    "",
    response_model=ObservacionDigitalProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_observacion(
    data: ObservacionDigitalProyectoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.proyecto_repository.obtener_por_id(
        db,
        data.proyecto_id,
    )

    if not proyecto:
        return service.crear(
            db,
            data,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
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
    "/{observacion_id}",
    response_model=ObservacionDigitalProyectoRead,
)
def actualizar_observacion(
    observacion_id: UUID,
    data: ObservacionDigitalProyectoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(
        db,
        observacion_id,
    )

    if not observacion:
        return service.actualizar(
            db,
            observacion_id,
            data,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        observacion_id,
        data,
    )