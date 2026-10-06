# app\services\corpus_contexto_service.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.contenido import Contenido
from app.models.contexto_fuente import ContextoFuente
from app.models.fuente import Fuente
from app.models.ingesta import Ingesta
from app.schemas.documento_analisis_contexto import DocumentoAnalisisContexto


class CorpusContextoService:
    """
    Construye el corpus documental controlado que puede recibir
    el Investigador de Contexto.

    No interpreta evidencia.
    No decide verdad.
    No genera hallazgos.
    No modifica evidencia persistida.
    """

    def construir(
        self,
        db: Session,
        contexto_inicial_id: UUID,
        plan_id: UUID,
    ) -> list[DocumentoAnalisisContexto]:

        filas = (
            db.query(
                Contenido,
                Ingesta,
                ContextoFuente,
                Fuente,
            )
            .join(
                Ingesta,
                Contenido.ingesta_id == Ingesta.id,
            )
            .join(
                ContextoFuente,
                Contenido.contexto_id == ContextoFuente.id,
            )
            .join(
                Fuente,
                ContextoFuente.fuente_id == Fuente.id,
            )
            .filter(
                Ingesta.metadata_ingesta[
                    "origen"
                ].astext == "contexto_inicial_proyecto",
                Ingesta.metadata_ingesta[
                    "contexto_inicial_id"
                ].astext == str(contexto_inicial_id),
                Ingesta.metadata_ingesta[
                    "plan_id"
                ].astext == str(plan_id),
            )
            .order_by(Ingesta.creado_en)
            .all()
        )

        documentos: list[DocumentoAnalisisContexto] = []

        for contenido, ingesta, contexto, fuente in filas:
            texto = (contenido.texto_original or "").strip()

            if not texto:
                continue

            metadata = ingesta.metadata_ingesta or {}

            documentos.append(
                DocumentoAnalisisContexto(
                    contenido_id=contenido.id,
                    ingesta_id=ingesta.id,
                    contexto_fuente_id=contexto.id,
                    fuente_id=fuente.id,
                    fuente=fuente.nombre,
                    url=contexto.url_origen,
                    titulo=contexto.titulo,
                    texto=texto,
                    fecha_origen=contenido.fecha_origen,
                    autor=contenido.autor_visible_original,
                    consulta=metadata.get("consulta"),
                    eje=metadata.get("eje"),
                    pregunta=metadata.get("pregunta"),
                )
            )

        return documentos