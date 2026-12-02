import re
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AdquisicionObservacionDigitalCreate(BaseModel):
    origen: str = Field(min_length=1, max_length=60)
    fuente: str = Field(min_length=1, max_length=160)
    identidad_operacion: str | None = Field(default=None, min_length=1, max_length=1000)

    inventario_externo_id: str | None = Field(default=None, max_length=255)
    ejecucion_externa_id: str | None = Field(default=None, max_length=255)

    periodo_documental_desde: date | None = None
    periodo_documental_hasta: date | None = None
    fecha_adquisicion: datetime | None = None
    estado_origen: str | None = Field(default=None, max_length=80)

    referencia_documental: str | None = None
    hashes_documentales: dict[str, str] | None = None
    version_marco: str | None = Field(default=None, max_length=160)
    marco_snapshot: dict | None = None

    @model_validator(mode="after")
    def validar_identidad_y_periodo(self):
        tiene_inventario = self.inventario_externo_id is not None
        tiene_ejecucion = self.ejecucion_externa_id is not None
        if tiene_inventario != tiene_ejecucion:
            raise ValueError(
                "inventario_externo_id y ejecucion_externa_id deben enviarse juntos."
            )
        if tiene_inventario and self.identidad_operacion:
            raise ValueError(
                "Use la identidad externa o identidad_operacion, no ambas."
            )
        if not self.identidad_operacion and not (tiene_inventario and tiene_ejecucion):
            raise ValueError(
                "Se requiere identidad_operacion o la identidad externa completa."
            )
        if self.periodo_documental_desde and self.periodo_documental_hasta:
            if self.periodo_documental_desde > self.periodo_documental_hasta:
                raise ValueError("El inicio del período supera su final.")
        if self.fecha_adquisicion and self.fecha_adquisicion.tzinfo is None:
            raise ValueError("fecha_adquisicion debe incluir zona horaria.")
        return self

    @model_validator(mode="after")
    def validar_hashes(self):
        for nombre, digest in (self.hashes_documentales or {}).items():
            if not nombre.strip() or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                raise ValueError("Cada hash documental debe ser un SHA-256 hexadecimal.")
        return self


class AdquisicionObservacionDigitalRead(BaseModel):
    id: UUID
    observacion_digital_id: UUID
    origen: str
    fuente: str
    identidad_operacion: str
    inventario_externo_id: str | None
    ejecucion_externa_id: str | None
    periodo_documental_desde: date | None
    periodo_documental_hasta: date | None
    fecha_adquisicion: datetime | None
    registrada_en: datetime
    estado_origen: str | None
    estado_incorporacion: str
    referencia_documental: str | None
    hashes_documentales: dict | None
    version_marco: str | None
    marco_snapshot: dict | None

    model_config = ConfigDict(from_attributes=True)


class AdquisicionObservacionDigitalRegistro(BaseModel):
    adquisicion: AdquisicionObservacionDigitalRead
    registrada_ahora: bool
