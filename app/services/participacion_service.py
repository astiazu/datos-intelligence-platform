# app/service/participacion_service.py 
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.enums import (
    EstadoCampana,
    EstadoParticipacion,
)
from app.models.muestra import MuestraMiembro
from app.models.participacion import Participacion
from app.models.encuesta import Pregunta
from app.models.respuesta import Respuesta

from app.repositories.campana_repository import CampanaRepository
from app.repositories.participacion_repository import ParticipacionRepository

from app.schemas.participacion import (
    ParticipacionCreate,
    ParticipacionUpdate,
)




def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ParticipacionService:

    # ---------------------------------------------------------
    # Helpers internos
    # ---------------------------------------------------------

    @staticmethod
    def _obtener_participacion(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion:
        participacion = ParticipacionRepository.obtener_por_id(
            db,
            participacion_id,
        )

        if participacion is None or not participacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participación no encontrada.",
            )

        return participacion

    @staticmethod
    def _obtener_campana(
        db: Session,
        campana_id: UUID,
    ):
        campana = CampanaRepository.obtener_por_id(
            db,
            campana_id,
        )

        if campana is None or not campana.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaña no encontrada.",
            )

        return campana

    @staticmethod
    def _validar_campana_operativa(campana) -> None:
        estados_permitidos = {
            EstadoCampana.LISTA_PARA_CAMPO,
            EstadoCampana.EN_CURSO,
            EstadoCampana.PAUSADA,
        }

        if campana.estado not in estados_permitidos:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La campaña debe estar LISTA_PARA_CAMPO, "
                    "EN_CURSO o PAUSADA para gestionar participaciones."
                ),
            )

    # ---------------------------------------------------------
    # Consultas
    # ---------------------------------------------------------

    @staticmethod
    def listar(
        db: Session,
    ) -> list[Participacion]:
        return ParticipacionRepository.listar(db)

    @staticmethod
    def listar_por_campana(
        db: Session,
        campana_id: UUID,
    ) -> list[Participacion]:
        ParticipacionService._obtener_campana(
            db,
            campana_id,
        )

        return ParticipacionRepository.listar_por_campana(
            db,
            campana_id,
        )

    @staticmethod
    def listar_por_estado(
        db: Session,
        estado: EstadoParticipacion,
    ) -> list[Participacion]:
        return ParticipacionRepository.listar_por_estado(
            db,
            estado,
        )

    @staticmethod
    def listar_por_campana_y_estado(
        db: Session,
        campana_id: UUID,
        estado: EstadoParticipacion,
    ) -> list[Participacion]:
        ParticipacionService._obtener_campana(
            db,
            campana_id,
        )

        return ParticipacionRepository.listar_por_campana_y_estado(
            db,
            campana_id,
            estado,
        )

    @staticmethod
    def obtener(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion:
        return ParticipacionService._obtener_participacion(
            db,
            participacion_id,
        )

    # ---------------------------------------------------------
    # Creación
    # ---------------------------------------------------------

    @staticmethod
    def crear(
        db: Session,
        data: ParticipacionCreate,
    ) -> Participacion:

        campana = ParticipacionService._obtener_campana(
            db,
            data.campana_id,
        )

        ParticipacionService._validar_campana_operativa(
            campana,
        )

        # Toda participación debe nacer PENDIENTE.
        if data.estado != EstadoParticipacion.PENDIENTE:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Toda participación debe crearse en estado PENDIENTE.",
            )

        muestra_miembro = db.get(
            MuestraMiembro,
            data.muestra_miembro_id,
        )

        if muestra_miembro is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Miembro de muestra no encontrado.",
            )

        # Regla crítica:
        # el miembro debe pertenecer a la misma muestra usada
        # por la campaña.
        if muestra_miembro.muestra_id != campana.muestra_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El miembro de muestra no pertenece "
                    "a la muestra asociada a la campaña."
                ),
            )

        existente = (
            ParticipacionRepository.obtener_por_campana_y_miembro(
                db,
                data.campana_id,
                data.muestra_miembro_id,
            )
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una participación para este miembro "
                    "de muestra en la campaña."
                ),
            )

        participacion = Participacion(
            campana_id=data.campana_id,
            muestra_miembro_id=data.muestra_miembro_id,
            estado=EstadoParticipacion.PENDIENTE,
            intentos_contacto=0,
            referencia_externa=data.referencia_externa,
            metadatos=data.metadatos,
        )

        return ParticipacionRepository.crear(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Actualización de metadatos
    # ---------------------------------------------------------

    @staticmethod
    def actualizar(
        db: Session,
        participacion_id: UUID,
        data: ParticipacionUpdate,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        # Los datos operativos principales no se modifican
        # mediante PATCH genérico.
        cambios = data.model_dump(
            exclude_unset=True,
        )

        for campo, valor in cambios.items():
            setattr(
                participacion,
                campo,
                valor,
            )

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Registrar contacto
    # ---------------------------------------------------------

    @staticmethod
    def registrar_contacto(
        db: Session,
        participacion_id: UUID,
        motivo: str | None = None,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        campana = ParticipacionService._obtener_campana(
            db,
            participacion.campana_id,
        )

        ParticipacionService._validar_campana_operativa(
            campana,
        )

        if participacion.estado not in {
            EstadoParticipacion.PENDIENTE,
            EstadoParticipacion.CONTACTADA,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación PENDIENTE o CONTACTADA "
                    "puede registrar un nuevo contacto."
                ),
            )

        ahora = utc_now()

        participacion.intentos_contacto += 1

        if participacion.fecha_primer_contacto is None:
            participacion.fecha_primer_contacto = ahora

        participacion.estado = EstadoParticipacion.CONTACTADA

        if motivo is not None:
            participacion.motivo_estado = motivo

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Iniciar cuestionario
    # ---------------------------------------------------------

    @staticmethod
    def iniciar(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        campana = ParticipacionService._obtener_campana(
            db,
            participacion.campana_id,
        )

        if campana.estado != EstadoCampana.EN_CURSO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La campaña debe estar EN_CURSO para iniciar "
                    "una participación."
                ),
            )

        if participacion.estado != EstadoParticipacion.CONTACTADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación CONTACTADA puede iniciarse."
                ),
            )

        participacion.estado = EstadoParticipacion.INICIADA

        if participacion.fecha_inicio is None:
            participacion.fecha_inicio = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Completar
    # ---------------------------------------------------------

    @staticmethod
    def completar(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        campana = ParticipacionService._obtener_campana(
            db,
            participacion.campana_id,
        )

        # La campaña debe estar ejecutándose.
        if campana.estado != EstadoCampana.EN_CURSO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La campaña debe estar EN_CURSO para completar "
                    "una participación."
                ),
            )

        # Sólo una participación iniciada puede finalizarse.
        if participacion.estado != EstadoParticipacion.INICIADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación INICIADA puede completarse."
                ),
            )

        # Preguntas obligatorias y activas de la encuesta
        # utilizada por la campaña.
        preguntas_obligatorias = db.scalars(
            select(Pregunta).where(
                Pregunta.encuesta_id == campana.encuesta_id,
                Pregunta.obligatoria.is_(True),
                Pregunta.activo.is_(True),
            )
        ).all()

        # Preguntas ya respondidas por esta participación.
        preguntas_respondidas = set(
            db.scalars(
                select(Respuesta.pregunta_id).where(
                    Respuesta.participacion_id == participacion.id
                )
            ).all()
        )

        faltantes = [
            pregunta
            for pregunta in preguntas_obligatorias
            if pregunta.id not in preguntas_respondidas
        ]

        if faltantes:
            codigos = [
                pregunta.codigo or str(pregunta.id)
                for pregunta in faltantes
            ]

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "mensaje": (
                        "No se puede completar la participación "
                        "porque faltan respuestas obligatorias."
                    ),
                    "preguntas_faltantes": codigos,
                },
            )

        participacion.estado = EstadoParticipacion.COMPLETADA
        participacion.fecha_finalizacion = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Rechazar
    # ---------------------------------------------------------

    @staticmethod
    def rechazar(
        db: Session,
        participacion_id: UUID,
        motivo: str | None = None,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        if participacion.estado not in {
            EstadoParticipacion.PENDIENTE,
            EstadoParticipacion.CONTACTADA,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación PENDIENTE o CONTACTADA "
                    "puede marcarse como RECHAZADA."
                ),
            )

        participacion.estado = EstadoParticipacion.RECHAZADA
        participacion.motivo_estado = motivo
        participacion.fecha_finalizacion = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # No responde
    # ---------------------------------------------------------

    @staticmethod
    def marcar_no_responde(
        db: Session,
        participacion_id: UUID,
        motivo: str | None = None,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        if participacion.estado not in {
            EstadoParticipacion.PENDIENTE,
            EstadoParticipacion.CONTACTADA,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación PENDIENTE o CONTACTADA "
                    "puede marcarse como NO_RESPONDE."
                ),
            )

        participacion.estado = EstadoParticipacion.NO_RESPONDE
        participacion.motivo_estado = motivo
        participacion.fecha_finalizacion = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Abandonar
    # ---------------------------------------------------------

    @staticmethod
    def abandonar(
        db: Session,
        participacion_id: UUID,
        motivo: str | None = None,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        if participacion.estado != EstadoParticipacion.INICIADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación INICIADA "
                    "puede marcarse como ABANDONADA."
                ),
            )

        participacion.estado = EstadoParticipacion.ABANDONADA
        participacion.motivo_estado = motivo
        participacion.fecha_finalizacion = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )

    # ---------------------------------------------------------
    # Inhabilitar
    # ---------------------------------------------------------

    @staticmethod
    def inhabilitar(
        db: Session,
        participacion_id: UUID,
        motivo: str | None = None,
    ) -> Participacion:

        participacion = (
            ParticipacionService._obtener_participacion(
                db,
                participacion_id,
            )
        )

        estados_finales = {
            EstadoParticipacion.COMPLETADA,
            EstadoParticipacion.RECHAZADA,
            EstadoParticipacion.NO_RESPONDE,
            EstadoParticipacion.ABANDONADA,
            EstadoParticipacion.INHABILITADA,
        }

        if participacion.estado in estados_finales:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La participación ya se encuentra "
                    "en un estado final."
                ),
            )

        participacion.estado = EstadoParticipacion.INHABILITADA
        participacion.motivo_estado = motivo
        participacion.fecha_finalizacion = utc_now()

        return ParticipacionRepository.guardar(
            db,
            participacion,
        )