# app/api/routes/ingesta_router.py

from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, status, File, Form, UploadFile, Response
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.ingesta import (
    IngestaCreate,
    IngestaRead,
    IngestaUpdate,
)
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService
from app.services.ingesta_service import IngestaService
from app.services.ingesta_archivo_service import IngestaArchivoService

router = APIRouter(
    prefix="/ingestas",
    tags=["Escucha - Ingestas"],
)

service = IngestaService()
contexto_service = ContextoFuenteService()
fuente_service = FuenteService()
ingesta_archivo_service = IngestaArchivoService()

@router.get(
    "/contexto/{contexto_id}",
    response_model=list[IngestaRead],
)
def listar_ingestas_por_contexto(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = contexto_service.obtener(
        db,
        contexto_id,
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

    return service.listar_por_contexto(
        db,
        contexto_id,
    )


@router.get(
    "/{ingesta_id}",
    response_model=IngestaRead,
)
def obtener_ingesta(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ingesta = service.obtener(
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

    return ingesta


@router.post(
    "",
    response_model=IngestaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_ingesta(
    data: IngestaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = contexto_service.obtener(
        db,
        data.contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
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
    "/{ingesta_id}",
    response_model=IngestaRead,
)
def actualizar_ingesta(
    ingesta_id: UUID,
    data: IngestaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ingesta = service.obtener(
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
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        ingesta_id,
        data,
    )

@router.delete(
    "/{ingesta_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_ingesta_vacia(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ingesta = service.obtener(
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

    service.eliminar_vacia(
        db,
        ingesta.id,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )

@router.post(
    "/contexto/{contexto_id}/importar-pdf",
)
def importar_pdf(
    contexto_id: UUID,
    fecha_captura: datetime = Form(...),
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    # -------------------------------------------------
    # 1. Resolver Contexto → Fuente → Cliente
    # -------------------------------------------------

    contexto = contexto_service.obtener(
        db,
        contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    # -------------------------------------------------
    # 2. Seguridad tenant + rol de escritura
    # -------------------------------------------------

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
        roles_permitidos=[
            "ADMIN_CLIENTE",
            "OPERADOR",
        ],
    )

    # -------------------------------------------------
    # 3. Procesar archivo
    # -------------------------------------------------

    resultado = ingesta_archivo_service.procesar_pdf(
        db=db,
        contexto_id=contexto_id,
        archivo=archivo,
        fecha_captura=fecha_captura,
    )

    # -------------------------------------------------
    # 4. Respuesta API
    # -------------------------------------------------

    return {
        "ingesta_id": str(resultado.ingesta_id),
        "registros_recibidos": resultado.registros_recibidos,
        "actores_creados": resultado.actores_creados,
        "actores_reutilizados": resultado.actores_reutilizados,
        "contenidos_creados": resultado.contenidos_creados,
        "contenidos_omitidos": resultado.contenidos_omitidos,
        "advertencias": resultado.advertencias,
        "errores": resultado.errores,
        "metadata": resultado.metadata,
    }