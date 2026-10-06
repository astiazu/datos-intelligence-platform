# app/api/routes/resultados_ingesta_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.usuario import Usuario
from app.schemas.resultados_ingesta import ResultadosIngestaRead
from app.services.analisis_semantico_service import AnalisisSemanticoService
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService
from app.services.ingesta_service import IngestaService
from app.services.resultado_semantico_service import ResultadoSemanticoService
from app.services.resultados_ingesta_service import ResultadosIngestaService


router = APIRouter(
    prefix="/resultados-ingesta",
    tags=["Escucha - Resultados de Ingesta"],
)


ingesta_service = IngestaService()
contexto_service = ContextoFuenteService()
fuente_service = FuenteService()

analisis_semantico_service = AnalisisSemanticoService()
resultado_semantico_service = ResultadoSemanticoService()


def _verificar_acceso_ingesta(
    db: Session,
    usuario: Usuario,
    ingesta_id: UUID,
):
    """
    Resuelve Ingesta → Contexto → Fuente y verifica
    que el usuario tenga acceso al cliente propietario.

    Centralizamos esta cadena porque la necesitan tanto
    los resultados descriptivos como los semánticos.
    """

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

    return ingesta


# =========================================================
# RESULTADOS DESCRIPTIVOS
# =========================================================


@router.get(
    "/{ingesta_id}",
    response_model=ResultadosIngestaRead,
)
def obtener_resultados_ingesta(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_ingesta(
        db,
        usuario,
        ingesta_id,
    )

    return ResultadosIngestaService.obtener_resultados(
        db,
        ingesta_id,
    )


# =========================================================
# RESULTADO SEMÁNTICO PERSISTIDO
# =========================================================


@router.get(
    "/{ingesta_id}/semantico",
)
def obtener_resultado_semantico(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_ingesta(
        db,
        usuario,
        ingesta_id,
    )

    resultado = resultado_semantico_service.obtener_ultimo(
        db,
        ingesta_id,
    )

    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "La ingesta todavía no tiene "
                "un resultado semántico."
            ),
        )

    return {
        "id": resultado.id,
        "ingesta_id": resultado.ingesta_id,
        "contrato_version": resultado.contrato_version,
        "backend_nombre": resultado.backend_nombre,
        "backend_version": resultado.backend_version,
        "modelo": resultado.modelo,
        "estado": resultado.estado,
        "total_contenidos": resultado.total_contenidos,
        "total_lotes": resultado.total_lotes,
        "metodo_consolidacion": resultado.metodo_consolidacion,
        "resultado": resultado.resultado,
        "metadata_analisis": resultado.metadata_analisis,
        "error": resultado.error,
        "creado_en": resultado.creado_en,
        "actualizado_en": resultado.actualizado_en,
    }


# =========================================================
# EJECUTAR ANÁLISIS SEMÁNTICO
# =========================================================


@router.post(
    "/{ingesta_id}/semantico/analizar",
)
def analizar_resultado_semantico(
    ingesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_ingesta(
        db,
        usuario,
        ingesta_id,
    )

    try:
        resultado = analisis_semantico_service.analizar_ingesta(
            db,
            ingesta_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return {
        "id": resultado.id,
        "ingesta_id": resultado.ingesta_id,
        "estado": resultado.estado,
        "total_contenidos": resultado.total_contenidos,
        "total_lotes": resultado.total_lotes,
        "metodo_consolidacion": resultado.metodo_consolidacion,
        "resultado": resultado.resultado,
        "metadata_analisis": resultado.metadata_analisis,
        "error": resultado.error,
        "creado_en": resultado.creado_en,
    }

# =========================================================
# PRESENTACIÓN CONTEXTUAL
# =========================================================


@router.post(
    "/{ingesta_id}/semantico/presentacion",
)
def generar_presentacion_semantica(
    ingesta_id: UUID,
    escucha_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    _verificar_acceso_ingesta(
        db,
        usuario,
        ingesta_id,
    )

    try:
        return (
            analisis_semantico_service
            .generar_presentacion(
                db,
                ingesta_id,
                escucha_id,
            )
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc