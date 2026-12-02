# app/api/routes/observaciones_digitales_proyecto.py

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.repositories.publicacion_digital_repository import PublicacionDigitalRepository
from app.schemas.observacion_digital_proyecto import (
    ObservacionDigitalProyectoCreate,
    ObservacionDigitalProyectoRead,
    ObservacionDigitalProyectoUpdate,
)
from app.schemas.adquisicion_observacion_digital import (
    AdquisicionObservacionDigitalCreate,
    AdquisicionObservacionDigitalRead,
    AdquisicionObservacionDigitalRegistro,
)
from app.services.adquisicion_observacion_digital_service import (
    AdquisicionObservacionDigitalService,
)
from app.services.observacion_digital_proyecto_service import (
    ObservacionDigitalProyectoService,
)
from app.schemas.snapshot_metrica_publicacion_digital import (
    SnapshotMetricaCreate, SnapshotMetricaRead, SnapshotMetricaRegistro,
)
from app.services.snapshot_metrica_publicacion_digital_service import (
    SnapshotMetricaPublicacionDigitalService,
)
from app.schemas.publicacion_digital_observada import PublicacionDigitalObservadaRead


router = APIRouter(
    prefix="/observaciones-digitales-proyecto",
    tags=["Observaciones digitales de proyecto"],
)

service = ObservacionDigitalProyectoService()
adquisicion_service = AdquisicionObservacionDigitalService()
snapshot_metrica_service = SnapshotMetricaPublicacionDigitalService()
publicacion_repository = PublicacionDigitalRepository()


@router.get(
    "/{observacion_id}/publicaciones",
    response_model=list[PublicacionDigitalObservadaRead],
)
def listar_publicaciones_observacion(
    observacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        service.obtener_por_id(db, observacion_id)

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )
    return publicacion_repository.listar_por_observacion(db, observacion_id)


@router.post(
    "/{observacion_id}/publicaciones/{publicacion_id}/adquisiciones/{adquisicion_id}/snapshots-metricas",
    response_model=SnapshotMetricaRegistro,
    status_code=status.HTTP_201_CREATED,
)
def registrar_snapshot_metricas(
    observacion_id: UUID,
    publicacion_id: UUID,
    adquisicion_id: UUID,
    data: SnapshotMetricaCreate,
    response: Response,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        service.obtener_por_id(db, observacion_id)
    verificar_acceso_cliente(
        db, usuario, observacion.proyecto.cliente_id,
        roles_permitidos=(RolUsuarioCliente.ADMIN_CLIENTE, RolUsuarioCliente.OPERADOR),
    )
    snapshot, creado = snapshot_metrica_service.registrar(
        db, observacion_id, publicacion_id, adquisicion_id, data
    )
    response.status_code = status.HTTP_201_CREATED if creado else status.HTTP_200_OK
    return {"snapshot": snapshot, "registrado_ahora": creado}


@router.get(
    "/{observacion_id}/publicaciones/{publicacion_id}/snapshots-metricas",
    response_model=list[SnapshotMetricaRead],
)
def listar_snapshots_metricas(
    observacion_id: UUID,
    publicacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        service.obtener_por_id(db, observacion_id)
    verificar_acceso_cliente(db, usuario, observacion.proyecto.cliente_id)
    return snapshot_metrica_service.listar_publicacion(db, observacion_id, publicacion_id)


@router.post(
    "/{observacion_id}/adquisiciones",
    response_model=AdquisicionObservacionDigitalRegistro,
    status_code=status.HTTP_201_CREATED,
)
def registrar_adquisicion(
    observacion_id: UUID,
    data: AdquisicionObservacionDigitalCreate,
    response: Response,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        service.obtener_por_id(db, observacion_id)

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    adquisicion, creada = adquisicion_service.registrar(db, observacion_id, data)
    response.status_code = (
        status.HTTP_201_CREATED if creada else status.HTTP_200_OK
    )
    return {"adquisicion": adquisicion, "registrada_ahora": creada}


@router.get(
    "/{observacion_id}/adquisiciones",
    response_model=list[AdquisicionObservacionDigitalRead],
)
def listar_adquisiciones(
    observacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        service.obtener_por_id(db, observacion_id)

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )
    return adquisicion_service.listar(db, observacion_id)


@router.get(
    "/proyecto/{proyecto_id}",
    response_model=list[ObservacionDigitalProyectoRead],
)
def listar_observaciones_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.proyecto_repository.obtener_por_id(
        db,
        proyecto_id,
    )

    if not proyecto:
        return service.listar_por_proyecto(
            db,
            proyecto_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
    )

    return service.listar_por_proyecto(
        db,
        proyecto_id,
    )


@router.get(
    "/{observacion_id}",
    response_model=ObservacionDigitalProyectoRead,
)
def obtener_observacion(
    observacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(
        db,
        observacion_id,
    )

    if not observacion:
        return service.obtener_por_id(
            db,
            observacion_id,
        )

    verificar_acceso_cliente(
        db,
        usuario,
        observacion.proyecto.cliente_id,
    )

    return observacion


@router.post(
    "",
    response_model=ObservacionDigitalProyectoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_observacion(
    data: ObservacionDigitalProyectoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    proyecto = service.proyecto_repository.obtener_por_id(
        db,
        data.proyecto_id,
    )

    if not proyecto:
        return service.crear(
            db,
            data,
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

    return service.crear(
        db,
        data,
    )


@router.patch(
    "/{observacion_id}",
    response_model=ObservacionDigitalProyectoRead,
)
def actualizar_observacion(
    observacion_id: UUID,
    data: ObservacionDigitalProyectoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    observacion = service.repository.obtener_por_id(
        db,
        observacion_id,
    )

    if not observacion:
        return service.actualizar(
            db,
            observacion_id,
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

    return service.actualizar(
        db,
        observacion_id,
        data,
    )
