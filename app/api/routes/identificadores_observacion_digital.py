# app/api/routes/identificadores_observacion_digital.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.identificador_observacion_digital import (
    IdentificadorObservacionDigitalCreate,
    IdentificadorObservacionDigitalRead,
    IdentificadorObservacionDigitalUpdate,
)
from app.services.identificador_observacion_digital_service import (
    IdentificadorObservacionDigitalService,
)
from app.services.sugerir_identidad_digital_service import (
    SugerirIdentidadDigitalService,
)

router = APIRouter(
    prefix="/identificadores-observacion-digital",
    tags=["Identificadores de observación digital"],
)

service = IdentificadorObservacionDigitalService()
sugerencias_service = SugerirIdentidadDigitalService()

@router.get(
    "/observacion/{observacion_digital_id}",
    response_model=list[IdentificadorObservacionDigitalRead],
)
def listar_identificadores(
    observacion_digital_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(
        db,
        observacion_digital_id,
    )

    if not observacion:
        return service.listar_por_observacion(
            db,
            observacion_digital_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )

    return service.listar_por_observacion(
        db,
        observacion_digital_id,
    )


@router.post(
    "",
    response_model=IdentificadorObservacionDigitalRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_identificador(
    data: IdentificadorObservacionDigitalCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(
        db,
        data.observacion_digital_id,
    )

    if not observacion:
        return service.crear(
            db,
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

    return service.crear(
        db,
        data,
    )

@router.get(
    "/observacion/{observacion_digital_id}/sugerencias",
)
def sugerir_identificadores(
    observacion_digital_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(
        db,
        observacion_digital_id,
    )

    if not observacion:
        return sugerencias_service.sugerir(
            db,
            observacion_digital_id,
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

    return sugerencias_service.sugerir(
        db,
        observacion_digital_id,
    )

@router.patch(
    "/{identificador_id}",
    response_model=IdentificadorObservacionDigitalRead,
)
def actualizar_identificador(
    identificador_id: UUID,
    data: IdentificadorObservacionDigitalUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    identificador = service.repository.obtener_por_id(
        db,
        identificador_id,
    )

    if not identificador:
        return service.actualizar(
            db,
            identificador_id,
            data,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        identificador.observacion_digital.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        identificador_id,
        data,
    )
