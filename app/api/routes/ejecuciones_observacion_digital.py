# app/api/routes/ejecuciones_observacion_digital.py

from uuid import UUID
from datetime import datetime, timezone
import logging
import json
from pathlib import Path
from fastapi import HTTPException

from app.core.database import SessionLocal

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario

from app.models.evidencia_digital import EvidenciaDigital
from app.models.publicacion_digital_observada import (
    PublicacionDigitalObservada,
)

from app.schemas.ejecucion_observacion_digital import (
    EjecucionObservacionDigitalCreate,
    EjecucionObservacionDigitalRead,
)
from app.services.ejecucion_observacion_digital_service import (
    EjecucionObservacionDigitalService,
)
from app.services.adquisicion_obs_digital_service import (
    AdquisicionObsDigitalService,
)

router = APIRouter(
    prefix="/ejecuciones-observacion-digital",
    tags=["Ejecuciones de observación digital"],
)

service = EjecucionObservacionDigitalService()

logger = logging.getLogger(__name__)


def procesar_adquisicion_en_segundo_plano(
    ejecucion_id: UUID,
) -> None:
    db = SessionLocal()

    try:
        AdquisicionObsDigitalService().ejecutar(
            db,
            ejecucion_id,
        )
    except Exception:
        logger.exception(
            "Falló la adquisición digital de %s",
            ejecucion_id,
        )
    finally:
        db.close()

