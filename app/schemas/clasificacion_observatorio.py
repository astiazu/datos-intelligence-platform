from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


ValoracionDirigida = Literal[
    "POSITIVO",
    "NEGATIVO",
    "NEUTRO",
    "MIXTO",
    "INDETERMINABLE",
]

TonoGeneral = Literal[
    "POSITIVO",
    "NEGATIVO",
    "NEUTRO",
    "MIXTO",
    "INDETERMINABLE",
]


class ValoracionPorDestinatario(BaseModel):
    destinatario: str = Field(min_length=1)
    valoracion: ValoracionDirigida
    fundamento: str = Field(min_length=1)

    @model_validator(mode="after")
    def validar_textos(self):
        if not self.destinatario.strip():
            raise ValueError(
                "El destinatario no puede estar vacío."
            )

        if not self.fundamento.strip():
            raise ValueError(
                "La valoración debe tener un fundamento."
            )

        return self


class ClasificacionEvidenciaObservatorio(BaseModel):
    contenido_id: UUID

    valoracion_dirigida: ValoracionDirigida
    destinatario: str | None = None
    fundamento_valoracion: str

    valoraciones_por_destinatario: list[
        ValoracionPorDestinatario
    ] = Field(default_factory=list)


    tono_general: TonoGeneral
    fundamento_tono: str

    recursos_expresivos: list[
        Literal[
            "IRONIA",
            "SARCASMO",
            "HUMOR",
            "BURLA",
            "CINISMO",
            "NINGUNO_IDENTIFICABLE",
        ]
    ] = Field(default_factory=list)

    posturas_comunicativas: list[
        Literal[
            "CRITICA",
            "ELOGIO",
            "RECLAMO",
            "APOYO_EXPLICITO",
            "RECHAZO_EXPLICITO",
            "PREGUNTA",
            "DESCRIPCION",
            "OTRA",
        ]
    ] = Field(default_factory=list)

    fundamento_interpretativo: str | None = None
    
    @model_validator(mode="after")
    def validar_recursos_expresivos(self):
        recursos = self.recursos_expresivos

        if len(recursos) != len(set(recursos)):
            raise ValueError("Hay recursos expresivos duplicados.")

        if (
            "NINGUNO_IDENTIFICABLE" in recursos
            and len(recursos) > 1
        ):
            raise ValueError(
                "NINGUNO_IDENTIFICABLE no puede combinarse "
                "con otros recursos expresivos."
            )

        recursos_detectados = [
            recurso
            for recurso in recursos
            if recurso != "NINGUNO_IDENTIFICABLE"
        ]

        if recursos_detectados and not (
            self.fundamento_interpretativo
            and self.fundamento_interpretativo.strip()
        ):
            raise ValueError(
                "Los recursos expresivos detectados requieren "
                "un fundamento interpretativo."
            )
        
        posturas = self.posturas_comunicativas

        if len(posturas) != len(set(posturas)):
            raise ValueError(
                "Hay posturas comunicativas duplicadas."
            )
        return self


class ClasificacionObservatorio(BaseModel):
    clasificaciones: list[ClasificacionEvidenciaObservatorio]

    @model_validator(mode="after")
    def validar_identificadores_unicos(self):
        ids = [item.contenido_id for item in self.clasificaciones]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "Existen clasificaciones duplicadas para un mismo contenido_id."
            )

        return self


def validar_cobertura_clasificacion(
    resultado: ClasificacionObservatorio,
    ids_esperados: set[UUID],
) -> None:
    ids_recibidos = {
        item.contenido_id
        for item in resultado.clasificaciones
    }

    desconocidos = ids_recibidos - ids_esperados
    faltantes = ids_esperados - ids_recibidos

    if desconocidos or faltantes:
        raise ValueError(
            "La clasificación individual no coincide con las evidencias "
            f"enviadas. Desconocidos: {len(desconocidos)}; "
            f"faltantes: {len(faltantes)}."
        )