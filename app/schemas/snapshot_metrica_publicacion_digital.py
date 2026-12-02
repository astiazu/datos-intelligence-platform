from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


EstadoIndicador = Literal[
    "OBSERVADO", "AUSENTE", "HEREDADO", "RECUPERACION_FALLIDA"
]


class ReferenciaIndicadorHeredado(BaseModel):
    snapshot_id: UUID
    indicador: str = Field(min_length=1)


class IndicadorMetrica(BaseModel):
    valor: int | float | None = Field(default=None, allow_inf_nan=False)
    estado: EstadoIndicador
    fuente: str | None = None
    fecha_observada: datetime | None = None
    fecha_recuperada: datetime | None = None
    procedencia: dict | None = None
    heredado_de: ReferenciaIndicadorHeredado | None = None
    heredado_de_inmediato: ReferenciaIndicadorHeredado | None = None

    @model_validator(mode="after")
    def validar_estado_valor(self):
        if self.estado == "OBSERVADO" and self.valor is None:
            raise ValueError("Un indicador OBSERVADO requiere valor, incluido cero.")
        if self.estado == "HEREDADO" and self.heredado_de is None:
            raise ValueError("Un indicador HEREDADO requiere heredado_de.")
        if self.estado != "HEREDADO" and self.heredado_de is not None:
            raise ValueError("heredado_de solo se admite para estado HEREDADO.")
        if self.estado != "HEREDADO" and self.heredado_de_inmediato is not None:
            raise ValueError("heredado_de_inmediato solo se admite para estado HEREDADO.")
        if self.estado in {"AUSENTE", "RECUPERACION_FALLIDA"} and self.valor is not None:
            raise ValueError("Un indicador ausente o fallido no puede tener valor.")
        return self


class SnapshotMetricaCreate(BaseModel):
    identidad_lectura: str = Field(min_length=1, max_length=1000)
    indicadores: dict[str, IndicadorMetrica] = Field(min_length=1)
    fecha_observada: datetime | None = None
    fecha_recuperada: datetime | None = None
    fuente: str | None = Field(default=None, max_length=255)
    procedencia: dict | None = None
    referencias_documentales: list[dict] | None = None

    @model_validator(mode="after")
    def validar_fechas(self):
        for fecha in (self.fecha_observada, self.fecha_recuperada):
            if fecha is not None and fecha.tzinfo is None:
                raise ValueError("Las fechas deben incluir zona horaria.")
        return self


class SnapshotMetricaRead(BaseModel):
    id: UUID
    observacion_digital_id: UUID
    publicacion_id: UUID
    adquisicion_id: UUID
    identidad_lectura: str
    huella_contenido: str
    indicadores: dict[str, IndicadorMetrica]
    fecha_observada: datetime | None
    fecha_recuperada: datetime | None
    registrada_en: datetime
    fuente: str | None
    procedencia: dict | None
    referencias_documentales: list[dict] | None

    model_config = ConfigDict(from_attributes=True)


class SnapshotMetricaRegistro(BaseModel):
    snapshot: SnapshotMetricaRead
    registrado_ahora: bool
