from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_cliente,
    verificar_usuario_con_acceso_cliente,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente, TipoUsuario
from app.models.usuario import Usuario
from app.schemas.contacto import (
    ContactoCreate,
    ContactoReadAnalitico,
    ContactoReadPrivado,
    ContactoResumen,
    ContactoUpdate,
)
from app.services.contacto_service import ContactoService


router = APIRouter(
    prefix="/contactos",
    tags=["Contactos"],
)

service = ContactoService()


# ============================================================
# LISTADO GENERAL
# SOLO ADMINISTRADOR DE PLATAFORMA
# ============================================================

@router.get(
    "",
    response_model=list[ContactoResumen],
)
def listar_contactos(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


# ============================================================
# PANEL DATOSCONSULTORA
# VISTA ANALÍTICA, SIN PII
# IMPORTANTE: antes de /{contacto_id}
# ============================================================

@router.get(
    "/panel",
    response_model=list[ContactoReadAnalitico],
)
def listar_contactos_panel(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_usuario_con_acceso_cliente(
        db,
        usuario,
    )

    return service.listar_panel(db)


# ============================================================
# CONTACTOS PRIVADOS DE UN CLIENTE
# ADMIN_CLIENTE / OPERADOR
# ============================================================

@router.get(
    "/cliente/{cliente_id}",
    response_model=list[ContactoResumen],
)
def listar_contactos_por_cliente(
    cliente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.listar_por_cliente(
        db,
        cliente_id,
    )


# ============================================================
# DETALLE PRIVADO
# ADMIN_CLIENTE / OPERADOR DEL CLIENTE PROPIETARIO
# PANEL PURO -> SOLO ADMIN_PLATAFORMA
# ============================================================

@router.get(
    "/{contacto_id}",
    response_model=ContactoReadPrivado,
)
def obtener_contacto(
    contacto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contacto = service.obtener(
        db,
        contacto_id,
    )

    # Contacto sin cliente: pertenece al ámbito global / Panel DC.
    if contacto.cliente_id is None:
        if usuario.tipo != TipoUsuario.ADMIN_PLATAFORMA:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso al detalle privado de este contacto.",
            )

        return contacto

    verificar_acceso_cliente(
        db,
        usuario,
        contacto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return contacto


# ============================================================
# CREAR
# ADMIN_CLIENTE / OPERADOR SOLO EN SU CLIENTE
# ADMIN_PLATAFORMA PUEDE CREAR CONTACTOS GLOBALES
# ============================================================

@router.post(
    "",
    response_model=ContactoReadPrivado,
    status_code=status.HTTP_201_CREATED,
)
def crear_contacto(
    data: ContactoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    # Administrador global: puede gestionar todos los ámbitos.
    if usuario.tipo == TipoUsuario.ADMIN_PLATAFORMA:
        return service.crear(
            db,
            data,
        )

    # Un usuario de cliente nunca puede crear directamente
    # un contacto global.
    if data.cliente_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puede crear contactos globales.",
        )

    verificar_acceso_cliente(
        db,
        usuario,
        data.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    # La promoción al Panel DC es una decisión de plataforma.
    if data.habilitado_panel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puede habilitar contactos para el Panel DatosConsultora.",
        )

    return service.crear(
        db,
        data,
    )


# ============================================================
# ACTUALIZAR
# ADMIN_CLIENTE / OPERADOR SOLO CONTACTOS PROPIOS
# CAMPOS GLOBALES RESERVADOS A PLATAFORMA
# ============================================================

@router.patch(
    "/{contacto_id}",
    response_model=ContactoReadPrivado,
)
def actualizar_contacto(
    contacto_id: UUID,
    data: ContactoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contacto = service.obtener(
        db,
        contacto_id,
    )

    # ADMIN_PLATAFORMA puede administrar completamente el contacto.
    if usuario.tipo == TipoUsuario.ADMIN_PLATAFORMA:
        return service.actualizar(
            db,
            contacto_id,
            data,
        )

    # Un contacto global / Panel puro no puede administrarse
    # desde un tenant.
    if contacto.cliente_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puede modificar contactos globales.",
        )

    verificar_acceso_cliente(
        db,
        usuario,
        contacto.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    cambios = data.model_dump(
        exclude_unset=True,
    )

    # Campos cuyo alcance supera al cliente.
    campos_restringidos = {
        "cliente_id",
        "habilitado_panel",
        "baja_global",
    }

    if campos_restringidos.intersection(cambios):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "No puede modificar la pertenencia del contacto "
                "ni campos de administración global."
            ),
        )

    return service.actualizar(
        db,
        contacto_id,
        data,
    )