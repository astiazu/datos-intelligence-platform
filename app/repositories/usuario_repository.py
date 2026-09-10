from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.usuario import Usuario


class UsuarioRepository:

    def crear(
        self,
        db: Session,
        usuario: Usuario,
    ) -> Usuario:
        db.add(usuario)
        db.flush()
        db.refresh(usuario)
        return usuario

    def obtener_por_id(
        self,
        db: Session,
        usuario_id: UUID,
    ) -> Usuario | None:
        stmt = select(Usuario).where(
            Usuario.id == usuario_id
        )
        return db.scalar(stmt)

    def obtener_por_email(
        self,
        db: Session,
        email: str,
    ) -> Usuario | None:
        stmt = select(Usuario).where(
            Usuario.email == email
        )
        return db.scalar(stmt)

    def listar_activos(
        self,
        db: Session,
    ) -> list[Usuario]:
        stmt = (
            select(Usuario)
            .where(Usuario.activo.is_(True))
            .order_by(Usuario.apellido, Usuario.nombres)
        )
        return list(db.scalars(stmt).all())