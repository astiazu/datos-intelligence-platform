from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente
from app.repositories.usuario_cliente_repository import (
    UsuarioClienteRepository,
)
from app.models.enums import RolUsuarioCliente, TipoUsuario

from app.repositories.proyecto_repository import ProyectoRepository
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.escucha_repository import EscuchaRepository

from app.repositories.universo_repository import UniversoRepository
from app.repositories.muestra_repository import MuestraRepository

from app.repositories.contacto_repository import ContactoRepository

from app.repositories.encuesta_repository import EncuestaRepository

from app.repositories.campana_repository import CampanaRepository

from app.repositories.participacion_repository import ParticipacionRepository

from app.repositories.respuesta_repository import RespuestaRepository

from app.models.encuesta import Pregunta, PreguntaOpcion


def get_current_membership(
    cliente_id: UUID,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UsuarioCliente:

    membresia = UsuarioClienteRepository().obtener(
        db,
        usuario.id,
        cliente_id,
    )

    if membresia is None or not membresia.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a este cliente.",
        )

    return membresia


def verificar_acceso_cliente(
    db: Session,
    usuario: Usuario,
    cliente_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
) -> UsuarioCliente | None:

    # El administrador global de la plataforma
    # no necesita membresía en cada cliente.
    if usuario.tipo == TipoUsuario.ADMIN_PLATAFORMA:
        return None

    membresia = UsuarioClienteRepository().obtener(
        db,
        usuario.id,
        cliente_id,
    )

    if membresia is None or not membresia.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a este cliente.",
        )

    if (
        roles_permitidos is not None
        and membresia.rol not in roles_permitidos
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos suficientes para esta operación.",
        )

    return membresia

def verificar_usuario_con_acceso_cliente(
    db: Session,
    usuario: Usuario,
) -> None:

    if usuario.tipo == TipoUsuario.ADMIN_PLATAFORMA:
        return

    membresias = UsuarioClienteRepository().listar_por_usuario(
        db,
        usuario.id,
    )

    if not membresias:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario no tiene acceso a ningún cliente activo.",
        )

def verificar_acceso_proyecto(
    db: Session,
    usuario: Usuario,
    proyecto_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    proyecto = ProyectoRepository().obtener_por_id(
        db,
        proyecto_id,
    )

    if proyecto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proyecto no encontrado.",
        )

    verificar_acceso_cliente(
        db,
        usuario,
        proyecto.cliente_id,
        roles_permitidos=roles_permitidos,
    )

    return proyecto


def verificar_acceso_investigacion(
    db: Session,
    usuario: Usuario,
    investigacion_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    investigacion = InvestigacionRepository().obtener_por_id(
        db,
        investigacion_id,
    )

    if investigacion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigación no encontrada.",
        )

    verificar_acceso_proyecto(
        db,
        usuario,
        investigacion.proyecto_id,
        roles_permitidos=roles_permitidos,
    )

    return investigacion

def verificar_acceso_escucha(
    db: Session,
    usuario: Usuario,
    escucha_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    escucha = EscuchaRepository().obtener_por_id(
        db,
        escucha_id,
    )

    if escucha is None or not escucha.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escucha no encontrada.",
        )

    verificar_acceso_cliente(
        db,
        usuario,
        escucha.cliente_id,
        roles_permitidos=roles_permitidos,
    )

    return escucha

def verificar_acceso_universo(
    db: Session,
    usuario: Usuario,
    universo_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    universo = UniversoRepository().obtener_por_id(
        db,
        universo_id,
    )

    if universo is None or not universo.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Universo no encontrado.",
        )

    verificar_acceso_investigacion(
        db,
        usuario,
        universo.investigacion_id,
        roles_permitidos=roles_permitidos,
    )

    return universo


def verificar_acceso_muestra(
    db: Session,
    usuario: Usuario,
    muestra_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    muestra = MuestraRepository().obtener_por_id(
        db,
        muestra_id,
    )

    if muestra is None or not muestra.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Muestra no encontrada.",
        )

    verificar_acceso_investigacion(
        db,
        usuario,
        muestra.investigacion_id,
        roles_permitidos=roles_permitidos,
    )

    return muestra

