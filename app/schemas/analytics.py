# app/schemas/analytics.py
from uuid import UUID
from typing import Literal
from pydantic import BaseModel


class AnalyticsCampoRead(BaseModel):
    investigacion_id: UUID

    total_participaciones: int

    pendientes: int
    contactadas: int
    iniciadas: int
    completadas: int
    rechazadas: int
    no_responde: int
    abandonadas: int
    inhabilitadas: int

    tasa_completitud: float
    tasa_contacto: float

class AnalyticsOpcionRead(BaseModel):
    opcion_id: UUID
    valor: str
    texto: str
    orden: int
    cantidad: int
    porcentaje: float


class AnalyticsPreguntaOpcionUnicaRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    total_respuestas: int
    distribucion: list[AnalyticsOpcionRead]

class AnalyticsPreguntaNumericaRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str

    total_respuestas: int

    promedio: float | None
    minimo: float | None
    maximo: float | None
    mediana: float | None

    valor_min_configurado: float | None
    valor_max_configurado: float | None

class AnalyticsRespuestaTextoRead(BaseModel):
    respuesta_id: UUID
    texto: str


class AnalyticsPreguntaAbiertaRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    total_respuestas: int
    respuestas: list[AnalyticsRespuestaTextoRead]

class AnalyticsSiNoDetalleRead(BaseModel):
    cantidad: int
    porcentaje: float


class AnalyticsPreguntaSiNoRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    total_respuestas: int
    si: AnalyticsSiNoDetalleRead
    no: AnalyticsSiNoDetalleRead

class AnalyticsOpcionMultipleRead(BaseModel):
    opcion_id: UUID
    valor: str
    texto: str
    orden: int
    cantidad: int
    porcentaje_respondentes: float
    porcentaje_selecciones: float


class AnalyticsPreguntaOpcionMultipleRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    total_respuestas: int
    total_selecciones: int
    opciones: list[AnalyticsOpcionMultipleRead]

class AnalyticsCruceOpcionRead(BaseModel):
    opcion_id: UUID
    valor: str
    texto: str
    cantidad: int
    porcentaje: float


class AnalyticsCruceSegmentoRead(BaseModel):
    segmento: str
    total_respuestas: int
    opciones: list[AnalyticsCruceOpcionRead]


class AnalyticsCruceOpcionUnicaRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    atributo: str
    solo_completadas: bool
    segmentos: list[AnalyticsCruceSegmentoRead]

class AnalyticsCruceNumericoSegmentoRead(BaseModel):
    segmento: str
    total_respuestas: int
    promedio: float
    mediana: float
    minimo: float
    maximo: float


class AnalyticsCruceNumericoRead(BaseModel):
    investigacion_id: UUID
    pregunta_id: UUID
    codigo: str
    texto: str
    tipo: str
    atributo: str
    solo_completadas: bool
    valor_min_configurado: float | None
    valor_max_configurado: float | None
    segmentos: list[AnalyticsCruceNumericoSegmentoRead]

class AnalyticsPrecisionMuestralRead(BaseModel):
    precision_disponible: bool
    modo: Literal[
        "DESACTIVADO",
        "UNIVERSO_DESCONOCIDO",
        "UNIVERSO_CONOCIDO",
    ]

    tamano_universo: int | None
    nivel_confianza: float | int | None

    proporcion_esperada: float | None
    proporcion_asumida: bool

    advertencias: list[str]

    margen_error_objetivo: float | None
    n_requerido_objetivo: int | None
    n_observado: int | None

    margen_error_estimado: float | None
    nivel_precision: str | None

    avance_requerimiento_estadistico_porcentaje: float | None

    cantidad_marco_contactos: int | None
    cantidad_elegibles: int | None

    muestra_objetivo_configurada: int | None
    avance_muestra_planificada_porcentaje: float | None

class AnalyticsDiagnosticoAlertaRead(BaseModel):
    codigo: str
    severidad: Literal[
        "INFO",
        "ADVERTENCIA",
        "CRITICA",
    ]
    mensaje: str


class AnalyticsDiagnosticoMetodologicoRead(BaseModel):
    precision: Literal[
        "NO_EVALUABLE",
        "MUY_BAJA",
        "BAJA",
        "ADECUADA",
        "ALTA",
        "MUY_ALTA",
    ]

    cobertura_marco: Literal[
        "NO_EVALUABLE",
        "SIN_COBERTURA",
        "INSUFICIENTE",
        "SUFICIENTE",
    ]

    factibilidad: Literal[
        "NO_EVALUABLE",
        "NO_FACTIBLE",
        "EN_RIESGO",
        "FACTIBLE",
    ]

    representatividad: Literal[
        "NO_DETERMINADA",
    ]

    tamano_universo: int | None
    cantidad_marco_contactos: int | None
    cantidad_elegibles: int | None

    n_requerido_objetivo: int | None
    muestra_objetivo_configurada: int | None
    n_observado: int | None

    cobertura_marco_porcentaje: float | None
    tasa_elegibilidad_porcentaje: float | None

    alertas: list[AnalyticsDiagnosticoAlertaRead]