@router.get(
    "/observacion/{observacion_digital_id}",
    response_model=list[EjecucionObservacionDigitalRead],
)
def listar_ejecuciones(
    observacion_digital_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(
        db,
        observacion_digital_id,
    )

    if not observacion:
        return service.listar_por_observacion(
            db,
            observacion_digital_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )

    return service.listar_por_observacion(
        db,
        observacion_digital_id,
    )


@router.get(
    "/{ejecucion_id}",
    response_model=EjecucionObservacionDigitalRead,
)
def obtener_ejecucion(
    ejecucion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ejecucion = service.repository.obtener_por_id(
        db,
        ejecucion_id,
    )

    if not ejecucion:
        return service.obtener_por_id(
            db,
            ejecucion_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        ejecucion.observacion_digital.proyecto.cliente_id,
    )

    return service.obtener_por_id(
        db,
        ejecucion_id,
    )


@router.post(
    "/observacion/{observacion_digital_id}",
    response_model=EjecucionObservacionDigitalRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_ejecucion(
    observacion_digital_id: UUID,
    data: EjecucionObservacionDigitalCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(
        db,
        observacion_digital_id,
    )

    if not observacion:
        return service.crear(
            db,
            observacion_digital_id,
            data,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.crear(
        db,
        observacion_digital_id,
        data,
    )

@router.post(
    "/{ejecucion_id}/iniciar",
    response_model=EjecucionObservacionDigitalRead,
)
def iniciar_ejecucion(
    ejecucion_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ejecucion = service.repository.obtener_por_id(
        db,
        ejecucion_id,
    )

    if not ejecucion:
        return service.obtener_por_id(
            db,
            ejecucion_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        ejecucion.observacion_digital.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    ejecucion = service.iniciar(db, ejecucion_id)

    background_tasks.add_task(
        procesar_adquisicion_en_segundo_plano,
        ejecucion_id,
    )

    return ejecucion

@router.post(
    "/{ejecucion_id}/reintentar",
    response_model=EjecucionObservacionDigitalRead,
)
def reintentar_ejecucion(
    ejecucion_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ejecucion = service.obtener_por_id(db, ejecucion_id)

    verificar_acceso_cliente(
        db,
        usuario,
        ejecucion.observacion_digital.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    ejecucion = service.reintentar(db, ejecucion_id)

    background_tasks.add_task(
        procesar_adquisicion_en_segundo_plano,
        ejecucion_id,
    )

    return ejecucion

@router.post(
    "/{ejecucion_id}/cancelar-inicio",
    response_model=EjecucionObservacionDigitalRead,
)
def cancelar_inicio_ejecucion(
    ejecucion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ejecucion = service.repository.obtener_por_id(
        db,
        ejecucion_id,
    )

    if not ejecucion:
        return service.obtener_por_id(
            db,
            ejecucion_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        ejecucion.observacion_digital.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.cancelar_inicio(
        db,
        ejecucion_id,
    )

def clasificar_temporalidad_evidencia(publicado_en, fecha_desde, fecha_hasta):
    """Clasifica una fecha de publicación respecto del período congelado."""
    if publicado_en is None:
        return "TEMPORALIDAD_NO_DETERMINADA", False

    def utc(fecha: datetime) -> datetime:
        if fecha.tzinfo is None:
            return fecha.replace(tzinfo=timezone.utc)
        return fecha.astimezone(timezone.utc)

    fecha = utc(publicado_en)
    if fecha < utc(fecha_desde) or fecha > utc(fecha_hasta):
        return "FUERA_PERIODO", False
    return "FECHA_IDENTIFICADA", True


@router.get("/{ejecucion_id}/evidencias")
def listar_evidencias_ejecucion(
    ejecucion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    ejecucion = service.obtener_por_id(db, ejecucion_id)

    verificar_acceso_cliente(
        db,
        usuario,
        ejecucion.observacion_digital.proyecto.cliente_id,
    )

    resultados = (
        db.query(EvidenciaDigital, PublicacionDigitalObservada)
        .join(
            PublicacionDigitalObservada,
            EvidenciaDigital.publicacion_id
            == PublicacionDigitalObservada.id,
        )
        .filter(
            EvidenciaDigital.ejecucion_id == ejecucion_id
        )
        .all()
    )

    evidencias = []

    for evidencia, publicacion in resultados:
        temporalidad, apta_evolucion = clasificar_temporalidad_evidencia(
            publicacion.publicado_en,
            ejecucion.fecha_desde,
            ejecucion.fecha_hasta,
        )

        evidencias.append({
            "evidencia_id": evidencia.id,
            "publicacion_id": publicacion.id,
            "url": publicacion.url_canonica,
            "titulo": publicacion.titulo,
            "contenido": evidencia.contenido,
            "tipo_aparicion": publicacion.tipo_aparicion,
            "publicado_en": publicacion.publicado_en,
            "incorporado_en": evidencia.incorporado_en,
            "temporalidad": temporalidad,
            "apta_para_evolucion_temporal": apta_evolucion,
        })

    return {
        "ejecucion_id": ejecucion_id,
        "total_evidencias": len(evidencias),
        "evidencias": evidencias,
    }


# P4.8.9: lectura de informes sociales ya analizados, sin atribuirlos al corte.
# Se conservan como archivos del Observatorio, no como evidencias de O1.
@router.get("/observacion/{observacion_digital_id}/informes-sociales")
def listar_informes_sociales(
    observacion_digital_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.observacion_repository.obtener_por_id(db, observacion_digital_id)
    if observacion is None:
        raise HTTPException(status_code=404, detail="Observación no encontrada")
    verificar_acceso_cliente(db, usuario, observacion.proyecto.cliente_id)
    
    carpeta_base = Path("capturas") / "informes_sociales"
    carpeta = carpeta_base / str(observacion_digital_id)

    # Compatibilidad con el primer piloto histórico de Porretti.
    # No se utiliza como evidencia del corte O1.
    archivo_piloto = carpeta_base / "primer_informe_p488.json"

    if (
        not carpeta.is_dir()
        and observacion.nombre.strip().casefold()
        == "evolución del posicionamiento digital — martín miguel porretti"
        and archivo_piloto.is_file()
    ):
        carpeta = carpeta_base

    informes = []
    if carpeta.is_dir():
        for archivo in sorted(carpeta.glob("*.json")):
            if carpeta == carpeta_base and archivo.name != "primer_informe_p488.json":
                continue            
            try:
                data = json.loads(archivo.read_text(encoding="utf-8"))
                if (data.get("tipo") != "CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA"
                        or data.get("dentro_periodo_corte") is not False):
                    continue
                registro = {"archivo": archivo.name, "informe": data}

                ruta_metricas = archivo.with_name(
                    archivo.stem + ".metricas_interaccion.json"
                )

                if ruta_metricas.is_file():
                    try:
                        complemento = json.loads(
                            ruta_metricas.read_text(encoding="utf-8")
                        )
                        if (
                            complemento.get("tipo")
                            == "METRICAS_INTERACCION_OBSERVADAS"
                            and complemento.get("fecha_publicacion")
                            == data.get("fecha_publicacion")
                        ):
                            registro["metricas_interaccion"] = complemento
                        else:
                            logger.warning(
                                "Complemento de métricas incompatible: %s",
                                ruta_metricas,
                            )
                    except (OSError, ValueError, TypeError):
                        logger.warning(
                            "Complemento de métricas ilegible: %s",
                            ruta_metricas,
                        )

                informes.append(registro)
                
            except (OSError, ValueError, TypeError):
                logger.warning("Informe social inválido: %s", archivo)
    return {"observacion_digital_id": observacion_digital_id, "informes": informes}