def verificar_contacto_utilizable_en_universo(
    db: Session,
    usuario: Usuario,
    universo_id: UUID,
    contacto_id: UUID,
):
    universo = verificar_acceso_universo(
        db,
        usuario,
        universo_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    investigacion = verificar_acceso_investigacion(
        db,
        usuario,
        universo.investigacion_id,
    )

    proyecto = verificar_acceso_proyecto(
        db,
        usuario,
        investigacion.proyecto_id,
    )

    contacto = ContactoRepository().obtener_por_id(
        db,
        contacto_id,
    )

    if contacto is None or not contacto.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contacto no encontrado.",
        )

    # ADMIN_PLATAFORMA puede operar globalmente.
    if usuario.tipo == TipoUsuario.ADMIN_PLATAFORMA:
        return contacto

    # Contacto privado del mismo cliente.
    if contacto.cliente_id == proyecto.cliente_id:
        return contacto

    # Contacto perteneciente al Panel DC.
    if (
        contacto.habilitado_panel
        and contacto.consentimiento_contacto
        and not contacto.baja_global
        and contacto.activo
    ):
        return contacto

    # Contacto privado de otro cliente o global no habilitado.
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="El contacto no está disponible para este universo.",
    )

def verificar_acceso_encuesta(
    db: Session,
    usuario: Usuario,
    encuesta_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    encuesta = EncuestaRepository().obtener_por_id(
        db,
        encuesta_id,
    )

    if encuesta is None or not encuesta.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Encuesta no encontrada.",
        )

    verificar_acceso_investigacion(
        db,
        usuario,
        encuesta.investigacion_id,
        roles_permitidos=roles_permitidos,
    )

    return encuesta

def verificar_acceso_campana(
    db: Session,
    usuario: Usuario,
    campana_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    campana = CampanaRepository.obtener_por_id(
        db,
        campana_id,
    )

    if campana is None or not campana.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaña no encontrada.",
        )

    verificar_acceso_investigacion(
        db,
        usuario,
        campana.investigacion_id,
        roles_permitidos=roles_permitidos,
    )

    return campana

def verificar_acceso_participacion(
    db: Session,
    usuario: Usuario,
    participacion_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    participacion = ParticipacionRepository.obtener_por_id(
        db,
        participacion_id,
    )

    if participacion is None or not participacion.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Participación no encontrada.",
        )

    verificar_acceso_campana(
        db,
        usuario,
        participacion.campana_id,
        roles_permitidos=roles_permitidos,
    )

    return participacion

def verificar_acceso_respuesta(
    db: Session,
    usuario: Usuario,
    respuesta_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    respuesta = RespuestaRepository.obtener_por_id(
        db,
        respuesta_id,
    )

    if respuesta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Respuesta no encontrada.",
        )

    verificar_acceso_participacion(
        db,
        usuario,
        respuesta.participacion_id,
        roles_permitidos=roles_permitidos,
    )

    return respuesta

def verificar_acceso_pregunta(
    db: Session,
    usuario: Usuario,
    pregunta_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    pregunta = db.get(
        Pregunta,
        pregunta_id,
    )

    if pregunta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pregunta no encontrada.",
        )

    verificar_acceso_encuesta(
        db,
        usuario,
        pregunta.encuesta_id,
        roles_permitidos=roles_permitidos,
    )

    return pregunta

def verificar_acceso_opcion_pregunta(
    db: Session,
    usuario: Usuario,
    opcion_id: UUID,
    roles_permitidos: tuple[RolUsuarioCliente, ...] | None = None,
):
    opcion = db.get(
        PreguntaOpcion,
        opcion_id,
    )

    if opcion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Opción de pregunta no encontrada.",
        )

    verificar_acceso_pregunta(
        db,
        usuario,
        opcion.pregunta_id,
        roles_permitidos=roles_permitidos,
    )

    return opcion