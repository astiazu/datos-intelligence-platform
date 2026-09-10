# app/services/encuesta_service.py
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.encuesta import Encuesta, EncuestaSeccion
from app.models.enums import EstadoEncuesta, TipoPregunta
from app.repositories.encuesta_repository import EncuestaRepository
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.pregunta_repository import PreguntaRepository
from app.schemas.encuesta import (
    EncuestaCreate,
    EncuestaSeccionCreate,
    EncuestaSeccionUpdate,
    EncuestaUpdate,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EncuestaService:
    def __init__(self) -> None:
        self.repo = EncuestaRepository()
        self.investigacion_repo = InvestigacionRepository()
        self.pregunta_repo = PreguntaRepository()

    # =========================================================
    # VALIDACIONES INTERNAS
    # =========================================================

    def _validar_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ):
        investigacion = self.investigacion_repo.obtener_por_id(
            db,
            investigacion_id,
        )

        if not investigacion or not investigacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La investigación no existe o está inactiva.",
            )

        return investigacion

    def _obtener_encuesta(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> Encuesta:
        encuesta = self.repo.obtener_por_id(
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

    def _validar_congelado(
        self,
        db: Session,
        encuesta: Encuesta,
    ) -> None:
        preguntas = self.pregunta_repo.listar_por_encuesta(
            db,
            encuesta.id,
        )

        if not preguntas:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La encuesta debe tener al menos una pregunta activa.",
            )

        for pregunta in preguntas:
            # ---------------------------------------------
            # Validar sección
            # ---------------------------------------------
            if pregunta.seccion_id is not None:
                seccion = self.repo.obtener_seccion(
                    db,
                    pregunta.seccion_id,
                )

                if (
                    not seccion
                    or not seccion.activo
                    or seccion.encuesta_id != encuesta.id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "tiene una sección inválida."
                        ),
                    )

            # ---------------------------------------------
            # Validar preguntas con opciones
            # ---------------------------------------------
            opciones = self.pregunta_repo.listar_opciones(
                db,
                pregunta.id,
            )

            if pregunta.tipo in {
                TipoPregunta.OPCION_UNICA,
                TipoPregunta.OPCION_MULTIPLE,
            }:
                if len(opciones) < 2:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "debe tener al menos dos opciones activas."
                        ),
                    )

            # ---------------------------------------------
            # Preguntas abiertas no deben tener opciones
            # ---------------------------------------------
            if pregunta.tipo in {
                TipoPregunta.ABIERTA_CORTA,
                TipoPregunta.ABIERTA_LARGA,
                TipoPregunta.NUMERICA,
                TipoPregunta.ESCALA,
                TipoPregunta.SI_NO,
            }:
                if opciones:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            f"de tipo {pregunta.tipo.value} "
                            "no debe tener opciones configuradas."
                        ),
                    )

            # ---------------------------------------------
            # ESCALA
            # ---------------------------------------------
            if pregunta.tipo == TipoPregunta.ESCALA:
                if (
                    pregunta.valor_min is None
                    or pregunta.valor_max is None
                ):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "de tipo ESCALA debe definir valor_min "
                            "y valor_max."
                        ),
                    )

                if pregunta.valor_min >= pregunta.valor_max:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "debe tener valor_min menor que valor_max."
                        ),
                    )

            # ---------------------------------------------
            # OPCIÓN MÚLTIPLE
            # ---------------------------------------------
            if pregunta.tipo == TipoPregunta.OPCION_MULTIPLE:
                cantidad_opciones = len(opciones)

                if (
                    pregunta.min_selecciones is not None
                    and pregunta.min_selecciones > cantidad_opciones
                ):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "tiene min_selecciones mayor que la cantidad "
                            "de opciones disponibles."
                        ),
                    )

                if (
                    pregunta.max_selecciones is not None
                    and pregunta.max_selecciones > cantidad_opciones
                ):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            f"La pregunta de orden {pregunta.orden} "
                            "tiene max_selecciones mayor que la cantidad "
                            "de opciones disponibles."
                        ),
                    )

    # =========================================================
    # CONSULTAS
    # =========================================================

    def listar(
        self,
        db: Session,
    ):
        return self.repo.listar(db)

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ):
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
        encuesta_id: UUID,
    ) -> Encuesta:
        return self._obtener_encuesta(
            db,
            encuesta_id,
        )

    def listar_secciones(
        self,
        db: Session,
        encuesta_id: UUID,
    ):
        self._obtener_encuesta(
            db,
            encuesta_id,
        )

        return self.repo.listar_secciones(
            db,
            encuesta_id,
        )

    # =========================================================
    # ENCUESTA
    # =========================================================

    def crear(
        self,
        db: Session,
        data: EncuestaCreate,
    ) -> Encuesta:
        self._validar_investigacion(
            db,
            data.investigacion_id,
        )

        if data.estado != EstadoEncuesta.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Una encuesta debe crearse en estado BORRADOR.",
            )

        ultima_version = self.repo.obtener_ultima_version(
            db,
            data.investigacion_id,
            data.nombre,
        )

        nueva_version = (
            1
            if ultima_version is None
            else ultima_version + 1
        )

        encuesta = Encuesta(
            investigacion_id=data.investigacion_id,
            nombre=data.nombre,
            version=nueva_version,
            estado=EstadoEncuesta.BORRADOR,
            titulo_publico=data.titulo_publico,
            descripcion=data.descripcion,
            introduccion=data.introduccion,
            texto_consentimiento=data.texto_consentimiento,
            mensaje_final=data.mensaje_final,
            configuracion=data.configuracion,
        )

        return self.repo.crear(
            db,
            encuesta,
        )

    def actualizar(
        self,
        db: Session,
        encuesta_id: UUID,
        data: EncuestaUpdate,
    ) -> Encuesta:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        self._validar_editable(encuesta)

        cambios = data.model_dump(
            exclude_unset=True,
        )

        if "estado" in cambios:
            nuevo_estado = cambios["estado"]

            if nuevo_estado != EstadoEncuesta.BORRADOR:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "El estado de la encuesta no puede modificarse "
                        "directamente. Use la acción correspondiente."
                    ),
                )

        for campo, valor in cambios.items():
            setattr(
                encuesta,
                campo,
                valor,
            )

        return self.repo.guardar(
            db,
            encuesta,
        )

    # =========================================================
    # SECCIONES
    # =========================================================

    def agregar_seccion(
        self,
        db: Session,
        encuesta_id: UUID,
        data: EncuestaSeccionCreate,
    ) -> EncuestaSeccion:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        self._validar_editable(encuesta)

        secciones = self.repo.listar_secciones(
            db,
            encuesta_id,
        )

        if any(
            s.orden == data.orden
            for s in secciones
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe una sección con ese orden "
                    "dentro de la encuesta."
                ),
            )

        seccion = EncuestaSeccion(
            encuesta_id=encuesta.id,
            titulo=data.titulo,
            descripcion=data.descripcion,
            orden=data.orden,
        )

        return self.repo.agregar_seccion(
            db,
            seccion,
        )

    def actualizar_seccion(
        self,
        db: Session,
        encuesta_id: UUID,
        seccion_id: UUID,
        data: EncuestaSeccionUpdate,
    ) -> EncuestaSeccion:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        self._validar_editable(encuesta)

        seccion = self.repo.obtener_seccion(
            db,
            seccion_id,
        )

        if (
            not seccion
            or seccion.encuesta_id != encuesta.id
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "La sección no existe dentro de esta encuesta."
                ),
            )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        nuevo_orden = cambios.get(
            "orden",
            seccion.orden,
        )

        if nuevo_orden != seccion.orden:
            secciones = self.repo.listar_secciones(
                db,
                encuesta.id,
            )

            if any(
                s.id != seccion.id
                and s.orden == nuevo_orden
                for s in secciones
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Ya existe otra sección con ese orden "
                        "dentro de la encuesta."
                    ),
                )

        for campo, valor in cambios.items():
            setattr(
                seccion,
                campo,
                valor,
            )

        return self.repo.guardar_seccion(
            db,
            seccion,
        )

    # =========================================================
    # CICLO DE VIDA
    # =========================================================

    def congelar(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> Encuesta:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        self._validar_editable(encuesta)

        self._validar_congelado(
            db,
            encuesta,
        )

        encuesta.estado = EstadoEncuesta.CONGELADA
        encuesta.congelada_en = utc_now()

        return self.repo.guardar(
            db,
            encuesta,
        )

    def archivar(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> Encuesta:
        encuesta = self._obtener_encuesta(
            db,
            encuesta_id,
        )

        if encuesta.estado == EstadoEncuesta.ARCHIVADA:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La encuesta ya está archivada.",
            )

        encuesta.estado = EstadoEncuesta.ARCHIVADA

        return self.repo.guardar(
            db,
            encuesta,
        )