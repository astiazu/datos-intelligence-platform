
# app/services/investigacion_contexto_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.investigacion_contexto import InvestigacionContexto
from app.repositories.contexto_fuente_repository import (
    ContextoFuenteRepository,
)
from app.repositories.investigacion_contexto_repository import (
    InvestigacionContextoRepository,
)
from app.repositories.investigacion_repository import (
    InvestigacionRepository,
)
from app.repositories.proyecto_repository import ProyectoRepository
from app.repositories.fuente_repository import FuenteRepository
from app.schemas.investigacion_contexto import (
    InvestigacionContextoCreate,
    InvestigacionContextoUpdate,
)


class InvestigacionContextoService:

    def __init__(self):
        self.repository = InvestigacionContextoRepository()
        self.investigacion_repository = InvestigacionRepository()
        self.contexto_repository = ContextoFuenteRepository()
        self.proyecto_repository = ProyectoRepository()
        self.fuente_repository = FuenteRepository()

    # =========================================================
    # VALIDACIONES INTERNAS
    # =========================================================

    def _validar_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ):
        investigacion = self.investigacion_repository.obtener_por_id(
            db,
            investigacion_id,
        )

        if investigacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigación no encontrada",
            )

        return investigacion

    def _validar_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ):
        contexto = self.contexto_repository.obtener_por_id(
            db,
            contexto_id,
        )

        if contexto is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        return contexto

    def _validar_mismo_cliente(
        self,
        db: Session,
        investigacion,
        contexto,
    ) -> None:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            investigacion.proyecto_id,
        )

        if proyecto is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto de la investigación no encontrado",
            )

        fuente = self.fuente_repository.obtener_por_id(
            db,
            contexto.fuente_id,
        )

        if fuente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente del contexto no encontrada",
            )

        if proyecto.cliente_id != fuente.cliente_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No se puede vincular un contexto "
                    "de otro cliente a la investigación"
                ),
            )

    # =========================================================
    # LISTADOS
    # =========================================================

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[InvestigacionContexto]:

        self._validar_investigacion(
            db,
            investigacion_id,
        )

        return self.repository.listar_por_investigacion(
            db,
            investigacion_id,
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[InvestigacionContexto]:

        self._validar_contexto(
            db,
            contexto_id,
        )

        return self.repository.listar_por_contexto(
            db,
            contexto_id,
        )

    # =========================================================
    # OBTENER
    # =========================================================

    def obtener(
        self,
        db: Session,
        investigacion_id: UUID,
        contexto_id: UUID,
    ) -> InvestigacionContexto:

        relacion = self.repository.obtener(
            db,
            investigacion_id,
            contexto_id,
        )

        if relacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vínculo investigación-contexto no encontrado",
            )

        return relacion

    # =========================================================
    # CREAR
    # =========================================================

    def crear(
        self,
        db: Session,
        data: InvestigacionContextoCreate,
    ) -> InvestigacionContexto:

        investigacion = self._validar_investigacion(
            db,
            data.investigacion_id,
        )

        contexto = self._validar_contexto(
            db,
            data.contexto_id,
        )

        self._validar_mismo_cliente(
            db,
            investigacion,
            contexto,
        )

        existente = self.repository.obtener(
            db,
            data.investigacion_id,
            data.contexto_id,
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto ya está vinculado "
                    "a esta investigación"
                ),
            )

        relacion = InvestigacionContexto(
            investigacion_id=data.investigacion_id,
            contexto_id=data.contexto_id,
            rol=data.rol,
            notas=data.notas,
        )

        return self.repository.crear(
            db,
            relacion,
        )

    # =========================================================
    # ACTUALIZAR
    # =========================================================

    def actualizar(
        self,
        db: Session,
        investigacion_id: UUID,
        contexto_id: UUID,
        data: InvestigacionContextoUpdate,
    ) -> InvestigacionContexto:

        relacion = self.obtener(
            db,
            investigacion_id,
            contexto_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if not cambios:
            return relacion

        for campo, valor in cambios.items():
            setattr(
                relacion,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            relacion,
        )

    # =========================================================
    # DESVINCULAR
    # =========================================================

    def desvincular(
        self,
        db: Session,
        investigacion_id: UUID,
        contexto_id: UUID,
    ) -> None:

        relacion = self.obtener(
            db,
            investigacion_id,
            contexto_id,
        )

        self.repository.eliminar(
            db,
            relacion,
        )
