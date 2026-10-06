# app\services\resultado_semantico_service.py

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.resultado_semantico import ResultadoSemantico


class ResultadoSemanticoService:
    @staticmethod
    def guardar(
        db: Session,
        *,
        ingesta_id: UUID,
        contrato_version: str,
        backend_nombre: str,
        backend_version: str | None = None,
        modelo: str | None = None,
        estado: str = "ANALIZADO",
        total_contenidos: int = 0,
        total_lotes: int = 0,
        metodo_consolidacion: str | None = None,
        resultado: dict[str, Any] | None = None,
        metadata_analisis: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> ResultadoSemantico:
        registro = ResultadoSemantico(
            ingesta_id=ingesta_id,
            contrato_version=contrato_version,
            backend_nombre=backend_nombre,
            backend_version=backend_version,
            modelo=modelo,
            estado=estado,
            total_contenidos=total_contenidos,
            total_lotes=total_lotes,
            metodo_consolidacion=metodo_consolidacion,
            resultado=resultado,
            metadata_analisis=metadata_analisis,
            error=error,
        )

        db.add(registro)
        db.commit()
        db.refresh(registro)

        return registro

    @staticmethod
    def obtener_ultimo(
        db: Session,
        ingesta_id: UUID,
    ) -> ResultadoSemantico | None:
        stmt = (
            select(ResultadoSemantico)
            .where(ResultadoSemantico.ingesta_id == ingesta_id)
            .order_by(ResultadoSemantico.creado_en.desc())
            .limit(1)
        )

        return db.scalar(stmt)