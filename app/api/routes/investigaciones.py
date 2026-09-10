from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_investigacion,
    verificar_acceso_proyecto,
)
from app.core.database import get_db
from app.models.enums import (
    EstadoInvestigacion,
    RolUsuarioCliente,
    TipoUsuario,
)
from app.models.usuario import Usuario
from app.schemas.investigacion import (
    InvestigacionCreate,
    InvestigacionRead,
    InvestigacionResumen,
    InvestigacionUpdate,
)
from app.services.investigacion_service import InvestigacionService


router = APIRouter(
    prefix="/investigaciones",
    tags=["Investigaciones"],
)

service = InvestigacionService()


# ============================================================
# LISTADO GLOBAL
# SOLO ADMIN_PLATAFORMA
# ============================================================

@router.get(
    "",
    response_model=list[InvestigacionResumen],
)
def listar_investigaciones(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


# ============================================================
# INVESTIGACIONES DE UN PROYECTO
# TODOS LOS ROLES DEL CLIENTE PUEDEN LEER
# ============================================================

@router.get(
    "/proyecto/{proyecto_id}",
    response_model=list[InvestigacionResumen],
)
def listar_investigaciones_por_proyecto(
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
# LISTADO GLOBAL POR ESTADO
# SOLO ADMIN_PLATAFORMA
# ============================================================

@router.get(
    "/estado/{estado}",
    response_model=list[InvestigacionResumen],
)
def listar_investigaciones_por_estado(
    estado: EstadoInvestigacion,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar_por_estado(
        db,
        estado,
    )


# ============================================================
# DETALLE
# TODOS LOS ROLES DEL CLIENTE PUEDEN LEER
# ============================================================

@router.get(
    "/{investigacion_id}",
    response_model=InvestigacionRead,
)
def obtener_investigacion(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    investigacion = verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return investigacion


# ============================================================
# CREAR
# ADMIN_CLIENTE / OPERADOR
# ============================================================

@router.post(
    "",
    response_model=InvestigacionRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_investigacion(
    data: InvestigacionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_proyecto(
        db,
        usuario,
        data.proyecto_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.crear(
        db,
        data,
    )


# ============================================================
# ACTUALIZAR
# ADMIN_CLIENTE / OPERADOR
# PROYECTO_ID RESERVADO A ADMIN_PLATAFORMA
# ============================================================

@router.patch(
    "/{investigacion_id}",
    response_model=InvestigacionRead,
)
def actualizar_investigacion(
    investigacion_id: UUID,
    data: InvestigacionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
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
        and usuario.tipo != TipoUsuario.ADMIN_PLATAFORMA
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "No puede trasladar una investigación "
                "a otro proyecto."
            ),
        )

    return service.actualizar(
        db,
        investigacion_id,
        data,
    )