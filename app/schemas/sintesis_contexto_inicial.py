# app\schemas\sintesis_contexto_inicial.py

from __future__ import annotations

from pydantic import BaseModel, Field


class DimensionContextoInicial(BaseModel):
    nombre: str = Field(
        min_length=1,
        description=(
            "Dimensión analítica relevante según el marco del Proyecto."
        ),
    )

    estado_conocimiento: str = Field(
        min_length=1,
        description=(
            "Qué permite sostener actualmente la evidencia documental "
            "sobre esta dimensión."
        ),
    )

    evidencias: list[str] = Field(
        default_factory=list,
        description=(
            "Referencias breves a hallazgos o atribuciones del corpus "
            "que sustentan el estado de conocimiento."
        ),
    )

    limites: list[str] = Field(
        default_factory=list,
        description=(
            "Aspectos de esta dimensión que la evidencia disponible "
            "no permite afirmar o resolver."
        ),
    )


class SintesisContextoInicialResultado(BaseModel):
    sintesis: str = Field(
        min_length=1,
        description=(
            "Síntesis narrativa del estado inicial de conocimiento, "
            "organizada según el marco de análisis del Proyecto."
        ),
    )

    dimensiones: list[DimensionContextoInicial] = Field(
        default_factory=list,
        description=(
            "Dimensiones analíticas relevantes para el marco del Proyecto, "
            "con conocimiento documentado, evidencias y límites."
        ),
    )

    tensiones_contradicciones: list[str] = Field(
        default_factory=list,
        description=(
            "Tensiones, diferencias o contradicciones efectivamente "
            "documentadas entre fuentes, declaraciones o hallazgos."
        ),
    )

    vacios: list[str] = Field(
        default_factory=list,
        description=(
            "Preguntas o aspectos relevantes del marco de análisis o "
            "del plan de investigación que el conocimiento persistido "
            "todavía no permite responder."
        ),
    )

    advertencias: list[str] = Field(
        default_factory=list,
        description=(
            "Limitaciones documentales, de cobertura, atribución o "
            "interpretación que deben acompañar la lectura."
        ),
    )