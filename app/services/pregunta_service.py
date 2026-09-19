# app/services/pregunta_service.py
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.encuesta import Encuesta, Pregunta, PreguntaOpcion
from app.models.enums import EstadoEncuesta, TipoPregunta
from app.repositories.encuesta_repository import EncuestaRepository
from app.repositories.pregunta_repository import PreguntaRepository
from app.schemas.pregunta import (
    PreguntaCreate,
    PreguntaOpcionCreate,
    PreguntaOpcionUpdate,
    PreguntaUpdate,
)


class PreguntaService:
    def __init__(self) -> None:
        self.repo = PreguntaRepository()
        self.encuesta_repo = EncuestaRepository()

    # =========================================================
    # VALIDACIONES INTERNAS
    # =========================================================

    def _obtener_encuesta(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> Encuesta:
        encuesta = self.encuesta_repo.obtener_por_id(
            db,
            encuesta_id,
        )

        if not encuesta or not encuesta.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La encuesta no existe o está inactiva.",
            )

        return encuesta

    def _validar_editable(
        self,
        encuesta: Encuesta,
    ) -> None:
        if encuesta.estado == EstadoEncuesta.CONGELADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La encuesta está congelada y no puede modificarse. "
                    "Debe generarse una nueva versión."
                ),
            )

        if encuesta.estado == EstadoEncuesta.ARCHIVADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La encuesta está archivada y no puede modificarse.",
            )

    def _obtener_pregunta(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> Pregunta:
        pregunta = self.repo.obtener_por_id(
            db,
            pregunta_id,
        )

        if not pregunta or not pregunta.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La pregunta no existe o está inactiva.",
            )

        return pregunta

    def _obtener_pregunta_incluyendo_inactiva(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> Pregunta:
        pregunta = self.repo.obtener_por_id(
            db,
            pregunta_id,
        )

        if not pregunta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La pregunta no existe.",
            )

        return pregunta
    
    def _validar_seccion(
        self,
        db: Session,
        encuesta_id: UUID,
        seccion_id: UUID | None,
    ) -> None:
        if seccion_id is None:
            return

        seccion = self.encuesta_repo.obtener_seccion(
            db,
            seccion_id,
        )

        if (
            not seccion
            or not seccion.activo
            or seccion.encuesta_id != encuesta_id
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La sección indicada no pertenece "
                    "a esta encuesta o está inactiva."
                ),
            )

    def _validar_orden_pregunta(
        self,
        db: Session,
        encuesta_id: UUID,
        orden: int,
        excluir_pregunta_id: UUID | None = None,
    ) -> None:
        preguntas = self.repo.listar_por_encuesta(
            db,
            encuesta_id,
        )

        for pregunta in preguntas:
            if (
                pregunta.orden == orden
                and pregunta.id != excluir_pregunta_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ya existe una pregunta con ese orden "
                        "dentro de la encuesta."
                    ),
                )

    def _validar_rangos_finales(
        self,
        tipo: TipoPregunta,
        min_selecciones: int | None,
        max_selecciones: int | None,
        valor_min: int | None,
        valor_max: int | None,
    ) -> None:
        if (
            min_selecciones is not None
            and max_selecciones is not None
            and min_selecciones > max_selecciones
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "min_selecciones no puede ser mayor "
                    "que max_selecciones."
                ),
            )

        if (
            valor_min is not None
            and valor_max is not None
            and valor_min > valor_max
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="valor_min no puede ser mayor que valor_max.",
            )

        if tipo != TipoPregunta.OPCION_MULTIPLE:
            if (
                min_selecciones is not None
                or max_selecciones is not None
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "min_selecciones y max_selecciones "
                        "sólo corresponden a preguntas "
                        "de tipo OPCION_MULTIPLE."
                    ),
                )

        if tipo not in {
            TipoPregunta.ESCALA,
            TipoPregunta.NUMERICA,
        }:
            if valor_min is not None or valor_max is not None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "valor_min y valor_max sólo corresponden "
                        "a preguntas ESCALA o NUMERICA."
                    ),
                )

    def _validar_tipo_admite_opciones(
        self,
        pregunta: Pregunta,
    ) -> None:
        if pregunta.tipo not in {
            TipoPregunta.OPCION_UNICA,
            TipoPregunta.OPCION_MULTIPLE,
        }:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Las preguntas de tipo {pregunta.tipo.value} "
                    "no admiten opciones configuradas."
                ),
            )

    # =========================================================
    # CONSULTAS
    # =========================================================

    def listar_por_encuesta(
        self,
        db: Session,
        encuesta_id: UUID,
    ):
        self._obtener_encuesta(
            db,
            encuesta_id,
        )

        return self.repo.listar_por_encuesta(
            db,
            encuesta_id,
        )

    def obtener_por_id(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> Pregunta:
        return self._obtener_pregunta(
            db,
            pregunta_id,
        )

    def listar_opciones(
        self,
        db: Session,
        pregunta_id: UUID,
    ):
        pregunta = self._obtener_pregunta(
            db,
            pregunta_id,
        )

        self._obtener_encuesta(
            db,
            pregunta.encuesta_id,
        )

        return self.repo.listar_opciones(
            db,
            pregunta_id,
        )

    # =========================================================
    # PREGUNTAS
    # =========================================================

    def crear(
        self,
        db: Session,
        encuesta_id: UUID,
        data: PreguntaCreate,
    ) -> Pregunta:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        self._validar_editable(encuesta)

        self._validar_seccion(
            db,
            encuesta_id,
            data.seccion_id,
        )

        self._validar_orden_pregunta(
            db,
            encuesta_id,
            data.orden,
        )

        self._validar_rangos_finales(
            tipo=data.tipo,
            min_selecciones=data.min_selecciones,
            max_selecciones=data.max_selecciones,
            valor_min=data.valor_min,
            valor_max=data.valor_max,
        )

        pregunta = Pregunta(
            encuesta_id=encuesta.id,
            seccion_id=data.seccion_id,
            codigo=data.codigo,
            texto=data.texto,
            tipo=data.tipo,
            orden=data.orden,
            obligatoria=data.obligatoria,
            ayuda=data.ayuda,
            aleatorizar_opciones=data.aleatorizar_opciones,
            min_selecciones=data.min_selecciones,
            max_selecciones=data.max_selecciones,
            valor_min=data.valor_min,
            valor_max=data.valor_max,
            configuracion=data.configuracion,
        )

        return self.repo.crear(
            db,
            pregunta,
        )

    def actualizar(
        self,
        db: Session,
        pregunta_id: UUID,
        data: PreguntaUpdate,
    ) -> Pregunta:
        pregunta = self._obtener_pregunta_incluyendo_inactiva(
            db,
            pregunta_id,
        )

        encuesta = self._obtener_encuesta(
            db,
            pregunta.encuesta_id,
        )

        self._validar_editable(encuesta)

        cambios = data.model_dump(
            exclude_unset=True,
        )

        nuevo_tipo = cambios.get(
            "tipo",
            pregunta.tipo,
        )

        nueva_seccion_id = cambios.get(
            "seccion_id",
            pregunta.seccion_id,
        )

        nuevo_orden = cambios.get(
            "orden",
            pregunta.orden,
        )

        nuevo_min = cambios.get(
            "min_selecciones",
            pregunta.min_selecciones,
        )

        nuevo_max = cambios.get(
            "max_selecciones",
            pregunta.max_selecciones,
        )

        nuevo_valor_min = cambios.get(
            "valor_min",
            pregunta.valor_min,
        )

        nuevo_valor_max = cambios.get(
            "valor_max",
            pregunta.valor_max,
        )

        self._validar_seccion(
            db,
            encuesta.id,
            nueva_seccion_id,
        )

        self._validar_orden_pregunta(
            db,
            encuesta.id,
            nuevo_orden,
            excluir_pregunta_id=pregunta.id,
        )

        self._validar_rangos_finales(
            tipo=nuevo_tipo,
            min_selecciones=nuevo_min,
            max_selecciones=nuevo_max,
            valor_min=nuevo_valor_min,
            valor_max=nuevo_valor_max,
        )

        # Si cambia a un tipo que no admite opciones,
        # no permitimos dejar opciones activas colgadas.
        if nuevo_tipo not in {
            TipoPregunta.OPCION_UNICA,
            TipoPregunta.OPCION_MULTIPLE,
        }:
            opciones = self.repo.listar_opciones_incluyendo_inactivas(
                db,
                pregunta.id,
            )

            if opciones:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "La pregunta tiene opciones activas. "
                        "No puede cambiarse a un tipo "
                        "que no admite opciones."
                    ),
                )

        for campo, valor in cambios.items():
            setattr(
                pregunta,
                campo,
                valor,
            )

        return self.repo.guardar(
            db,
            pregunta,
        )

    # =========================================================
    # OPCIONES
    # =========================================================

    def agregar_opcion(
        self,
        db: Session,
        pregunta_id: UUID,
        data: PreguntaOpcionCreate,
    ) -> PreguntaOpcion:
        pregunta = self._obtener_pregunta(
            db,
            pregunta_id,
        )

        encuesta = self._obtener_encuesta(
            db,
            pregunta.encuesta_id,
        )

        self._validar_editable(encuesta)

        self._validar_tipo_admite_opciones(
            pregunta,
        )

        opciones = self.repo.listar_opciones(
            db,
            pregunta.id,
        )

        if any(
            opcion.orden == data.orden
            for opcion in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una opción con ese orden "
                    "dentro de la pregunta."
                ),
            )

        if any(
            opcion.valor == data.valor
            for opcion in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una opción con ese valor "
                    "dentro de la pregunta."
                ),
            )

        if data.es_otro and any(
            opcion.es_otro
            for opcion in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La pregunta ya tiene una opción "
                    "marcada como 'Otro'."
                ),
            )

        opcion = PreguntaOpcion(
            pregunta_id=pregunta.id,
            valor=data.valor,
            texto=data.texto,
            orden=data.orden,
            es_otro=data.es_otro,
        )

        return self.repo.agregar_opcion(
            db,
            opcion,
        )

    def actualizar_opcion(
        self,
        db: Session,
        opcion_id: UUID,
        data: PreguntaOpcionUpdate,
    ) -> PreguntaOpcion:
        opcion = self.repo.obtener_opcion(
            db,
            opcion_id,
        )

        if not opcion:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La opción no existe.",
            )
        pregunta = self._obtener_pregunta(
            db,
            opcion.pregunta_id,
        )

        encuesta = self._obtener_encuesta(
            db,
            pregunta.encuesta_id,
        )

        self._validar_editable(encuesta)

        self._validar_tipo_admite_opciones(
            pregunta,
        )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        nuevo_orden = cambios.get(
            "orden",
            opcion.orden,
        )

        nuevo_valor = cambios.get(
            "valor",
            opcion.valor,
        )

        nuevo_es_otro = cambios.get(
            "es_otro",
            opcion.es_otro,
        )

        opciones = self.repo.listar_opciones_incluyendo_inactivas(
            db,
            pregunta.id,
        )

        if any(
            otra.id != opcion.id
            and otra.orden == nuevo_orden
            for otra in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe otra opción con ese orden "
                    "dentro de la pregunta."
                ),
            )

        if any(
            otra.id != opcion.id
            and otra.valor == nuevo_valor
            for otra in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe otra opción con ese valor "
                    "dentro de la pregunta."
                ),
            )

        if nuevo_es_otro and any(
            otra.id != opcion.id
            and otra.es_otro
            for otra in opciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "La pregunta ya tiene otra opción "
                    "marcada como 'Otro'."
                ),
            )

        for campo, valor in cambios.items():
            setattr(
                opcion,
                campo,
                valor,
            )

        return self.repo.guardar_opcion(
            db,
            opcion,
        )