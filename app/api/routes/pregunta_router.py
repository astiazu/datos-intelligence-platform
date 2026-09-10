# app/api/routes/pregunta_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import (
    verificar_acceso_encuesta,
    verificar_acceso_pregunta,
    verificar_acceso_opcion_pregunta,
)
from app.models.usuario import Usuario
from app.models.usuario_cliente import RolUsuarioCliente
from app.schemas.pregunta import (
    PreguntaCreate,
    PreguntaOpcionCreate,
    PreguntaOpcionRead,
    PreguntaOpcionUpdate,
    PreguntaRead,
    PreguntaUpdate,
)
from app.services.pregunta_service import PreguntaService


router = APIRouter(
    prefix="/preguntas",
    tags=["Preguntas"],
)


def get_service() -> PreguntaService:
    return PreguntaService()


@router.get(
    "/encuesta/{encuesta_id}",
    response_model=list[PreguntaRead],
)
def listar_preguntas_por_encuesta(
    encuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
    )

    return service.listar_por_encuesta(
        db,
        encuesta_id,
    )


@router.get(
    "/{pregunta_id}",
    response_model=PreguntaRead,
)
def obtener_pregunta(
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_pregunta(
        db,
        usuario,
        pregunta_id,
    )

    return service.obtener_por_id(
        db,
        pregunta_id,
    )


@router.post(
    "/encuesta/{encuesta_id}",
    response_model=PreguntaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_pregunta(
    encuesta_id: UUID,
    data: PreguntaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.crear(
        db,
        encuesta_id,
        data,
    )


@router.patch(
    "/{pregunta_id}",
    response_model=PreguntaRead,
)
def actualizar_pregunta(
    pregunta_id: UUID,
    data: PreguntaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_pregunta(
        db,
        usuario,
        pregunta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        pregunta_id,
        data,
    )


@router.get(
    "/{pregunta_id}/opciones",
    response_model=list[PreguntaOpcionRead],
)
def listar_opciones(
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_pregunta(
        db,
        usuario,
        pregunta_id,
    )

    return service.listar_opciones(
        db,
        pregunta_id,
    )


@router.post(
    "/{pregunta_id}/opciones",
    response_model=PreguntaOpcionRead,
    status_code=status.HTTP_201_CREATED,
)
def agregar_opcion(
    pregunta_id: UUID,
    data: PreguntaOpcionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_pregunta(
        db,
        usuario,
        pregunta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.agregar_opcion(
        db,
        pregunta_id,
        data,
    )


@router.patch(
    "/opciones/{opcion_id}",
    response_model=PreguntaOpcionRead,
)
def actualizar_opcion(
    opcion_id: UUID,
    data: PreguntaOpcionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: PreguntaService = Depends(get_service),
):
    verificar_acceso_opcion_pregunta(
        db,
        usuario,
        opcion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar_opcion(
        db,
        opcion_id,
        data,
    )