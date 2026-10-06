# app/services/interpretacion_contextual_service.py
from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.contexto_fuente_repository import ContextoFuenteRepository
from app.repositories.ingesta_repository import IngestaRepository
from app.repositories.contenido_repository import ContenidoRepository
from app.schemas.entrada_semantica import (
    EntradaSemantica,
    ContenidoSemantico,
    ContextoAnalisisSemantico,
)
from app.schemas.resultado_semantico import (
    ResultadoSemanticoV1,
    IdentidadAnalisisSemantico,
)

class InterpretacionContextualService:
    """
    Orquesta interpretaciones derivadas sobre evidencia de Escucha.

    Principios:
    - No modifica Contenido.
    - No modifica ContextoFuente.
    - No persiste resultados en esta primera versión.
    - Toda interpretación debe conservar trazabilidad hacia Contenido.id.
    - Una interpretación contextual no convierte evidencia espontánea
      en una medición poblacional.
    """

    def __init__(self):
        self.contexto_repository = ContextoFuenteRepository()
        self.ingesta_repository = IngestaRepository()
        self.contenido_repository = ContenidoRepository()

    def preparar_corpus(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> dict[str, Any]:

        ingesta = self.ingesta_repository.obtener_por_id(
            db,
            ingesta_id,
        )

        if not ingesta:
            raise ValueError("Ingesta no encontrada")

        contexto = self.contexto_repository.obtener_por_id(
            db,
            ingesta.contexto_id,
        )

        if not contexto:
            raise ValueError("Contexto de fuente no encontrado")

        contenidos = self.contenido_repository.listar_por_ingesta(
            db,
            ingesta_id,
        )

        return {
            "contexto": contexto,
            "ingesta": ingesta,
            "contenidos": contenidos,
        }

    def preparar_serie_temporal(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> dict[str, Any]:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise ValueError("Contexto de fuente no encontrado")

        ingestas = self.ingesta_repository.listar_por_contexto(
            db,
            contexto_id,
        )

        # El repositorio devuelve las capturas más recientes primero.
        # La serie analítica necesita orden cronológico t1...tn.
        ingestas = sorted(
            ingestas,
            key=lambda ingesta: ingesta.fecha_captura,
        )

        capturas = []

        for posicion, ingesta in enumerate(
            ingestas,
            start=1,
        ):
            contenidos = self.contenido_repository.listar_por_ingesta(
                db,
                ingesta.id,
            )

            capturas.append(
                {
                    "posicion_temporal": posicion,
                    "etiqueta_temporal": f"t{posicion}",
                    "ingesta": ingesta,
                    "contenidos": contenidos,
                }
            )

        return {
            "contexto": contexto,
            "cantidad_capturas": len(capturas),
            "capturas": capturas,
        }

    def analizar_ingesta(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> ResultadoSemanticoV1:
        """
        Prepara una Ingesta para su análisis semántico.

        Esta versión:
        - construye el corpus analizable;
        - conserva identidad y trazabilidad;
        - no realiza todavía inferencia semántica;
        - no persiste resultados.
        """

        corpus = self.preparar_corpus(
            db,
            ingesta_id,
        )

        contexto = corpus["contexto"]
        ingesta = corpus["ingesta"]
        contenidos = corpus["contenidos"]

        contenidos_analizables = [
            contenido
            for contenido in contenidos
            if contenido.texto_original
            and contenido.texto_original.strip()
        ]

        contenidos_omitidos = (
            len(contenidos)
            - len(contenidos_analizables)
        )

        advertencias: list[str] = []

        if contenidos_omitidos:
            advertencias.append(
                (
                    f"{contenidos_omitidos} contenido(s) "
                    "sin texto analizable."
                )
            )

        truncados = sum(
            1
            for contenido in contenidos_analizables
            if contenido.truncado
        )

        if truncados:
            advertencias.append(
                (
                    f"{truncados} contenido(s) analizable(s) "
                    "están marcados como truncados."
                )
            )

        identidad = IdentidadAnalisisSemantico(
            ingesta_id=ingesta.id,
            contexto_id=contexto.id,
            fecha_captura=ingesta.fecha_captura,
            motor="DATOS Semantic Engine",
            version_motor="0.1.0",
            version_contrato="1.0",
            contenidos_recibidos=len(contenidos),
            contenidos_analizados=len(
                contenidos_analizables
            ),
            contenidos_omitidos=contenidos_omitidos,
            estado="PREPARADO",
            advertencias=advertencias,
            configuracion={
                "modo": "PREPARACION_CORPUS",
                "persistencia": False,
                "inferencia_semantica": False,
            },
        )

        return ResultadoSemanticoV1(
            identidad_analisis=identidad,
        )

    def preparar_entrada_semantica(
        self,
        db: Session,
        ingesta_id: UUID,
        marco_analisis: str | None = None,
    ) -> EntradaSemantica:
        """
        Transforma la evidencia persistida de una Ingesta
        al contrato estable de entrada del motor semántico.

        El motor no recibe objetos SQLAlchemy.
        """

        corpus = self.preparar_corpus(
            db,
            ingesta_id,
        )

        contexto = corpus["contexto"]
        ingesta = corpus["ingesta"]
        contenidos = corpus["contenidos"]

        contenidos_semanticos: list[ContenidoSemantico] = []

        for contenido in contenidos:
            texto = contenido.texto_original

            if not texto or not texto.strip():
                continue

            tipo = getattr(
                contenido.tipo,
                "value",
                str(contenido.tipo),
            )

            confianza = getattr(
                contenido.confianza_extraccion,
                "value",
                None,
            )

            contenidos_semanticos.append(
                ContenidoSemantico(
                    contenido_id=contenido.id,
                    contenido_padre_id=contenido.contenido_padre_id,
                    actor_fuente_id=contenido.actor_fuente_id,
                    tipo=tipo,
                    texto=texto,
                    fecha_origen=contenido.fecha_origen,
                    interacciones=contenido.interacciones,
                    truncado=contenido.truncado,
                    confianza_extraccion=confianza,
                )
            )

        tipo_contexto = getattr(
            contexto.tipo,
            "value",
            str(contexto.tipo),
        )

        contexto_semantico = ContextoAnalisisSemantico(
            contexto_id=contexto.id,
            titulo=contexto.titulo,
            descripcion=contexto.descripcion,
            tipo_contexto=tipo_contexto,
            contenido_original=contexto.contenido_original,
            marco_analisis=marco_analisis,
            metadata=contexto.metadata_original,
        )

        return EntradaSemantica(
            ingesta_id=ingesta.id,
            fecha_captura=ingesta.fecha_captura,
            contexto=contexto_semantico,
            contenidos=contenidos_semanticos,
        ) 