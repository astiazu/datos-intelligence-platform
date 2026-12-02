# app\repositories\publicacion_digital_repository.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.publicacion_digital_observada import (
    PublicacionDigitalObservada,
)


class PublicacionDigitalRepository:
    def listar_por_observacion(
        self,
        db: Session,
        observacion_digital_id: UUID,
    ) -> list[PublicacionDigitalObservada]:
        statement = (
            select(PublicacionDigitalObservada)
            .where(
                PublicacionDigitalObservada.observacion_digital_id
                == observacion_digital_id,
            )
            .order_by(
                PublicacionDigitalObservada.primera_observacion_en.asc(),
                PublicacionDigitalObservada.id.asc(),
            )
        )
        return list(db.scalars(statement).all())

    def obtener_por_url(
        self,
        db: Session,
        observacion_digital_id: UUID,
        url_canonica: str,
    ) -> PublicacionDigitalObservada | None:
        stmt = select(PublicacionDigitalObservada).where(
            PublicacionDigitalObservada.observacion_digital_id
            == observacion_digital_id,
            PublicacionDigitalObservada.url_canonica
            == url_canonica,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        publicacion: PublicacionDigitalObservada,
    ) -> PublicacionDigitalObservada:
        db.add(publicacion)
        db.flush()
        db.refresh(publicacion)

        return publicacion

    def listar_para_reinspeccion(
        self,
        db: Session,
        observacion_digital_id: UUID,
        limite: int = 20,
    ) -> list[PublicacionDigitalObservada]:
        """
        Selecciona publicaciones web conocidas para una futura
        reinspección documental.

        No recupera documentos, no modifica registros y
        no determina si una publicación cambió.
        """
        if limite < 1:
            raise ValueError("El límite debe ser mayor que cero.")

        stmt = (
            select(PublicacionDigitalObservada)
            .where(
                PublicacionDigitalObservada.observacion_digital_id
                == observacion_digital_id,
                PublicacionDigitalObservada.plataforma
                == "WEB_PUBLICA",
                PublicacionDigitalObservada.tipo_publicacion
                == "DOCUMENTO_WEB",
                PublicacionDigitalObservada.url_canonica.is_not(None),
                PublicacionDigitalObservada.url_canonica != "",
            )
            .order_by(
                PublicacionDigitalObservada.ultima_observacion_en.asc(),
                PublicacionDigitalObservada.id.asc(),
            )
            .limit(limite)
        )

        return list(db.scalars(stmt).all())    
