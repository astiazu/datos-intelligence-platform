# app/api/routes/analytics_router.py
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_investigacion
from app.core.database import get_db
from app.models.usuario import Usuario
from app.schemas.analytics import (
    AnalyticsCampoRead,
    AnalyticsPreguntaOpcionUnicaRead,
    AnalyticsPreguntaNumericaRead,
    AnalyticsPreguntaAbiertaRead,
    AnalyticsPreguntaSiNoRead,
    AnalyticsPreguntaOpcionMultipleRead,
    AnalyticsCruceOpcionUnicaRead,
    AnalyticsCruceNumericoRead,
    AnalyticsPrecisionMuestralRead,
    AnalyticsDiagnosticoMetodologicoRead,
)
from app.services.analytics_service import AnalyticsService
from app.models.enums import RolUsuarioCliente

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get(
    "/investigaciones/{investigacion_id}/campo",
    response_model=AnalyticsCampoRead,
)
def obtener_analytics_campo(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.campo(
        db,
        investigacion_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}",
    response_model=AnalyticsPreguntaOpcionUnicaRead,
)
def obtener_analytics_pregunta(
    investigacion_id: UUID,
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.pregunta_opcion_unica(
        db,
        investigacion_id,
        pregunta_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/numerica",
    response_model=AnalyticsPreguntaNumericaRead,
)
def obtener_analytics_pregunta_numerica(
    investigacion_id: UUID,
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.pregunta_numerica(
        db,
        investigacion_id,
        pregunta_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/abierta",
    response_model=AnalyticsPreguntaAbiertaRead,
)
def obtener_analytics_pregunta_abierta(
    investigacion_id: UUID,
    pregunta_id: UUID,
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
    
    return AnalyticsService.pregunta_abierta(
        db,
        investigacion_id,
        pregunta_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/si-no",
    response_model=AnalyticsPreguntaSiNoRead,
)
def obtener_analytics_pregunta_si_no(
    investigacion_id: UUID,
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.pregunta_si_no(
        db,
        investigacion_id,
        pregunta_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/opcion-multiple",
    response_model=AnalyticsPreguntaOpcionMultipleRead,
)
def obtener_analytics_pregunta_opcion_multiple(
    investigacion_id: UUID,
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.pregunta_opcion_multiple(
        db,
        investigacion_id,
        pregunta_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/cruce/{atributo}",
    response_model=AnalyticsCruceOpcionUnicaRead,
)
def obtener_cruce_opcion_unica(
    investigacion_id: UUID,
    pregunta_id: UUID,
    atributo: str,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.cruce_opcion_unica(
        db,
        investigacion_id,
        pregunta_id,
        atributo,
    )


@router.get(
    "/investigaciones/{investigacion_id}/preguntas/{pregunta_id}/cruce-numerico/{atributo}",
    response_model=AnalyticsCruceNumericoRead,
)
def obtener_cruce_numerico(
    investigacion_id: UUID,
    pregunta_id: UUID,
    atributo: str,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.cruce_numerico(
        db,
        investigacion_id,
        pregunta_id,
        atributo,
    )


@router.get(
    "/investigaciones/{investigacion_id}/precision-muestral",
    response_model=AnalyticsPrecisionMuestralRead,
)
def obtener_precision_muestral(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.precision_muestral(
        db=db,
        investigacion_id=investigacion_id,
    )


@router.get(
    "/investigaciones/{investigacion_id}/diagnostico-metodologico",
    response_model=AnalyticsDiagnosticoMetodologicoRead,
)
def obtener_diagnostico_metodologico(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return AnalyticsService.diagnostico_metodologico(
        db=db,
        investigacion_id=investigacion_id,
    )