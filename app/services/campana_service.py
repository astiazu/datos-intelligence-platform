# app\services\campana_service.py
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.campana import Campana
from app.models.enums import EstadoCampana, EstadoEncuesta, EstadoMuestra
from app.repositories.campana_repository import CampanaRepository
from app.schemas.campana import CampanaCreate, CampanaUpdate

# Ajustá estos imports SOLO si tus repositories existentes tienen otro nombre.
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.muestra_repository import MuestraRepository
from app.repositories.encuesta_repository import EncuestaRepository


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CampanaService:

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    @staticmethod
    def _obtener_campana(
        db: Session,
        campana_id: UUID,
    ) -> Campana:
        campana = CampanaRepository.obtener_por_id(db, campana_id)

        if campana is None or not campana.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La campaña no existe o está inactiva.",
            )

        return campana

    @staticmethod
    def _validar_fechas(
        fecha_inicio: datetime | None,
        fecha_fin: datetime | None,
    ) -> None:
        if (
            fecha_inicio is not None
            and fecha_fin is not None
            and fecha_inicio > fecha_fin
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La fecha de inicio planificada no puede ser "
                    "posterior a la fecha de fin planificada."
                ),
            )

    @staticmethod
    def _validar_componentes(
        db: Session,
        investigacion_id: UUID,
        muestra_id: UUID,
        encuesta_id: UUID,
    ) -> None:

        investigacion_repo = InvestigacionRepository()
        muestra_repo = MuestraRepository()
        encuesta_repo = EncuestaRepository()

        investigacion = investigacion_repo.obtener_por_id(
            db,
            investigacion_id,
        )

        if investigacion is None or not investigacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La investigación no existe o está inactiva.",
            )

        muestra = muestra_repo.obtener_por_id(
            db,
            muestra_id,
        )

        if muestra is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La muestra no existe.",
            )

        encuesta = encuesta_repo.obtener_por_id(
            db,
            encuesta_id,
        )

        if encuesta is None or not encuesta.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La encuesta no existe o está inactiva.",
            )

        # Las tres piezas deben pertenecer a la misma investigación.
        if muestra.investigacion_id != investigacion_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La muestra no pertenece a la investigación "
                    "de la campaña."
                ),
            )

        if encuesta.investigacion_id != investigacion_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La encuesta no pertenece a la investigación "
                    "de la campaña."
                ),
            )

        if muestra.estado != EstadoMuestra.CONGELADA:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La muestra debe estar congelada antes de "
                    "crear la campaña."
                ),
            )

        if encuesta.estado != EstadoEncuesta.CONGELADA:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La encuesta debe estar congelada antes de "
                    "crear la campaña."
                ),
            )

    # ---------------------------------------------------------
    # Lectura
    # ---------------------------------------------------------

    @staticmethod
    def listar(
        db: Session,
    ) -> list[Campana]:
        return CampanaRepository.listar(db)

    @staticmethod
    def listar_por_investigacion(
        db: Session,
        investigacion_id: UUID,
    ) -> list[Campana]:
        return CampanaRepository.listar_por_investigacion(
            db,
            investigacion_id,
        )

    @staticmethod
    def listar_por_estado(
        db: Session,
        estado: EstadoCampana,
    ) -> list[Campana]:
        return CampanaRepository.listar_por_estado(
            db,
            estado,
        )

    @staticmethod
    def obtener(
        db: Session,
        campana_id: UUID,
    ) -> Campana:
        return CampanaService._obtener_campana(
            db,
            campana_id,
        )

    # ---------------------------------------------------------
    # Crear
    # ---------------------------------------------------------

    @staticmethod
    def crear(
        db: Session,
        datos: CampanaCreate,
    ) -> Campana:

        if datos.estado != EstadoCampana.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Una campaña debe crearse en estado BORRADOR.",
            )

        CampanaService._validar_componentes(
            db=db,
            investigacion_id=datos.investigacion_id,
            muestra_id=datos.muestra_id,
            encuesta_id=datos.encuesta_id,
        )

        existente_nombre = CampanaRepository.obtener_por_nombre(
            db,
            datos.investigacion_id,
            datos.nombre,
        )

        if existente_nombre is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una campaña con ese nombre "
                    "en la investigación."
                ),
            )

        if datos.codigo is not None:
            existente_codigo = CampanaRepository.obtener_por_codigo(
                db,
                datos.investigacion_id,
                datos.codigo,
            )

            if existente_codigo is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ya existe una campaña con ese código "
                        "en la investigación."
                    ),
                )

        campana = Campana(
            **datos.model_dump()
        )

        return CampanaRepository.crear(
            db,
            campana,
        )

    # ---------------------------------------------------------
    # Actualizar BORRADOR
    # ---------------------------------------------------------

    @staticmethod
    def actualizar(
        db: Session,
        campana_id: UUID,
        datos: CampanaUpdate,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La campaña sólo puede modificarse mientras "
                    "está en estado BORRADOR."
                ),
            )

        cambios = datos.model_dump(exclude_unset=True)

        # Validamos nombre contra el estado final.
        if "nombre" in cambios:
            existente = CampanaRepository.obtener_por_nombre(
                db,
                campana.investigacion_id,
                cambios["nombre"],
            )

            if existente is not None and existente.id != campana.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ya existe una campaña con ese nombre "
                        "en la investigación."
                    ),
                )

        # Código puede ser NULL.
        if (
            "codigo" in cambios
            and cambios["codigo"] is not None
        ):
            existente = CampanaRepository.obtener_por_codigo(
                db,
                campana.investigacion_id,
                cambios["codigo"],
            )

            if existente is not None and existente.id != campana.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ya existe una campaña con ese código "
                        "en la investigación."
                    ),
                )

        inicio_final = cambios.get(
            "fecha_inicio_planificada",
            campana.fecha_inicio_planificada,
        )

        fin_final = cambios.get(
            "fecha_fin_planificada",
            campana.fecha_fin_planificada,
        )

        CampanaService._validar_fechas(
            inicio_final,
            fin_final,
        )

        for campo, valor in cambios.items():
            setattr(campana, campo, valor)

        return CampanaRepository.guardar(
            db,
            campana,
        )

    # ---------------------------------------------------------
    # Estados
    # ---------------------------------------------------------

    @staticmethod
    def preparar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña en BORRADOR puede pasar "
                    "a LISTA_PARA_CAMPO."
                ),
            )

        # Volvemos a validar porque muestra/encuesta podrían
        # haber cambiado de estado desde la creación.
        CampanaService._validar_componentes(
            db=db,
            investigacion_id=campana.investigacion_id,
            muestra_id=campana.muestra_id,
            encuesta_id=campana.encuesta_id,
        )

        campana.estado = EstadoCampana.LISTA_PARA_CAMPO

        return CampanaRepository.guardar(
            db,
            campana,
        )

    @staticmethod
    def iniciar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.LISTA_PARA_CAMPO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña LISTA_PARA_CAMPO "
                    "puede iniciarse."
                ),
            )

        CampanaService._validar_componentes(
            db=db,
            investigacion_id=campana.investigacion_id,
            muestra_id=campana.muestra_id,
            encuesta_id=campana.encuesta_id,
        )

        campana.estado = EstadoCampana.EN_CURSO

        if campana.fecha_inicio_real is None:
            campana.fecha_inicio_real = utc_now()

        return CampanaRepository.guardar(
            db,
            campana,
        )

    @staticmethod
    def pausar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.EN_CURSO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña EN_CURSO puede pausarse."
                ),
            )

        campana.estado = EstadoCampana.PAUSADA

        return CampanaRepository.guardar(
            db,
            campana,
        )

    @staticmethod
    def reanudar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.PAUSADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña PAUSADA puede reanudarse."
                ),
            )

        campana.estado = EstadoCampana.EN_CURSO

        return CampanaRepository.guardar(
            db,
            campana,
        )

    @staticmethod
    def cerrar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado not in {
            EstadoCampana.EN_CURSO,
            EstadoCampana.PAUSADA,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña EN_CURSO o PAUSADA "
                    "puede cerrarse."
                ),
            )

        campana.estado = EstadoCampana.CERRADA

        if campana.fecha_fin_real is None:
            campana.fecha_fin_real = utc_now()

        return CampanaRepository.guardar(
            db,
            campana,
        )

    @staticmethod
    def archivar(
        db: Session,
        campana_id: UUID,
    ) -> Campana:

        campana = CampanaService._obtener_campana(
            db,
            campana_id,
        )

        if campana.estado != EstadoCampana.CERRADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una campaña CERRADA puede archivarse."
                ),
            )

        campana.estado = EstadoCampana.ARCHIVADA

        return CampanaRepository.guardar(
            db,
            campana,
        )


