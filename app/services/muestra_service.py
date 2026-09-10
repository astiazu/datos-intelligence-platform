# app/services/muestra_service.py
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import (
    EstadoMuestra,
    EstadoUniverso,
)
from app.models.muestra import Muestra, MuestraMiembro
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.muestra_repository import MuestraRepository
from app.repositories.universo_repository import UniversoRepository
from app.schemas.muestra import MuestraCreate, MuestraUpdate


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MuestraService:
    def __init__(self) -> None:
        self.repo = MuestraRepository()
        self.universo_repo = UniversoRepository()
        self.investigacion_repo = InvestigacionRepository()

    # ---------------------------------------------------------
    # VALIDACIONES INTERNAS
    # ---------------------------------------------------------

    def _validar_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ):
        investigacion = self.investigacion_repo.obtener_por_id(
            db,
            investigacion_id,
        )

        if investigacion is None or not investigacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigación no encontrada.",
            )

        return investigacion

    def _obtener_universo(
        self,
        db: Session,
        universo_id: UUID,
    ):
        universo = self.universo_repo.obtener_por_id(
            db,
            universo_id,
        )

        if universo is None or not universo.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Universo no encontrado.",
            )

        return universo

    def _obtener_muestra(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> Muestra:
        muestra = self.repo.obtener_por_id(
            db,
            muestra_id,
        )

        if muestra is None or not muestra.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Muestra no encontrada.",
            )

        return muestra

    def _validar_editable(
        self,
        muestra: Muestra,
    ) -> None:
        if muestra.estado in (
            EstadoMuestra.CONGELADA,
            EstadoMuestra.CERRADA,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La muestra no puede modificarse en su estado actual."
                ),
            )

    # ---------------------------------------------------------
    # CONSULTAS
    # ---------------------------------------------------------

    def listar(
        self,
        db: Session,
    ) -> list[Muestra]:
        return self.repo.listar(db)

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[Muestra]:
        self._validar_investigacion(
            db,
            investigacion_id,
        )

        return self.repo.listar_por_investigacion(
            db,
            investigacion_id,
        )

    def obtener_por_id(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> Muestra:
        return self._obtener_muestra(
            db,
            muestra_id,
        )

    def listar_por_universo(
        self,
        db: Session,
        universo_id: UUID,
    ) -> list[Muestra]:
        self._obtener_universo(
            db,
            universo_id,
        )

        return self.repo.listar_por_universo(
            db,
            universo_id,
        )


    def listar_miembros(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> list[MuestraMiembro]:
        self._obtener_muestra(
            db,
            muestra_id,
        )

        return self.repo.listar_miembros(
            db,
            muestra_id,
        )
    # ---------------------------------------------------------
    # CREACIÓN
    # ---------------------------------------------------------

    def crear(
        self,
        db: Session,
        data: MuestraCreate,
    ) -> Muestra:
        self._validar_investigacion(
            db,
            data.investigacion_id,
        )

        universo = self._obtener_universo(
            db,
            data.universo_id,
        )

        if universo.investigacion_id != data.investigacion_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El universo seleccionado no pertenece "
                    "a la investigación indicada."
                ),
            )

        if universo.estado != EstadoUniverso.CONGELADO:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La muestra sólo puede crearse a partir "
                    "de un universo congelado."
                ),
            )

        if data.estado != EstadoMuestra.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Una muestra nueva debe crearse "
                    "en estado BORRADOR."
                ),
            )

        ultima_version = self.repo.obtener_ultima_version(
            db,
            data.investigacion_id,
        )

        nueva_version = (
            1
            if ultima_version is None
            else ultima_version + 1
        )

        muestra = Muestra(
            investigacion_id=data.investigacion_id,
            universo_id=data.universo_id,
            nombre=data.nombre,
            version=nueva_version,
            estado=EstadoMuestra.BORRADOR,
            metodo_seleccion=data.metodo_seleccion,
            tamano_objetivo=data.tamano_objetivo,
            parametros_seleccion=data.parametros_seleccion,
            cuotas_aplicadas=data.cuotas_aplicadas,
            semilla_aleatoria=data.semilla_aleatoria,
            margen_error_teorico=data.margen_error_teorico,
            nivel_confianza=data.nivel_confianza,
            observaciones=data.observaciones,
        )

        return self.repo.crear(
            db,
            muestra,
        )

    # ---------------------------------------------------------
    # ACTUALIZACIÓN
    # ---------------------------------------------------------

    def actualizar(
        self,
        db: Session,
        muestra_id: UUID,
        data: MuestraUpdate,
    ) -> Muestra:
        muestra = self._obtener_muestra(
            db,
            muestra_id,
        )

        self._validar_editable(muestra)

        cambios = data.model_dump(
            exclude_unset=True,
        )

        if "estado" in cambios:
            nuevo_estado = cambios.pop("estado")

            if nuevo_estado != EstadoMuestra.BORRADOR:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "El estado de la muestra no puede cambiarse "
                        "directamente."
                    ),
                )

        for campo, valor in cambios.items():
            setattr(
                muestra,
                campo,
                valor,
            )

        return self.repo.guardar(
            db,
            muestra,
        )
    # ---------------------------------------------------------
    # MIEMBROS DE LA MUESTRA
    # ---------------------------------------------------------

    def agregar_miembro(
        self,
        db: Session,
        muestra_id: UUID,
        contacto_id: UUID,
        estrato: str | None = None,
        cuota: str | None = None,
        orden_seleccion: int | None = None,
        probabilidad_seleccion=None,
        peso_diseno=None,
    ) -> MuestraMiembro:
        muestra = self._obtener_muestra(
            db,
            muestra_id,
        )

        self._validar_editable(muestra)

        miembro_universo = self.universo_repo.obtener_miembro(
            db,
            muestra.universo_id,
            contacto_id,
        )

        if miembro_universo is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El contacto no pertenece al universo "
                    "asociado a esta muestra."
                ),
            )

        if not miembro_universo.elegible:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El contacto pertenece al universo, "
                    "pero no es elegible para integrar la muestra."
                ),
            )

        existente = self.repo.obtener_miembro(
            db,
            muestra_id,
            contacto_id,
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contacto ya pertenece a esta muestra."
                ),
            )

        miembro = MuestraMiembro(
            muestra_id=muestra.id,
            contacto_id=contacto_id,
            estrato=estrato,
            cuota=cuota,
            orden_seleccion=orden_seleccion,
            probabilidad_seleccion=probabilidad_seleccion,
            peso_diseno=peso_diseno,
            atributos_snapshot=miembro_universo.atributos_snapshot,
        )

        miembro = self.repo.agregar_miembro(
            db,
            miembro,
        )

        miembros = self.repo.listar_miembros(
            db,
            muestra.id,
        )

        muestra.tamano_seleccionado = len(miembros)

        self.repo.guardar(
            db,
            muestra,
        )

        return miembro    

    # ---------------------------------------------------------
    # CONGELADO DE LA MUESTRA
    # ---------------------------------------------------------

    def congelar(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> Muestra:
        muestra = self._obtener_muestra(
            db,
            muestra_id,
        )

        self._validar_editable(muestra)

        miembros = self.repo.listar_miembros(
            db,
            muestra.id,
        )

        if not miembros:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La muestra no puede congelarse porque no contiene miembros.",
            )

        muestra.tamano_seleccionado = len(miembros)
        muestra.estado = EstadoMuestra.CONGELADA
        muestra.congelada_en = utc_now()

        return self.repo.guardar(
            db,
            muestra,
        )