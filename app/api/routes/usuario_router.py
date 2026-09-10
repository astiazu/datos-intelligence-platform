# app/api/routes/usuario_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_platform_admin
from app.core.database import get_db
from app.models.usuario import Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.usuario import UsuarioCreate, UsuarioRead
from app.services.usuario_service import UsuarioService


router = APIRouter(
    prefix="/usuarios",
    tags=["Usuarios"],
)


def get_service() -> UsuarioService:
    return UsuarioService()


def get_repository() -> UsuarioRepository:
    return UsuarioRepository()


@router.get(
    "",
    response_model=list[UsuarioRead],
)
def listar_usuarios(
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_platform_admin),
    repository: UsuarioRepository = Depends(get_repository),
):
    return repository.listar_activos(db)


@router.get(
    "/{usuario_id}",
    response_model=UsuarioRead,
)
def obtener_usuario(
    usuario_id: UUID,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_platform_admin),
    repository: UsuarioRepository = Depends(get_repository),
):
    usuario = repository.obtener_por_id(
        db,
        usuario_id,
    )

    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    return usuario


@router.post(
    "",
    response_model=UsuarioRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_usuario(
    data: UsuarioCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_platform_admin),
    service: UsuarioService = Depends(get_service),
):
    return service.crear(
        db,
        data,
    )