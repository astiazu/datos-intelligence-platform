# app/models/intento_reinspeccion_documental.py
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class IntentoReinspeccionDocumental(Base):
    """Bitácora individual de una revisión de publicación conocida.

    No representa evidencia documental ni altera los cortes anteriores.
    """

    __tablename__ = "intentos_reinspeccion_documental"
    __table_args__ = (
        UniqueConstraint("ejecucion_id", "publicacion_id", "numero_intento", name="uq_reinspeccion_corte_publicacion_intento"),
        CheckConstraint("numero_intento >= 1", name="ck_reinspeccion_numero_intento_positivo"),
        CheckConstraint("estado IN ('INICIADO', 'COMPLETADO', 'FALLIDO')", name="ck_reinspeccion_estado"),
        CheckConstraint("estado_recuperacion IN ('NO_INTENTADA', 'RECUPERADA', 'NO_RECUPERABLE')", name="ck_reinspeccion_recuperacion"),
        CheckConstraint("estado_comparacion IN ('NO_APLICA', 'SIN_CAMBIOS', 'MODIFICADO', 'SIN_BASE_COMPARABLE')", name="ck_reinspeccion_comparacion"),
        CheckConstraint("estado_incorporacion IN ('NO_EVALUADA', 'INCORPORADA', 'NO_INCORPORADA')", name="ck_reinspeccion_incorporacion"),
        CheckConstraint("estado_recuperacion = 'RECUPERADA' OR estado_comparacion = 'NO_APLICA'", name="ck_reinspeccion_comparacion_requiere_recuperacion"),
        CheckConstraint("estado_incorporacion != 'INCORPORADA' OR evidencia_nueva_id IS NOT NULL", name="ck_reinspeccion_incorporacion_requiere_evidencia"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ejecucion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ejecuciones_observacion_digital.id", ondelete="RESTRICT"), nullable=False, index=True)
    publicacion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("publicaciones_digitales_observadas.id", ondelete="RESTRICT"), nullable=False, index=True)
    numero_intento: Mapped[int] = mapped_column(Integer, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="INICIADO")
    estado_recuperacion: Mapped[str] = mapped_column(String(20), nullable=False, default="NO_INTENTADA")
    estado_comparacion: Mapped[str] = mapped_column(String(30), nullable=False, default="NO_APLICA")
    estado_incorporacion: Mapped[str] = mapped_column(String(25), nullable=False, default="NO_EVALUADA")
    evidencia_anterior_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("evidencias_digitales.id", ondelete="RESTRICT"), nullable=True)
    evidencia_nueva_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("evidencias_digitales.id", ondelete="RESTRICT"), nullable=True)
    url_solicitada: Mapped[str] = mapped_column(Text, nullable=False)
    url_recuperada: Mapped[str | None] = mapped_column(Text, nullable=True)
    hash_anterior: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hash_actual: Mapped[str | None] = mapped_column(String(64), nullable=True)
    motivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    iniciado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    finalizado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
