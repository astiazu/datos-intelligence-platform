# app/services/presentacion_contextual_service.py

from __future__ import annotations

import hashlib
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.presentacion_contextual import PresentacionContextual


class PresentacionContextualService:
    """
    Persistencia y reanudación de una presentación contextual.

    La identidad metodológica de una ejecución depende de:
    - Escucha
    - Ingesta
    - ResultadoSemantico base
    - Marco de análisis
    - versión del contrato contextual
    """

    @staticmethod
    def calcular_marco_hash(marco_analisis: str) -> str:
        marco_normalizado = marco_analisis.strip()

        return hashlib.sha256(
            marco_normalizado.encode("utf-8")
        ).hexdigest()

    def obtener_reutilizable(
        self,
        db: Session,
        *,
        escucha_id: UUID,
        ingesta_id: UUID,
        resultado_semantico_id: UUID,
        marco_hash: str,
        contrato_version: str,
    ) -> PresentacionContextual | None:

        return (
            db.query(PresentacionContextual)
            .filter(
                PresentacionContextual.escucha_id == escucha_id,
                PresentacionContextual.ingesta_id == ingesta_id,
                PresentacionContextual.resultado_semantico_id
                == resultado_semantico_id,
                PresentacionContextual.marco_hash == marco_hash,
                PresentacionContextual.contrato_version
                == contrato_version,
                PresentacionContextual.estado.in_(
                    [
                        "PENDIENTE",
                        "PROCESANDO",
                        "PARCIAL",
                        "COMPLETA",
                    ]
                ),
            )
            .order_by(
                PresentacionContextual.actualizado_en.desc()
            )
            .first()
        )

    def crear(
        self,
        db: Session,
        *,
        escucha_id: UUID,
        ingesta_id: UUID,
        resultado_semantico_id: UUID,
        marco_analisis: str,
        contrato_version: str,
        total_evidencias: int,
        backend_nombre: str | None,
        backend_version: str | None,
        modelo: str | None,
    ) -> PresentacionContextual:

        marco_hash = self.calcular_marco_hash(
            marco_analisis
        )

        registro = PresentacionContextual(
            escucha_id=escucha_id,
            ingesta_id=ingesta_id,
            resultado_semantico_id=resultado_semantico_id,
            contrato_version=contrato_version,
            marco_hash=marco_hash,
            marco_snapshot=marco_analisis,
            estado="PENDIENTE",
            total_evidencias=total_evidencias,
            total_procesadas=0,
            contexto_interpretado=None,
            clasificaciones={},
            metadata_presentacion={},
            backend_nombre=backend_nombre,
            backend_version=backend_version,
            modelo=modelo,
            error=None,
        )

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    def guardar_contexto_interpretado(
        self,
        db: Session,
        registro: PresentacionContextual,
        contexto_interpretado: dict[str, Any],
    ) -> PresentacionContextual:

        registro.contexto_interpretado = (
            contexto_interpretado
        )
        registro.estado = "PROCESANDO"
        registro.error = None

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    def guardar_clasificaciones(
        self,
        db: Session,
        registro: PresentacionContextual,
        clasificaciones_lote: list[dict[str, Any]],
    ) -> PresentacionContextual:

        acumuladas = dict(
            registro.clasificaciones or {}
        )

        for item in clasificaciones_lote:
            if not isinstance(item, dict):
                continue

            contenido_id = str(
                item.get("contenido_id") or ""
            ).strip()

            if not contenido_id:
                continue

            acumuladas[contenido_id] = {
                "contenido_id": contenido_id,
                "estado": item.get("estado"),
                "categoria": item.get("categoria"),
            }

        registro.clasificaciones = acumuladas
        registro.total_procesadas = len(acumuladas)
        registro.estado = "PROCESANDO"
        registro.error = None

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    def marcar_parcial(
        self,
        db: Session,
        registro: PresentacionContextual,
        error: str,
    ) -> PresentacionContextual:

        registro.estado = "PARCIAL"
        registro.error = error

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    def marcar_fallida(
        self,
        db: Session,
        registro: PresentacionContextual,
        error: str,
    ) -> PresentacionContextual:

        registro.estado = "FALLIDA"
        registro.error = error

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    def marcar_completa(
        self,
        db: Session,
        registro: PresentacionContextual,
        *,
        metadata_presentacion: dict[str, Any] | None = None,
    ) -> PresentacionContextual:

        registro.estado = "COMPLETA"
        registro.total_procesadas = len(
            registro.clasificaciones or {}
        )
        registro.error = None

        if metadata_presentacion is not None:
            registro.metadata_presentacion = (
                metadata_presentacion
            )

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro