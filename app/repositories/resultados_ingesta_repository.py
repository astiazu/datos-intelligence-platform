# app/repositories/resultados_ingesta_repository.py

from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.contenido import Contenido
from app.models.enums import ConfianzaExtraccion, TipoContenidoFuente


class ResultadosIngestaRepository:
    """
    Consultas descriptivas sobre la evidencia persistida
    de una ingesta.

    Este repositorio NO realiza análisis semántico.
    """

    @staticmethod
    def resumen(
        db: Session,
        ingesta_id: UUID,
    ):
        stmt = (
            select(
                func.count(Contenido.id).label("total_contenidos"),

                func.count(
                    case(
                        (
                            Contenido.tipo
                            == TipoContenidoFuente.PUBLICACION,
                            1,
                        )
                    )
                ).label("publicaciones"),

                func.count(
                    case(
                        (
                            Contenido.tipo
                            == TipoContenidoFuente.COMENTARIO,
                            1,
                        )
                    )
                ).label("comentarios"),

                func.count(
                    case(
                        (
                            Contenido.tipo
                            == TipoContenidoFuente.RESPUESTA,
                            1,
                        )
                    )
                ).label("respuestas"),

                func.count(
                    case(
                        (
                            Contenido.tipo
                            == TipoContenidoFuente.MENSAJE,
                            1,
                        )
                    )
                ).label("mensajes"),

                func.count(
                    case(
                        (
                            Contenido.tipo
                            == TipoContenidoFuente.OTRO,
                            1,
                        )
                    )
                ).label("otros"),

                func.count(
                    func.distinct(Contenido.actor_fuente_id)
                ).label("actores_unicos"),
            )
            .where(
                Contenido.ingesta_id == ingesta_id
            )
        )

        return db.execute(stmt).one()

    @staticmethod
    def participacion(
        db: Session,
        ingesta_id: UUID,
    ):
        total = db.scalar(
            select(func.count(Contenido.id))
            .where(
                Contenido.ingesta_id == ingesta_id
            )
        ) or 0

        con_interaccion = db.scalar(
            select(func.count(Contenido.id))
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.interacciones["visible_raw"].as_string().is_not(None),
            )
        ) or 0

        editados = db.scalar(
            select(func.count(Contenido.id))
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.editado.is_(True),
            )
        ) or 0

        truncados = db.scalar(
            select(func.count(Contenido.id))
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.truncado.is_(True),
            )
        ) or 0

        return {
            "con_interaccion": con_interaccion,
            "sin_interaccion": total - con_interaccion,
            "editados": editados,
            "truncados": truncados,
        }

    @staticmethod
    def calidad(
        db: Session,
        ingesta_id: UUID,
    ):
        stmt = (
            select(
                func.count(
                    case(
                        (
                            Contenido.texto_original.is_not(None),
                            1,
                        )
                    )
                ).label("con_texto"),

                func.count(
                    case(
                        (
                            Contenido.autor_visible_original.is_not(None),
                            1,
                        )
                    )
                ).label("con_autor"),

                func.count(
                    case(
                        (
                            Contenido.actor_fuente_id.is_not(None),
                            1,
                        )
                    )
                ).label("con_actor"),

                func.count(
                    case(
                        (
                            Contenido.fecha_visible_original.is_not(None),
                            1,
                        )
                    )
                ).label("con_fecha_visible"),

                func.count(
                    case(
                        (
                            Contenido.fecha_origen.is_not(None),
                            1,
                        )
                    )
                ).label("con_fecha_normalizada"),

                func.count(
                    case(
                        (
                            Contenido.confianza_extraccion
                            == ConfianzaExtraccion.ALTA,
                            1,
                        )
                    )
                ).label("confianza_alta"),

                func.count(
                    case(
                        (
                            Contenido.confianza_extraccion
                            == ConfianzaExtraccion.MEDIA,
                            1,
                        )
                    )
                ).label("confianza_media"),

                func.count(
                    case(
                        (
                            Contenido.confianza_extraccion
                            == ConfianzaExtraccion.BAJA,
                            1,
                        )
                    )
                ).label("confianza_baja"),

                func.count(
                    case(
                        (
                            Contenido.confianza_extraccion
                            == ConfianzaExtraccion.NO_DETERMINADA,
                            1,
                        )
                    )
                ).label("confianza_no_determinada"),
            )
            .where(
                Contenido.ingesta_id == ingesta_id
            )
        )

        return db.execute(stmt).one()

    @staticmethod
    def distribucion_tipos(
        db: Session,
        ingesta_id: UUID,
    ):
        stmt = (
            select(
                Contenido.tipo,
                func.count(Contenido.id).label("cantidad"),
            )
            .where(
                Contenido.ingesta_id == ingesta_id
            )
            .group_by(Contenido.tipo)
            .order_by(
                func.count(Contenido.id).desc()
            )
        )

        return db.execute(stmt).all()

    @staticmethod
    def interacciones_raw(
        db: Session,
        ingesta_id: UUID,
    ):
        stmt = (
            select(
                Contenido.id,
                Contenido.interacciones,
            )
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.interacciones["visible_raw"]
                .as_string()
                .is_not(None),
            )
        )

        return db.execute(stmt).all()

    @staticmethod
    def actividad_actores(
        db: Session,
        ingesta_id: UUID,
        limite: int = 10,
    ):
        """
        Devuelve los actores con mayor cantidad de contenidos
        persistidos dentro de una ingesta.

        Es una métrica descriptiva de actividad del corpus.
        No representa influencia, apoyo, relevancia ni valoración.
        """

        stmt = (
            select(
                Contenido.actor_fuente_id,
                Contenido.autor_visible_original.label("autor"),
                func.count(Contenido.id).label("intervenciones"),
            )
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.actor_fuente_id.is_not(None),
            )
            .group_by(
                Contenido.actor_fuente_id,
                Contenido.autor_visible_original,
            )
            .order_by(
                func.count(Contenido.id).desc(),
                Contenido.autor_visible_original.asc(),
            )
            .limit(limite)
        )

        return db.execute(stmt).all()

    @staticmethod
    def distribucion_actividad_actores(
        db: Session,
        ingesta_id: UUID,
    ):
        """
        Distribuye los actores según la cantidad de contenidos
        asociados a cada uno dentro de la ingesta.

        Permite observar recurrencia de participación sin
        interpretar influencia, apoyo o relevancia.
        """

        actividad_por_actor = (
            select(
                Contenido.actor_fuente_id.label("actor_fuente_id"),
                func.count(Contenido.id).label("intervenciones"),
            )
            .where(
                Contenido.ingesta_id == ingesta_id,
                Contenido.actor_fuente_id.is_not(None),
            )
            .group_by(
                Contenido.actor_fuente_id,
            )
            .subquery()
        )

        stmt = (
            select(
                actividad_por_actor.c.intervenciones,
                func.count().label("cantidad_actores"),
            )
            .group_by(
                actividad_por_actor.c.intervenciones,
            )
            .order_by(
                actividad_por_actor.c.intervenciones.asc(),
            )
        )

        return db.execute(stmt).all()    