# app\api\routes\proyectos.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario

from app.schemas.proyecto import (
    ProyectoCreate,
    ProyectoRead,
    ProyectoUpdate,
)
from app.schemas.cronologia_proyecto import (
    CronologiaProyecto,
)

from app.services.proyecto_service import ProyectoService
from app.services.cronologia_proyecto_service import (
    CronologiaProyectoService,
)
from app.services.serie_evolutiva_proyecto_service import (
    SerieEvolutivaProyectoService,
)
from app.services.conocimiento_proyecto_service import (
    ConocimientoProyectoService,
)

router = APIRouter(
    prefix="/proyectos",
    tags=["Proyectos"],
)

service = ProyectoService()
cronologia_service = CronologiaProyectoService()
serie_evolutiva_service = SerieEvolutivaProyectoService()
conocimiento_proyecto_service = ConocimientoProyectoService()

@router.get(
    "",
    response_model=list[ProyectoRead],
)
def listar_proyectos(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


@router.get(
    "/cliente/{cliente_id}",
    response_model=list[ProyectoRead],
)
def listar_proyectos_por_cliente(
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

@router.get(
    "/{proyecto_id}/lectura-evolutiva",
)
def obtener_lectura_evolutiva_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return cronologia_service.preparar_lectura_evolutiva(
        db,
        proyecto_id,
    )

@router.get(
    "/{proyecto_id}/serie-evolutiva",
)
def obtener_serie_evolutiva_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return serie_evolutiva_service.construir(
        db,
        proyecto_id,
    )

@router.get(
    "/{proyecto_id}/conocimiento",
)
def obtener_conocimiento_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return conocimiento_proyecto_service.construir(
        db,
        proyecto_id,
    )

@router.get(
    "/{proyecto_id}/cronologia",
    response_model=CronologiaProyecto,
)
def obtener_cronologia_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return cronologia_service.reconstruir(
        db,
        proyecto_id,
    )

@router.get(
    "/{proyecto_id}",
    response_model=ProyectoRead,
)
def obtener_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return proyecto


@router.post(
    "",
    response_model=ProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_proyecto(
    data: ProyectoCreate,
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

    return service.crear(
        db,
        data,
    )


@router.patch(
    "/{proyecto_id}",
    response_model=ProyectoRead,
)
def actualizar_proyecto(
    proyecto_id: UUID,
    data: ProyectoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.obtener(
        db,
        proyecto_id,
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

    return service.actualizar(
        db,
        proyecto_id,
        data,
    )