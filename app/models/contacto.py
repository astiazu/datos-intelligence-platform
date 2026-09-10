# app\models\contacto.py
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import (
    CanalPreferido,
    EstadoValidacionContacto,
    OrigenContacto,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Contacto(Base):
    __tablename__ = "contactos"

    # =========================================================
    # IDENTIFICACIÓN INTERNA
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    cliente_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            "clientes.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    # =========================================================
    # IDENTIDAD PERSONAL
    # =========================================================

    nombres: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    apellido: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    tipo_documento: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    numero_documento: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
        index=True,
    )

    documento_normalizado: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
        index=True,
    )

    # =========================================================
    # CONTACTABILIDAD
    # =========================================================

    telefono: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
    )

    telefono_normalizado: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
        index=True,
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    email_normalizado: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    canal_preferido: Mapped[CanalPreferido | None] = mapped_column(
        Enum(
            CanalPreferido,
            name="canal_preferido_contacto",
            native_enum=False,
        ),
        nullable=True,
    )

    # =========================================================
    # DEMOGRAFÍA
    # =========================================================

    fecha_nacimiento: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    edad_informada: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    sexo: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
        index=True,
    )

    genero: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    estado_civil: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    nacionalidad: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    pais_nacimiento: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # =========================================================
    # EDUCACIÓN
    # =========================================================

    nivel_educativo: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    estudiante: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    # =========================================================
    # OCUPACIÓN / ACTIVIDAD
    # =========================================================

    ocupacion: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    profesion: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    situacion_laboral: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    sector_laboral: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # =========================================================
    # PERFIL SOCIOECONÓMICO
    # =========================================================

    nivel_socioeconomico: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    ingreso_rango: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # =========================================================
    # HOGAR
    # =========================================================

    cantidad_integrantes_hogar: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    cantidad_hijos: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    tipo_vivienda: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    # =========================================================
    # TERRITORIO
    # =========================================================

    pais: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    provincia: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    departamento: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        index=True,
    )

    localidad: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        index=True,
    )

    barrio: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        index=True,
    )

    zona: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        index=True,
    )

    codigo_postal: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    direccion: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    latitud: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=10,
            scale=7,
        ),
        nullable=True,
    )

    longitud: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=10,
            scale=7,
        ),
        nullable=True,
    )

    # =========================================================
    # PANEL DATOSCONSULTORA
    # =========================================================

    habilitado_panel: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    fecha_habilitacion_panel: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # =========================================================
    # CONSENTIMIENTO / PRIVACIDAD
    # =========================================================

    consentimiento_contacto: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    fecha_consentimiento: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    origen_consentimiento: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    baja_global: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    fecha_baja: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    motivo_baja: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # =========================================================
    # ORIGEN / TRAZABILIDAD
    # =========================================================

    origen: Mapped[OrigenContacto] = mapped_column(
        Enum(
            OrigenContacto,
            name="origen_contacto",
            native_enum=False,
        ),
        nullable=False,
        default=OrigenContacto.MANUAL,
        index=True,
    )

    fuente_nombre: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    lote_importacion: Mapped[uuid.UUID | None] = mapped_column(
        nullable=True,
        index=True,
    )

    fecha_dato_origen: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    # =========================================================
    # CALIDAD DEL DATO
    # =========================================================

    estado_validacion: Mapped[
        EstadoValidacionContacto
    ] = mapped_column(
        Enum(
            EstadoValidacionContacto,
            name="estado_validacion_contacto",
            native_enum=False,
        ),
        nullable=False,
        default=EstadoValidacionContacto.PENDIENTE,
        index=True,
    )

    posible_duplicado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    telefono_validado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    email_validado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    datos_completos_pct: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=5,
            scale=2,
        ),
        nullable=True,
    )

    observaciones_calidad: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # SISTEMA
    # =========================================================

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    # =========================================================
    # RELACIONES
    # =========================================================

    cliente = relationship(
        "Cliente",
        back_populates="contactos",
    )