# app/api/routes/escucha_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_cliente,
    verificar_acceso_escucha,
    verificar_acceso_proyecto,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.escucha import (
    EscuchaCreate,
    EscuchaRead,
    EscuchaResumen,
    EscuchaUpdate,
)
from app.services.escucha_service import EscuchaService


router = APIRouter(
    prefix="/escuchas",
    tags=["Escuchas"],
)

service = EscuchaService()


# ============================================================
# LISTADO GLOBAL
# SOLO ADMIN_PLATAFORMA
# ============================================================

@router.get(
    "",
    response_model=list[EscuchaResumen],
)
def listar_escuchas(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)

# ============================================================
# ESCUCHAS DE UN CLIENTE
# INCLUYE EXPLORATORIAS Y VINCULADAS A PROYECTOS
# ============================================================

@router.get(
    "/cliente/{cliente_id}",
    response_model=list[EscuchaResumen],
)
def listar_escuchas_por_cliente(
    cliente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
    )

    return service.listar_por_cliente(
        db,
        cliente_id,
    )

# ============================================================
# ESCUCHAS DE UN PROYECTO
# TODOS LOS ROLES DEL CLIENTE PUEDEN LEER
# ============================================================

@router.get(
    "/proyecto/{proyecto_id}",
    response_model=list[EscuchaResumen],
)
def listar_escuchas_por_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_proyecto(
        db,
        usuario,
        proyecto_id,
    )

    return service.listar_por_proyecto(
        db,
        proyecto_id,
    )


# ============================================================
# DETALLE
# TODOS LOS ROLES DEL CLIENTE PUEDEN LEER
# ============================================================

@router.get(
    "/{escucha_id}",
    response_model=EscuchaRead,
)
def obtener_escucha(
    escucha_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    return verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
    )


# ============================================================
# CREAR
# ADMIN_CLIENTE / OPERADOR
# ============================================================

@router.post(
    "",
    response_model=EscuchaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_escucha(
    data: EscuchaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        data.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    if data.proyecto_id is not None:
        proyecto = verificar_acceso_proyecto(
            db,
            usuario,
            data.proyecto_id,
            roles_permitidos=(
                RolUsuarioCliente.ADMIN_CLIENTE,
                RolUsuarioCliente.OPERADOR,
            ),
        )

        if proyecto.cliente_id != data.cliente_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El proyecto no pertenece al cliente de la escucha.",
            )

    try:
        return service.crear(
            db,
            data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ============================================================
# ACTUALIZAR
# ADMIN_CLIENTE / OPERADOR
# PROYECTO_ID RESERVADO A ADMIN_PLATAFORMA
# ============================================================

@router.patch(
    "/{escucha_id}",
    response_model=EscuchaRead,
)
def actualizar_escucha(
    escucha_id: UUID,
    data: EscuchaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    cambios = data.model_dump(
        exclude_unset=True,
    )

    if (
        "proyecto_id" in cambios
        and cambios["proyecto_id"] is not None
    ):
        proyecto = verificar_acceso_proyecto(
            db,
            usuario,
            cambios["proyecto_id"],
            roles_permitidos=(
                RolUsuarioCliente.ADMIN_CLIENTE,
                RolUsuarioCliente.OPERADOR,
            ),
        )

        escucha = service.obtener(
            db,
            escucha_id,
        )

        if proyecto.cliente_id != escucha.cliente_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El proyecto no pertenece al cliente de la escucha.",
            )

    try:
        return service.actualizar(
            db,
            escucha_id,
            data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc