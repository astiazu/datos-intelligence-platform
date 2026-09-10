# app\services\usuario_cliente_service.py
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.cliente import Cliente
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente
from app.repositories.usuario_cliente_repository import UsuarioClienteRepository
from app.schemas.usuario_cliente import (
    UsuarioClienteCreate,
    UsuarioClienteUpdate,
)


class UsuarioClienteService:

    def __init__(self):
        self.repository = UsuarioClienteRepository()

    def crear(
        self,
        db: Session,
        datos: UsuarioClienteCreate,
    ) -> UsuarioCliente:

        usuario = db.get(Usuario, datos.usuario_id)

        if not usuario:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado.",
            )

        if not usuario.activo:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El usuario está inactivo.",
            )

        cliente = db.get(Cliente, datos.cliente_id)

        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado.",
            )

        if not cliente.activo:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El cliente está inactivo.",
            )

        existente = self.repository.obtener(
            db,
            datos.usuario_id,
            datos.cliente_id,
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El usuario ya posee una membresía para este cliente.",
            )

        membresia = UsuarioCliente(
            usuario_id=datos.usuario_id,
            cliente_id=datos.cliente_id,
            rol=datos.rol,
        )

        try:
            membresia = self.repository.crear(db, membresia)
            db.commit()
            db.refresh(membresia)
            return membresia

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El usuario ya posee una membresía para este cliente.",
            )

    def actualizar(
        self,
        db: Session,
        membresia_id: UUID,
        datos: UsuarioClienteUpdate,
    ) -> UsuarioCliente:

        membresia = self.repository.obtener_por_id(
            db,
            membresia_id,
        )

        if not membresia:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membresía no encontrada.",
            )

        if datos.rol is not None:
            membresia.rol = datos.rol

        if datos.activo is not None:
            membresia.activo = datos.activo

        membresia = self.repository.actualizar(
            db,
            membresia,
        )

        db.commit()
        db.refresh(membresia)

        return membresia

