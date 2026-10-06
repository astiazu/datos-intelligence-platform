# app/api/routes/contextos_iniciales_proyecto.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.contexto_inicial_proyecto import (
    ContextoInicialProyectoCreate,
    ContextoInicialProyectoRead,
    ContextoInicialProyectoUpdate,
)
from app.services.contexto_inicial_proyecto_service import (
    ContextoInicialProyectoService,
)
from app.services.generador_sintesis_contexto_inicial_service import (
    GeneradorSintesisContextoInicialService,
)
from app.schemas.sintesis_contexto_inicial import (
    SintesisContextoInicialResultado,
)

router = APIRouter(
    prefix="/contextos-iniciales-proyecto",
    tags=["Contextos iniciales de proyecto"],
)

service = ContextoInicialProyectoService()
generador_sintesis_service = GeneradorSintesisContextoInicialService()

@router.get(
    "/proyecto/{proyecto_id}",
    response_model=ContextoInicialProyectoRead,
)
def obtener_contexto_actual(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.obtener_actual(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        contexto.proyecto.cliente_id,
    )

    return contexto


@router.post(
    "",
    response_model=ContextoInicialProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_contexto(
    data: ContextoInicialProyectoCreate,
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
    "/{contexto_id}",
    response_model=ContextoInicialProyectoRead,
)
def actualizar_contexto(
    contexto_id: UUID,
    data: ContextoInicialProyectoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return service.actualizar(
            db,
            contexto_id,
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

    return service.actualizar(
        db,
        contexto_id,
        data,
    )

@router.post(
    "/{contexto_id}/generar-sintesis",
    response_model=SintesisContextoInicialResultado,
)
def generar_sintesis_contexto_inicial(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return generador_sintesis_service.generar(
            db,
            contexto_id,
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

    return generador_sintesis_service.generar(
        db,
        contexto_id,
    )

@router.post(
    "/{contexto_id}/aprobar",
    response_model=ContextoInicialProyectoRead,
)
def aprobar_contexto(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.repository.obtener_por_id(
        db,
        contexto_id,
    )

    if not contexto:
        return service.aprobar(
            db,
            contexto_id,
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

    return service.aprobar(
        db,
        contexto_id,
    )