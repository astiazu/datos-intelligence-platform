# app\schemas\contacto.py
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    CanalPreferido,
    EstadoValidacionContacto,
    OrigenContacto,
)


# ============================================================
# CREACIÓN
# ============================================================

class ContactoCreate(BaseModel):
    # Pertenencia
    cliente_id: UUID | None = None

    # Identidad
    nombres: str | None = Field(default=None, max_length=150)
    apellido: str | None = Field(default=None, max_length=150)
    tipo_documento: str | None = Field(default=None, max_length=30)
    numero_documento: str | None = Field(default=None, max_length=40)

    # Contactabilidad
    telefono: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    canal_preferido: CanalPreferido | None = None

    # Demografía
    fecha_nacimiento: date | None = None
    edad_informada: int | None = Field(default=None, ge=0, le=120)
    sexo: str | None = Field(default=None, max_length=30)
    genero: str | None = Field(default=None, max_length=50)
    estado_civil: str | None = Field(default=None, max_length=50)
    nacionalidad: str | None = Field(default=None, max_length=80)
    pais_nacimiento: str | None = Field(default=None, max_length=100)

    # Educación
    nivel_educativo: str | None = Field(default=None, max_length=100)
    estudiante: bool | None = None

    # Ocupación
    ocupacion: str | None = Field(default=None, max_length=150)
    profesion: str | None = Field(default=None, max_length=150)
    situacion_laboral: str | None = Field(default=None, max_length=100)
    sector_laboral: str | None = Field(default=None, max_length=100)

    # Socioeconómico
    nivel_socioeconomico: str | None = Field(default=None, max_length=50)
    ingreso_rango: str | None = Field(default=None, max_length=100)

    # Hogar
    cantidad_integrantes_hogar: int | None = Field(default=None, ge=1)
    cantidad_hijos: int | None = Field(default=None, ge=0)
    tipo_vivienda: str | None = Field(default=None, max_length=80)

    # Territorio
    pais: str | None = Field(default=None, max_length=100)
    provincia: str | None = Field(default=None, max_length=100)
    departamento: str | None = Field(default=None, max_length=120)
    localidad: str | None = Field(default=None, max_length=120)
    barrio: str | None = Field(default=None, max_length=120)
    zona: str | None = Field(default=None, max_length=120)
    codigo_postal: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=255)

    latitud: Decimal | None = Field(
        default=None,
        ge=Decimal("-90"),
        le=Decimal("90"),
    )

    longitud: Decimal | None = Field(
        default=None,
        ge=Decimal("-180"),
        le=Decimal("180"),
    )

    # Panel
    habilitado_panel: bool = False

    # Consentimiento
    consentimiento_contacto: bool = False
    origen_consentimiento: str | None = Field(
        default=None,
        max_length=150,
    )

    # Fuente
    origen: OrigenContacto = OrigenContacto.MANUAL
    fuente_nombre: str | None = Field(default=None, max_length=255)
    lote_importacion: UUID | None = None
    fecha_dato_origen: date | None = None

    # Calidad
    estado_validacion: EstadoValidacionContacto = (
        EstadoValidacionContacto.PENDIENTE
    )

    posible_duplicado: bool = False


# ============================================================
# ACTUALIZACIÓN
# Todos opcionales porque se utilizará PATCH
# ============================================================

class ContactoUpdate(BaseModel):
    cliente_id: UUID | None = None

    nombres: str | None = Field(default=None, max_length=150)
    apellido: str | None = Field(default=None, max_length=150)
    tipo_documento: str | None = Field(default=None, max_length=30)
    numero_documento: str | None = Field(default=None, max_length=40)

    telefono: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    canal_preferido: CanalPreferido | None = None

    fecha_nacimiento: date | None = None
    edad_informada: int | None = Field(default=None, ge=0, le=120)

    sexo: str | None = Field(default=None, max_length=30)
    genero: str | None = Field(default=None, max_length=50)
    estado_civil: str | None = Field(default=None, max_length=50)
    nacionalidad: str | None = Field(default=None, max_length=80)
    pais_nacimiento: str | None = Field(default=None, max_length=100)

    nivel_educativo: str | None = Field(default=None, max_length=100)
    estudiante: bool | None = None

    ocupacion: str | None = Field(default=None, max_length=150)
    profesion: str | None = Field(default=None, max_length=150)
    situacion_laboral: str | None = Field(default=None, max_length=100)
    sector_laboral: str | None = Field(default=None, max_length=100)

    nivel_socioeconomico: str | None = Field(default=None, max_length=50)
    ingreso_rango: str | None = Field(default=None, max_length=100)

    cantidad_integrantes_hogar: int | None = Field(default=None, ge=1)
    cantidad_hijos: int | None = Field(default=None, ge=0)
    tipo_vivienda: str | None = Field(default=None, max_length=80)

    pais: str | None = Field(default=None, max_length=100)
    provincia: str | None = Field(default=None, max_length=100)
    departamento: str | None = Field(default=None, max_length=120)
    localidad: str | None = Field(default=None, max_length=120)
    barrio: str | None = Field(default=None, max_length=120)
    zona: str | None = Field(default=None, max_length=120)
    codigo_postal: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=255)

    latitud: Decimal | None = Field(
        default=None,
        ge=Decimal("-90"),
        le=Decimal("90"),
    )

    longitud: Decimal | None = Field(
        default=None,
        ge=Decimal("-180"),
        le=Decimal("180"),
    )

    habilitado_panel: bool | None = None

    consentimiento_contacto: bool | None = None

    origen_consentimiento: str | None = Field(
        default=None,
        max_length=150,
    )

    baja_global: bool | None = None

    motivo_baja: str | None = Field(
        default=None,
        max_length=255,
    )

    origen: OrigenContacto | None = None
    fuente_nombre: str | None = Field(default=None, max_length=255)
    lote_importacion: UUID | None = None
    fecha_dato_origen: date | None = None

    estado_validacion: EstadoValidacionContacto | None = None
    posible_duplicado: bool | None = None

    telefono_validado: bool | None = None
    email_validado: bool | None = None

    activo: bool | None = None


