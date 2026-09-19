# app/api/routes/contenido_router.py

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.usuario import Usuario
from app.schemas.contenido import ContenidoRead
from app.services.contenido_service import ContenidoService
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService
from app.services.ingesta_service import IngestaService


router = APIRouter(
    prefix="/contenidos",
    tags=["Escucha - Contenidos"],
)

service = ContenidoService()
ingesta_service = IngestaService()
contexto_service = ContextoFuenteService()
fuente_service = FuenteService()


@router.get(
    "/ingesta/{ingesta_id}",
    response_model=list[ContenidoRead],
)
def listar_contenidos_por_ingesta(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ingesta = ingesta_service.obtener(
        db,
        ingesta_id,
    )

    contexto = contexto_service.obtener(
        db,
        ingesta.contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return service.listar_por_ingesta(
        db,
        ingesta_id,
    )


@router.get(
    "/{contenido_id}",
    response_model=ContenidoRead,
)
def obtener_contenido(
    contenido_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contenido = service.obtener(
        db,
        contenido_id,
    )

    contexto = contexto_service.obtener(
        db,
        contenido.contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return contenido