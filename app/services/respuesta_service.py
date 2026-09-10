# app/service/respuesta_service.py
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import (
    EstadoParticipacion,
    TipoPregunta,
)
from app.models.encuesta import Pregunta, PreguntaOpcion
from app.models.participacion import Participacion
from app.models.respuesta import Respuesta, RespuestaOpcion

from app.repositories.campana_repository import CampanaRepository
from app.repositories.respuesta_repository import RespuestaRepository

from app.schemas.respuesta import (
    RespuestaCreate,
    RespuestaUpdate,
)


class RespuestaService:

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    @staticmethod
    def _obtener_respuesta(
        db: Session,
        respuesta_id: UUID,
    ) -> Respuesta:
        respuesta = RespuestaRepository.obtener_por_id(
            db,
            respuesta_id,
        )

        if respuesta is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Respuesta no encontrada.",
            )

        return respuesta

    @staticmethod
    def _obtener_participacion(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion:
        participacion = db.get(
            Participacion,
            participacion_id,
        )

        if participacion is None or not participacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participación no encontrada.",
            )

        return participacion

    @staticmethod
    def _obtener_pregunta(
        db: Session,
        pregunta_id: UUID,
    ) -> Pregunta:
        pregunta = db.get(
            Pregunta,
            pregunta_id,
        )

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pregunta no encontrada.",
            )

        return pregunta

    @staticmethod
    def _validar_contexto(
        db: Session,
        participacion: Participacion,
        pregunta: Pregunta,
    ) -> None:

        campana = CampanaRepository.obtener_por_id(
            db,
            participacion.campana_id,
        )

        if campana is None or not campana.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaña no encontrada.",
            )

        if participacion.estado != EstadoParticipacion.INICIADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo una participación INICIADA "
                    "puede registrar respuestas."
                ),
            )

        if pregunta.encuesta_id != campana.encuesta_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La pregunta no pertenece a la encuesta "
                    "asociada a la campaña."
                ),
            )

    @staticmethod
    def _validar_opciones(
        db: Session,
        pregunta: Pregunta,
        opcion_ids: list[UUID],
    ) -> list[PreguntaOpcion]:

        opciones: list[PreguntaOpcion] = []

        for opcion_id in opcion_ids:
            opcion = db.get(
                PreguntaOpcion,
                opcion_id,
            )

            if opcion is None or not opcion.activo:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Opción de pregunta no encontrada.",
                )

            if opcion.pregunta_id != pregunta.id:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "Una de las opciones no pertenece "
                        "a la pregunta indicada."
                    ),
                )

            opciones.append(opcion)

        return opciones

    @staticmethod
    def _validar_valores(
        db: Session,
        pregunta: Pregunta,
        valor_texto: str | None,
        valor_numerico: float | None,
        valor_booleano: bool | None,
        opcion_ids: list[UUID],
    ) -> None:

        tipo = pregunta.tipo

        # ABIERTAS
        if tipo in {
            TipoPregunta.ABIERTA_CORTA,
            TipoPregunta.ABIERTA_LARGA,
        }:
            if (
                valor_texto is None
                or valor_numerico is not None
                or valor_booleano is not None
                or opcion_ids
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta abierta requiere únicamente "
                        "valor_texto."
                    ),
                )

            if not valor_texto.strip():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor_texto no puede estar vacío.",
                )

            return

        # NUMÉRICA
        if tipo == TipoPregunta.NUMERICA:
            if (
                valor_numerico is None
                or valor_texto is not None
                or valor_booleano is not None
                or opcion_ids
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta NUMERICA requiere únicamente "
                        "valor_numerico."
                    ),
                )

            if (
                pregunta.valor_min is not None
                and valor_numerico < pregunta.valor_min
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor es menor al mínimo permitido.",
                )

            if (
                pregunta.valor_max is not None
                and valor_numerico > pregunta.valor_max
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor es mayor al máximo permitido.",
                )

            return

        # ESCALA
        if tipo == TipoPregunta.ESCALA:
            if (
                valor_numerico is None
                or valor_texto is not None
                or valor_booleano is not None
                or opcion_ids
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta ESCALA requiere únicamente "
                        "valor_numerico."
                    ),
                )

            if (
                pregunta.valor_min is not None
                and valor_numerico < pregunta.valor_min
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor es menor al mínimo permitido.",
                )

            if (
                pregunta.valor_max is not None
                and valor_numerico > pregunta.valor_max
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El valor es mayor al máximo permitido.",
                )

            return

        # SI / NO
        if tipo == TipoPregunta.SI_NO:
            if (
                valor_booleano is None
                or valor_texto is not None
                or valor_numerico is not None
                or opcion_ids
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta SI_NO requiere únicamente "
                        "valor_booleano."
                    ),
                )

            return

        # OPCIÓN ÚNICA
        if tipo == TipoPregunta.OPCION_UNICA:
            if (
                len(opcion_ids) != 1
                or valor_texto is not None
                or valor_numerico is not None
                or valor_booleano is not None
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta OPCION_UNICA requiere "
                        "exactamente una opción."
                    ),
                )

            RespuestaService._validar_opciones(
                db,
                pregunta,
                opcion_ids,
            )
            return

        # OPCIÓN MÚLTIPLE
        if tipo == TipoPregunta.OPCION_MULTIPLE:
            if (
                not opcion_ids
                or valor_texto is not None
                or valor_numerico is not None
                or valor_booleano is not None
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta OPCION_MULTIPLE requiere "
                        "una o más opciones."
                    ),
                )

            if (
                pregunta.min_selecciones is not None
                and len(opcion_ids) < pregunta.min_selecciones
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La cantidad de opciones seleccionadas "
                        "es menor al mínimo permitido."
                    ),
                )

            if (
                pregunta.max_selecciones is not None
                and len(opcion_ids) > pregunta.max_selecciones
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La cantidad de opciones seleccionadas "
                        "supera el máximo permitido."
                    ),
                )

            RespuestaService._validar_opciones(
                db,
                pregunta,
                opcion_ids,
            )
            return

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Tipo de pregunta no soportado.",
        )

    # ---------------------------------------------------------
    # Consultas
    # ---------------------------------------------------------

    @staticmethod
    def listar(
        db: Session,
    ) -> list[Respuesta]:
        return RespuestaRepository.listar(db)

    @staticmethod
    def listar_por_participacion(
        db: Session,
        participacion_id: UUID,
    ) -> list[Respuesta]:
        RespuestaService._obtener_participacion(
            db,
            participacion_id,
        )

        return RespuestaRepository.listar_por_participacion(
            db,
            participacion_id,
        )

    @staticmethod
    def listar_por_pregunta(
        db: Session,
        pregunta_id: UUID,
    ) -> list[Respuesta]:
        RespuestaService._obtener_pregunta(
            db,
            pregunta_id,
        )

        return RespuestaRepository.listar_por_pregunta(
            db,
            pregunta_id,
        )

    @staticmethod
    def obtener(
        db: Session,
        respuesta_id: UUID,
    ) -> Respuesta:
        return RespuestaService._obtener_respuesta(
            db,
            respuesta_id,
        )

    # ---------------------------------------------------------
    # Crear
    # ---------------------------------------------------------

    @staticmethod
    def crear(
        db: Session,
        data: RespuestaCreate,
    ) -> Respuesta:

        participacion = RespuestaService._obtener_participacion(
            db,
            data.participacion_id,
        )

        pregunta = RespuestaService._obtener_pregunta(
            db,
            data.pregunta_id,
        )

        RespuestaService._validar_contexto(
            db,
            participacion,
            pregunta,
        )

        existente = (
            RespuestaRepository.obtener_por_participacion_y_pregunta(
                db,
                data.participacion_id,
                data.pregunta_id,
            )
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una respuesta para esta pregunta "
                    "en la participación."
                ),
            )

        RespuestaService._validar_valores(
            db=db,
            pregunta=pregunta,
            valor_texto=data.valor_texto,
            valor_numerico=data.valor_numerico,
            valor_booleano=data.valor_booleano,
            opcion_ids=data.opcion_ids,
        )

        respuesta = Respuesta(
            participacion_id=data.participacion_id,
            pregunta_id=data.pregunta_id,
            valor_texto=data.valor_texto,
            valor_numerico=data.valor_numerico,
            valor_booleano=data.valor_booleano,
        )

        respuesta.opciones = [
            RespuestaOpcion(
                opcion_id=opcion_id,
            )
            for opcion_id in data.opcion_ids
        ]

        return RespuestaRepository.crear(
            db,
            respuesta,
        )

    # ---------------------------------------------------------
    # Actualizar
    # ---------------------------------------------------------

    @staticmethod
    def actualizar(
        db: Session,
        respuesta_id: UUID,
        data: RespuestaUpdate,
    ) -> Respuesta:

        respuesta = RespuestaService._obtener_respuesta(
            db,
            respuesta_id,
        )

        participacion = RespuestaService._obtener_participacion(
            db,
            respuesta.participacion_id,
        )

        pregunta = RespuestaService._obtener_pregunta(
            db,
            respuesta.pregunta_id,
        )

        RespuestaService._validar_contexto(
            db,
            participacion,
            pregunta,
        )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        valor_texto = cambios.get(
            "valor_texto",
            respuesta.valor_texto,
        )

        valor_numerico = cambios.get(
            "valor_numerico",
            respuesta.valor_numerico,
        )

        valor_booleano = cambios.get(
            "valor_booleano",
            respuesta.valor_booleano,
        )

        if "opcion_ids" in cambios:
            opcion_ids = cambios["opcion_ids"] or []
        else:
            opcion_ids = [
                opcion.opcion_id
                for opcion in respuesta.opciones
            ]

        RespuestaService._validar_valores(
            db=db,
            pregunta=pregunta,
            valor_texto=valor_texto,
            valor_numerico=valor_numerico,
            valor_booleano=valor_booleano,
            opcion_ids=opcion_ids,
        )

        respuesta.valor_texto = valor_texto
        respuesta.valor_numerico = valor_numerico
        respuesta.valor_booleano = valor_booleano

        if "opcion_ids" in cambios:
            return RespuestaRepository.reemplazar_opciones(
                db,
                respuesta,
                opcion_ids,
            )

        return RespuestaRepository.guardar(
            db,
            respuesta,
        )