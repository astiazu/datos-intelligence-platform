# app/services/registro_service.py

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    crear_access_token,
    hashear_password,
)
from app.models.cliente import Cliente
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente
from app.repositories.cliente_repository import ClienteRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.registro import RegistroCreate, RegistroRead


class RegistroService:

    def __init__(self):
        self.usuario_repository = UsuarioRepository()
        self.cliente_repository = ClienteRepository()

    def registrar(
        self,
        db: Session,
        data: RegistroCreate,
    ) -> RegistroRead:

        email = data.email.strip().lower()
        nombres = data.nombres.strip()

        apellido = (
            data.apellido.strip()
            if data.apellido
            else None
        )

        cliente_nombre = data.cliente_nombre.strip()

        cliente_descripcion = (
            data.cliente_descripcion.strip()
            if data.cliente_descripcion
            else None
        )

        # -------------------------------------------------
        # VALIDACIONES
        # -------------------------------------------------

        if not nombres:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El nombre es obligatorio.",
            )

        if len(cliente_nombre) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El nombre de la organización debe "
                    "tener al menos 2 caracteres."
                ),
            )

        usuario_existente = (
            self.usuario_repository.obtener_por_email(
                db,
                email,
            )
        )

        if usuario_existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un usuario con ese email.",
            )

        cliente_existente = (
            self.cliente_repository.obtener_por_nombre(
                db,
                cliente_nombre,
            )
        )

        if cliente_existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe un cliente con ese nombre."
                ),
            )

        # -------------------------------------------------
        # TRANSACCIÓN DE REGISTRO
        # -------------------------------------------------

        try:
            usuario = Usuario(
                email=email,
                password_hash=hashear_password(
                    data.password
                ),
                nombres=nombres,
                apellido=apellido,
            )

            db.add(usuario)
            db.flush()

            cliente = Cliente(
                nombre=cliente_nombre,
                descripcion=cliente_descripcion,
            )

            db.add(cliente)
            db.flush()

            membresia = UsuarioCliente(
                usuario_id=usuario.id,
                cliente_id=cliente.id,
                rol=RolUsuarioCliente.ADMIN_CLIENTE,
            )

            db.add(membresia)
            db.flush()

            # Un único commit para las tres entidades.
            db.commit()

            db.refresh(usuario)
            db.refresh(cliente)
            db.refresh(membresia)

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No se pudo completar el registro. "
                    "El usuario o la organización ya existen."
                ),
            )

        except Exception:
            db.rollback()
            raise

        # -------------------------------------------------
        # SESIÓN INMEDIATA
        # -------------------------------------------------

        access_token = crear_access_token(
            usuario.id
        )

        return RegistroRead(
            usuario=usuario,
            cliente=cliente,
            membresia=membresia,
            access_token=access_token,
            token_type="bearer",
        )