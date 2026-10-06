# .\app\services\escucha_contexto_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.escucha_contexto import EscuchaContexto
from app.repositories.escucha_contexto_repository import (
    EscuchaContextoRepository,
)
from app.repositories.escucha_repository import (
    EscuchaRepository,
)
from app.repositories.contexto_fuente_repository import (
    ContextoFuenteRepository,
)
from app.repositories.fuente_repository import (
    FuenteRepository,
)
from app.schemas.escucha_contexto import (
    EscuchaContextoCreate,
    EscuchaContextoUpdate,
)


class EscuchaContextoService:

    def __init__(self):
        self.repository = EscuchaContextoRepository()
        self.escucha_repository = EscuchaRepository()
        self.contexto_repository = ContextoFuenteRepository()
        self.fuente_repository = FuenteRepository()

    # =========================================================
    # VALIDACIONES INTERNAS
    # =========================================================

    def _validar_escucha(
        self,
        db: Session,
        escucha_id: UUID,
    ):
        escucha = self.escucha_repository.obtener_por_id(
            db,
            escucha_id,
        )

        if escucha is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Escucha no encontrada",
            )

        return escucha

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
        escucha,
        contexto,
    ) -> None:
        fuente = self.fuente_repository.obtener_por_id(
            db,
            contexto.fuente_id,
        )

        if fuente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente del contexto no encontrada",
            )

        if escucha.cliente_id != fuente.cliente_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No se puede vincular un contexto "
                    "de otro cliente a la escucha"
                ),
            )

    # =========================================================
    # LISTADOS
    # =========================================================

    def listar_por_escucha(
        self,
        db: Session,
        escucha_id: UUID,
    ) -> list[EscuchaContexto]:

        self._validar_escucha(
            db,
            escucha_id,
        )

        return self.repository.listar_por_escucha(
            db,
            escucha_id,
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[EscuchaContexto]:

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
        escucha_id: UUID,
        contexto_id: UUID,
    ) -> EscuchaContexto:

        relacion = self.repository.obtener(
            db,
            escucha_id,
            contexto_id,
        )

        if relacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vínculo escucha-contexto no encontrado",
            )

        return relacion

    # =========================================================
    # CREAR
    # =========================================================

    def crear(
        self,
        db: Session,
        data: EscuchaContextoCreate,
    ) -> EscuchaContexto:

        escucha = self._validar_escucha(
            db,
            data.escucha_id,
        )

        contexto = self._validar_contexto(
            db,
            data.contexto_id,
        )

        self._validar_mismo_cliente(
            db,
            escucha,
            contexto,
        )

        existente = self.repository.obtener(
            db,
            data.escucha_id,
            data.contexto_id,
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contexto ya está vinculado "
                    "a esta escucha"
                ),
            )

        relacion = EscuchaContexto(
            escucha_id=data.escucha_id,
            contexto_id=data.contexto_id,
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
        escucha_id: UUID,
        contexto_id: UUID,
        data: EscuchaContextoUpdate,
    ) -> EscuchaContexto:

        relacion = self.obtener(
            db,
            escucha_id,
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
        escucha_id: UUID,
        contexto_id: UUID,
    ) -> None:

        relacion = self.obtener(
            db,
            escucha_id,
            contexto_id,
        )

        self.repository.eliminar(
            db,
            relacion,
        )