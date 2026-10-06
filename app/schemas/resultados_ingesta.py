# app/schemas/resultados_ingesta.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ResultadoIngestaInfo(BaseModel):
    id: UUID
    contexto_id: UUID
    metodo: str
    estado: str
    archivo_nombre: str | None = None
    fecha_captura: datetime
    parser: str | None = None
    parser_version: str | None = None
    cantidad_registros_declarados: int


class ResultadoIngestaResumen(BaseModel):
    total_contenidos: int
    publicaciones: int
    comentarios: int
    respuestas: int
    mensajes: int
    otros: int
    actores_unicos: int


class ResultadoIngestaCobertura(BaseModel):
    con_interaccion_visible: int
    sin_interaccion_visible: int
    editados: int
    truncados: int
    no_truncados: int


class ResultadoIngestaCalidad(BaseModel):
    con_texto: int
    con_autor: int
    con_actor: int
    con_fecha_visible: int
    con_fecha_normalizada: int

    confianza_alta: int
    confianza_media: int
    confianza_baja: int
    confianza_no_determinada: int

    porcentaje_confianza_alta: float
    porcentaje_texto_recuperado: float
    porcentaje_autor_identificado: float


class ResultadoIngestaTipoContenido(BaseModel):
    tipo: str
    cantidad: int

class ResultadoIngestaActividadActor(BaseModel):
    actor_fuente_id: UUID
    autor: str
    intervenciones: int

class ResultadoIngestaDistribucionActividad(BaseModel):
    intervenciones: int
    cantidad_actores: int

class ResultadoIngestaInteracciones(BaseModel):
    registros_con_dato_visible: int
    registros_numericos: int
    registros_ambiguos: int
    total_visible_normalizado: int

class ResultadosIngestaRead(BaseModel):
    ingesta: ResultadoIngestaInfo
    resumen: ResultadoIngestaResumen
    cobertura: ResultadoIngestaCobertura
    calidad: ResultadoIngestaCalidad
    distribucion_tipos: list[ResultadoIngestaTipoContenido]
    actividad_actores: list[ResultadoIngestaActividadActor]
    distribucion_actividad_actores: list[
        ResultadoIngestaDistribucionActividad
    ]
    interacciones: ResultadoIngestaInteracciones