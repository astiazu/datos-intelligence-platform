# app\repositorys\usuario_cliente_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.usuario_cliente import UsuarioCliente


class UsuarioClienteRepository:

    def crear(
        self,
        db: Session,
        membresia: UsuarioCliente,
    ) -> UsuarioCliente:
        db.add(membresia)
        db.flush()
        db.refresh(membresia)
        return membresia

    def obtener(
        self,
        db: Session,
        usuario_id: UUID,
        cliente_id: UUID,
    ) -> UsuarioCliente | None:
        stmt = select(UsuarioCliente).where(
            UsuarioCliente.usuario_id == usuario_id,
            UsuarioCliente.cliente_id == cliente_id,
        )
        return db.scalar(stmt)

    def obtener_por_id(
        self,
        db: Session,
        membresia_id: UUID,
    ) -> UsuarioCliente | None:
        stmt = select(UsuarioCliente).where(
            UsuarioCliente.id == membresia_id
        )
        return db.scalar(stmt)

    def listar_por_usuario(
        self,
        db: Session,
        usuario_id: UUID,
    ) -> list[UsuarioCliente]:
        stmt = (
            select(UsuarioCliente)
            .where(
                UsuarioCliente.usuario_id == usuario_id,
                UsuarioCliente.activo.is_(True),
            )
            .order_by(UsuarioCliente.creado_en)
        )
        return list(db.scalars(stmt).all())

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[UsuarioCliente]:
        stmt = (
            select(UsuarioCliente)
            .where(
                UsuarioCliente.cliente_id == cliente_id,
                UsuarioCliente.activo.is_(True),
            )
            .order_by(UsuarioCliente.creado_en)
        )
        return list(db.scalars(stmt).all())

    def actualizar(
        self,
        db: Session,
        membresia: UsuarioCliente,
    ) -> UsuarioCliente:
        db.add(membresia)
        db.flush()
        db.refresh(membresia)
        return membresia