# ============================================================
# LECTURA PRIVADA
# Administración interna / base privada del cliente
# Incluye PII
# ============================================================

class ContactoReadPrivado(BaseModel):
    id: UUID
    cliente_id: UUID | None

    # Identidad
    nombres: str | None
    apellido: str | None
    tipo_documento: str | None
    numero_documento: str | None

    # Contactabilidad
    telefono: str | None
    email: str | None
    canal_preferido: CanalPreferido | None

    # Demografía
    fecha_nacimiento: date | None
    edad_informada: int | None
    sexo: str | None
    genero: str | None
    estado_civil: str | None
    nacionalidad: str | None
    pais_nacimiento: str | None

    # Educación
    nivel_educativo: str | None
    estudiante: bool | None

    # Ocupación
    ocupacion: str | None
    profesion: str | None
    situacion_laboral: str | None
    sector_laboral: str | None

    # Socioeconómico
    nivel_socioeconomico: str | None
    ingreso_rango: str | None

    # Hogar
    cantidad_integrantes_hogar: int | None
    cantidad_hijos: int | None
    tipo_vivienda: str | None

    # Territorio
    pais: str | None
    provincia: str | None
    departamento: str | None
    localidad: str | None
    barrio: str | None
    zona: str | None
    codigo_postal: str | None
    direccion: str | None
    latitud: Decimal | None
    longitud: Decimal | None

    # Panel
    habilitado_panel: bool
    fecha_habilitacion_panel: datetime | None

    # Consentimiento
    consentimiento_contacto: bool
    fecha_consentimiento: datetime | None
    origen_consentimiento: str | None
    baja_global: bool
    fecha_baja: datetime | None
    motivo_baja: str | None

    # Fuente
    origen: OrigenContacto
    fuente_nombre: str | None
    lote_importacion: UUID | None
    fecha_dato_origen: date | None

    # Calidad
    estado_validacion: EstadoValidacionContacto
    posible_duplicado: bool
    telefono_validado: bool
    email_validado: bool
    datos_completos_pct: Decimal | None
    observaciones_calidad: str | None

    # Sistema
    activo: bool
    creado_en: datetime
    actualizado_en: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# LECTURA ANALÍTICA
# SIN PII
# ============================================================

class ContactoReadAnalitico(BaseModel):
    id: UUID
    cliente_id: UUID | None

    # Demografía
    fecha_nacimiento: date | None
    edad_informada: int | None
    sexo: str | None
    genero: str | None
    estado_civil: str | None
    nacionalidad: str | None

    # Educación
    nivel_educativo: str | None
    estudiante: bool | None

    # Ocupación
    ocupacion: str | None
    profesion: str | None
    situacion_laboral: str | None
    sector_laboral: str | None

    # Socioeconómico
    nivel_socioeconomico: str | None
    ingreso_rango: str | None

    # Hogar
    cantidad_integrantes_hogar: int | None
    cantidad_hijos: int | None
    tipo_vivienda: str | None

    # Territorio analítico
    pais: str | None
    provincia: str | None
    departamento: str | None
    localidad: str | None
    barrio: str | None
    zona: str | None

    # Características operativas
    habilitado_panel: bool
    consentimiento_contacto: bool
    origen: OrigenContacto
    estado_validacion: EstadoValidacionContacto
    posible_duplicado: bool
    activo: bool

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# RESUMEN
# Para listados livianos de administración
# ============================================================

class ContactoResumen(BaseModel):
    id: UUID
    cliente_id: UUID | None

    nombres: str | None
    apellido: str | None

    telefono: str | None
    email: str | None

    localidad: str | None
    provincia: str | None

    origen: OrigenContacto
    habilitado_panel: bool
    consentimiento_contacto: bool
    estado_validacion: EstadoValidacionContacto
    posible_duplicado: bool
    activo: bool

    model_config = ConfigDict(from_attributes=True)