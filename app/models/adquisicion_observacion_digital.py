import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AdquisicionObservacionDigital(Base):
    """Registro durable de una operación de adquisición, independiente de cortes."""

    __tablename__ = "adquisiciones_observacion_digital"
    __table_args__ = (
        UniqueConstraint(
            "observacion_digital_id",
            "clave_idempotencia",
            name="uq_adquisicion_observacion_clave_idempotencia",
        ),
        UniqueConstraint(
            "id",
            "observacion_digital_id",
            name="uq_adquisicion_id_observacion",
        ),
        CheckConstraint(
            "periodo_documental_desde IS NULL "
            "OR periodo_documental_hasta IS NULL "
            "OR periodo_documental_desde <= periodo_documental_hasta",
            name="ck_adquisicion_periodo_documental",
        ),
        CheckConstraint(
            "estado_incorporacion IN "
            "('NO_INCORPORADA', 'PARCIAL', 'INCORPORADA')",
            name="ck_adquisicion_estado_incorporacion",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    observacion_digital_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "observaciones_digitales_proyecto.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    origen: Mapped[str] = mapped_column(String(60), nullable=False)
    fuente: Mapped[str] = mapped_column(String(160), nullable=False)
    identidad_operacion: Mapped[str] = mapped_column(String(1000), nullable=False)
    clave_idempotencia: Mapped[str] = mapped_column(String(64), nullable=False)

    inventario_externo_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    ejecucion_externa_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    periodo_documental_desde: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    periodo_documental_hasta: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    fecha_adquisicion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    registrada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    estado_origen: Mapped[str | None] = mapped_column(String(80), nullable=True)
    estado_incorporacion: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="NO_INCORPORADA",
        server_default="NO_INCORPORADA",
    )

    referencia_documental: Mapped[str | None] = mapped_column(Text, nullable=True)
    hashes_documentales: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version_marco: Mapped[str | None] = mapped_column(String(160), nullable=True)
    marco_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    observacion = relationship(
        "ObservacionDigitalProyecto",
        back_populates="adquisiciones",
        passive_deletes="all",
    )
