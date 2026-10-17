# app\services\sugerir_identidad_digital_service.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.contexto_inicial_proyecto import (
    ContextoInicialProyecto,
)
from app.models.identificador_observacion_digital import (
    IdentificadorObservacionDigital,
)
from app.models.observacion_digital_proyecto import (
    ObservacionDigitalProyecto,
)


class SugerirIdentidadDigitalService:
    """
    Construye candidatos determinísticos de identidad digital
    a partir de conocimiento explícito ya persistido por DATOS.

    Una sugerencia es una hipótesis de búsqueda.
    No constituye una identidad verificada.

    Este servicio:
    - no utiliza IA;
    - no realiza búsquedas web;
    - no persiste identificadores;
    - no modifica ejecuciones ni snapshots históricos.
    """

    def sugerir(
        self,
        db: Session,
        observacion_id: UUID,
    ) -> list[dict]:
        observacion = (
            db.query(ObservacionDigitalProyecto)
            .filter(
                ObservacionDigitalProyecto.id
                == observacion_id
            )
            .first()
        )

        if observacion is None:
            raise ValueError(
                "No existe la observación digital."
            )

        contexto = (
            db.query(ContextoInicialProyecto)
            .filter(
                ContextoInicialProyecto.proyecto_id
                == observacion.proyecto_id
            )
            .order_by(
                ContextoInicialProyecto.creado_en.desc()
            )
            .first()
        )

        if contexto is None:
            return []

        existentes = (
            db.query(IdentificadorObservacionDigital)
            .filter(
                IdentificadorObservacionDigital.observacion_digital_id
                == observacion_id
            )
            .all()
        )

        claves_existentes = {
            (
                identificador.tipo.strip().upper(),
                identificador.valor.strip().casefold(),
            )
            for identificador in existentes
        }

        candidatos: list[dict] = []

        objeto_analisis = (
            contexto.objeto_analisis.strip()
            if contexto.objeto_analisis
            else ""
        )

        if objeto_analisis:
            clave = (
                "NOMBRE",
                objeto_analisis.casefold(),
            )

            if clave not in claves_existentes:
                candidatos.append(
                    {
                        "tipo": "NOMBRE",
                        "valor": objeto_analisis,
                        "plataforma": None,
                        "origen": "CONTEXTO_INICIAL",
                        "motivo": (
                            "Objeto de análisis explícitamente "
                            "definido en el Contexto Inicial."
                        ),
                    }
                )

        return candidatos
