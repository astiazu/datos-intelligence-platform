# app\schemas\precision_muestral.py
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from app.models.investigacion import Investigacion

class ConfiguracionPrecisionMuestral(BaseModel):
    usar_precision_muestral: bool = True

    tamano_universo: int | None = Field(
        default=None,
        gt=0,
    )

    cantidad_marco_contactos: int | None = Field(
        default=None,
        ge=0,
    )

    cantidad_elegibles: int | None = Field(
        default=None,
        ge=0,
    )

    muestra_objetivo: int | None = Field(
        default=None,
        gt=0,
    )

    nivel_confianza: Literal[90, 95, 99] = 95

    proporcion_esperada: float | None = Field(
        default=None,
        gt=0,
        lt=1,
    )

    margen_error_objetivo: float | None = Field(
        default=None,
        gt=0,
        lt=100,
    )

    @model_validator(mode="after")
    def validar_coherencia(self):

        if (
            self.cantidad_marco_contactos is not None
            and self.cantidad_elegibles is not None
            and self.cantidad_elegibles
            > self.cantidad_marco_contactos
        ):
            raise ValueError(
                "La cantidad de contactos elegibles no puede "
                "superar el marco de contactos disponible."
            )

        if (
            self.muestra_objetivo is not None
            and self.cantidad_elegibles is not None
            and self.muestra_objetivo
            > self.cantidad_elegibles
        ):
            raise ValueError(
                "La muestra objetivo no puede superar la cantidad "
                "de contactos elegibles."
            )

        return self

    @classmethod
    def desde_investigacion(
        cls,
        investigacion: Investigacion,
    ) -> "ConfiguracionPrecisionMuestral":

        return cls(
            usar_precision_muestral=investigacion.usar_precision_muestral,
            tamano_universo=investigacion.universo_estimado,
            muestra_objetivo=investigacion.tamano_muestra_objetivo,
            nivel_confianza=(
                int(investigacion.nivel_confianza)
                if investigacion.nivel_confianza is not None
                else 95
            ),
            proporcion_esperada=(
                float(investigacion.supuesto_p)
                if investigacion.supuesto_p is not None
                else None
            ),
            margen_error_objetivo=(
                float(investigacion.margen_error_objetivo)
                if investigacion.margen_error_objetivo is not None
                else None
            ),
        )
