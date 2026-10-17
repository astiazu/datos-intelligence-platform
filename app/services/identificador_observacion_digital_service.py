# app\services\identificador_observacion_digital_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.identificador_observacion_digital import (
    IdentificadorObservacionDigital,
)
from app.repositories.identificador_observacion_digital_repository import (
    IdentificadorObservacionDigitalRepository,
)
from app.repositories.observacion_digital_proyecto_repository import (
    ObservacionDigitalProyectoRepository,
)
from app.schemas.identificador_observacion_digital import (
    IdentificadorObservacionDigitalCreate,
    IdentificadorObservacionDigitalUpdate,
)


class IdentificadorObservacionDigitalService:

    def __init__(self):
        self.repository = IdentificadorObservacionDigitalRepository()
        self.observacion_repository = (
            ObservacionDigitalProyectoRepository()
        )

    def obtener_por_id(
        self,
        db: Session,
        identificador_id: UUID,
    ) -> IdentificadorObservacionDigital:

        identificador = self.repository.obtener_por_id(
            db,
            identificador_id,
        )

        if not identificador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Identificador de observación digital no encontrado",
            )

        return identificador

    def listar_por_observacion(
        self,
        db: Session,
        observacion_digital_id: UUID,
    ) -> list[IdentificadorObservacionDigital]:

        observacion = self.observacion_repository.obtener_por_id(
            db,
            observacion_digital_id,
        )

        if not observacion:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada",
            )

        return self.repository.listar_por_observacion(
            db,
            observacion_digital_id,
        )

    def crear(
        self,
        db: Session,
        data: IdentificadorObservacionDigitalCreate,
    ) -> IdentificadorObservacionDigital:

        observacion = self.observacion_repository.obtener_por_id(
            db,
            data.observacion_digital_id,
        )

        if not observacion:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada",
            )

        tipo = data.tipo.strip().upper()
        valor = data.valor.strip()

        if not valor:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El valor del identificador es obligatorio",
            )

        identificador = IdentificadorObservacionDigital(
            observacion_digital_id=data.observacion_digital_id,
            tipo=tipo,
            valor=valor,
            plataforma=(
                data.plataforma.strip().upper()
                if data.plataforma
                else None
            ),
            origen=data.origen.strip().upper(),
            confianza=data.confianza,
            verificado=data.verificado,
            activo=data.activo,
        )

        return self.repository.crear(
            db,
            identificador,
        )

    def actualizar(
        self,
        db: Session,
        identificador_id: UUID,
        data: IdentificadorObservacionDigitalUpdate,
    ) -> IdentificadorObservacionDigital:

        identificador = self.obtener_por_id(
            db,
            identificador_id,
        )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        if "tipo" in cambios and cambios["tipo"] is not None:
            cambios["tipo"] = cambios["tipo"].strip().upper()

        if "valor" in cambios and cambios["valor"] is not None:
            valor = cambios["valor"].strip()

            if not valor:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor del identificador es obligatorio",
                )

            cambios["valor"] = valor

        if (
            "plataforma" in cambios
            and cambios["plataforma"] is not None
        ):
            cambios["plataforma"] = (
                cambios["plataforma"].strip().upper()
            )

        if "origen" in cambios and cambios["origen"] is not None:
            cambios["origen"] = cambios["origen"].strip().upper()

        for campo, valor in cambios.items():
            setattr(
                identificador,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            identificador,
        )



