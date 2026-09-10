from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.contacto import Contacto


class ContactoRepository:

    def listar(self, db: Session) -> list[Contacto]:
        stmt = (
            select(Contacto)
            .where(Contacto.activo.is_(True))
            .order_by(Contacto.apellido, Contacto.nombres)
        )

        return list(db.scalars(stmt).all())

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Contacto]:
        stmt = (
            select(Contacto)
            .where(
                Contacto.cliente_id == cliente_id,
                Contacto.activo.is_(True),
            )
            .order_by(Contacto.apellido, Contacto.nombres)
        )

        return list(db.scalars(stmt).all())

    def listar_panel(self, db: Session) -> list[Contacto]:
        stmt = (
            select(Contacto)
            .where(
                Contacto.habilitado_panel.is_(True),
                Contacto.consentimiento_contacto.is_(True),
                Contacto.activo.is_(True),
                Contacto.baja_global.is_(False),
            )
            .order_by(Contacto.apellido, Contacto.nombres)
        )

        return list(db.scalars(stmt).all())
    
    def obtener_por_id(
        self,
        db: Session,
        contacto_id: UUID,
    ) -> Contacto | None:
        stmt = select(Contacto).where(
            Contacto.id == contacto_id
        )

        return db.scalar(stmt)

    def obtener_por_documento_normalizado(
        self,
        db: Session,
        documento_normalizado: str,
        cliente_id: UUID | None = None,
    ) -> list[Contacto]:
        stmt = select(Contacto).where(
            Contacto.documento_normalizado == documento_normalizado,
            Contacto.activo.is_(True),
        )

        if cliente_id is not None:
            stmt = stmt.where(
                Contacto.cliente_id == cliente_id
            )

        return list(db.scalars(stmt).all())

    def obtener_por_telefono_normalizado(
        self,
        db: Session,
        telefono_normalizado: str,
        cliente_id: UUID | None = None,
    ) -> list[Contacto]:
        stmt = select(Contacto).where(
            Contacto.telefono_normalizado == telefono_normalizado,
            Contacto.activo.is_(True),
        )

        if cliente_id is not None:
            stmt = stmt.where(
                Contacto.cliente_id == cliente_id
            )

        return list(db.scalars(stmt).all())

    def obtener_por_email_normalizado(
        self,
        db: Session,
        email_normalizado: str,
        cliente_id: UUID | None = None,
    ) -> list[Contacto]:
        stmt = select(Contacto).where(
            Contacto.email_normalizado == email_normalizado,
            Contacto.activo.is_(True),
        )

        if cliente_id is not None:
            stmt = stmt.where(
                Contacto.cliente_id == cliente_id
            )

        return list(db.scalars(stmt).all())

    def crear(
        self,
        db: Session,
        contacto: Contacto,
    ) -> Contacto:
        db.add(contacto)
        db.commit()
        db.refresh(contacto)

        return contacto

    def guardar(
        self,
        db: Session,
        contacto: Contacto,
    ) -> Contacto:
        db.add(contacto)
        db.commit()
        db.refresh(contacto)

        return contacto