# app/repositories/analytics_repository.py
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.campana import Campana
from app.models.participacion import Participacion, EstadoParticipacion
from app.models.muestra import Muestra, MuestraMiembro
from app.models.universo import UniversoSnapshot
from app.models.enums import EstadoMuestra

class AnalyticsRepository:

    @staticmethod
    def contar_participaciones_por_estado(
        db: Session,
        investigacion_id: UUID,
    ):
        stmt = (
            select(
                Participacion.estado,
                func.count(Participacion.id),
            )
            .join(
                Campana,
                Participacion.campana_id == Campana.id,
            )
            .where(
                Campana.investigacion_id == investigacion_id,
                Campana.activo.is_(True),
                Participacion.activo.is_(True),
            )
            .group_by(Participacion.estado)
        )

        return db.execute(stmt).all()

    @staticmethod
    def distribucion_opciones_pregunta(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta, RespuestaOpcion
        from app.models.encuesta import PreguntaOpcion

        stmt = (
            select(
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
                PreguntaOpcion.orden,
                func.count(RespuestaOpcion.id).label("cantidad"),
            )
            .outerjoin(
                RespuestaOpcion,
                RespuestaOpcion.opcion_id == PreguntaOpcion.id,
            )
            .outerjoin(
                Respuesta,
                Respuesta.id == RespuestaOpcion.respuesta_id,
            )
            .where(
                PreguntaOpcion.pregunta_id == pregunta_id,
                PreguntaOpcion.activo.is_(True),
            )
            .group_by(
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
                PreguntaOpcion.orden,
            )
            .order_by(PreguntaOpcion.orden)
        )

        return db.execute(stmt).all()


    @staticmethod
    def valores_numericos_pregunta(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta

        stmt = (
            select(Respuesta.valor_numerico)
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Respuesta.valor_numerico.is_not(None),
            )
            .order_by(Respuesta.valor_numerico)
        )

        return list(db.scalars(stmt).all())

    @staticmethod
    def respuestas_texto_pregunta(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta

        stmt = (
            select(
                Respuesta.id,
                Respuesta.valor_texto,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Respuesta.valor_texto.is_not(None),
            )
            .order_by(Respuesta.creado_en)
        )

        return db.execute(stmt).all()

    @staticmethod
    def distribucion_booleanos_pregunta(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta

        stmt = (
            select(
                Respuesta.valor_booleano,
                func.count(Respuesta.id).label("cantidad"),
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Respuesta.valor_booleano.is_not(None),
            )
            .group_by(Respuesta.valor_booleano)
        )

        return db.execute(stmt).all()

    @staticmethod
    def distribucion_opciones_multiples_pregunta(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.encuesta import PreguntaOpcion
        from app.models.respuesta import Respuesta, RespuestaOpcion

        stmt = (
            select(
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
                PreguntaOpcion.orden,
                func.count(RespuestaOpcion.id).label("cantidad"),
            )
            .outerjoin(
                RespuestaOpcion,
                RespuestaOpcion.opcion_id == PreguntaOpcion.id,
            )
            .outerjoin(
                Respuesta,
                Respuesta.id == RespuestaOpcion.respuesta_id,
            )
            .where(
                PreguntaOpcion.pregunta_id == pregunta_id,
                PreguntaOpcion.activo.is_(True),
            )
            .group_by(
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
                PreguntaOpcion.orden,
            )
            .order_by(PreguntaOpcion.orden)
        )

        return db.execute(stmt).all()

    @staticmethod
    def contar_respuestas_pregunta(
        db: Session,
        pregunta_id: UUID,
    ) -> int:
        from app.models.respuesta import Respuesta

        stmt = (
            select(func.count(Respuesta.id))
            .where(Respuesta.pregunta_id == pregunta_id)
        )

        return db.scalar(stmt) or 0

    @staticmethod
    def cruce_opcion_unica_por_atributo(
        db: Session,
        pregunta_id: UUID,
        atributo: str,
    ):
        from app.models.respuesta import Respuesta, RespuestaOpcion
        from app.models.participacion import Participacion
        from app.models.muestra import MuestraMiembro
        from app.models.encuesta import PreguntaOpcion

        valor_atributo = MuestraMiembro.atributos_snapshot[atributo].as_string()

        stmt = (
            select(
                valor_atributo.label("segmento"),
                PreguntaOpcion.id.label("opcion_id"),
                PreguntaOpcion.valor.label("valor"),
                PreguntaOpcion.texto.label("texto"),
                func.count(Respuesta.id).label("cantidad"),
            )
            .join(
                Participacion,
                Participacion.id == Respuesta.participacion_id,
            )
            .join(
                MuestraMiembro,
                MuestraMiembro.id == Participacion.muestra_miembro_id,
            )
            .join(
                RespuestaOpcion,
                RespuestaOpcion.respuesta_id == Respuesta.id,
            )
            .join(
                PreguntaOpcion,
                PreguntaOpcion.id == RespuestaOpcion.opcion_id,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                PreguntaOpcion.activo.is_(True),
            )
            .group_by(
                valor_atributo,
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
            )
            .order_by(
                valor_atributo,
                PreguntaOpcion.orden,
            )
        )

        return db.execute(stmt).all()

    @staticmethod
    def cruce_opcion_unica_por_atributo_completadas(
        db: Session,
        pregunta_id: UUID,
        atributo: str,
    ):
        from app.models.respuesta import Respuesta, RespuestaOpcion
        from app.models.participacion import Participacion
        from app.models.muestra import MuestraMiembro
        from app.models.encuesta import PreguntaOpcion
        from app.models.enums import EstadoParticipacion

        valor_atributo = MuestraMiembro.atributos_snapshot[atributo].as_string()

        stmt = (
            select(
                valor_atributo.label("segmento"),
                PreguntaOpcion.id.label("opcion_id"),
                PreguntaOpcion.valor.label("valor"),
                PreguntaOpcion.texto.label("texto"),
                func.count(Respuesta.id).label("cantidad"),
            )
            .join(
                Participacion,
                Participacion.id == Respuesta.participacion_id,
            )
            .join(
                MuestraMiembro,
                MuestraMiembro.id == Participacion.muestra_miembro_id,
            )
            .join(
                RespuestaOpcion,
                RespuestaOpcion.respuesta_id == Respuesta.id,
            )
            .join(
                PreguntaOpcion,
                PreguntaOpcion.id == RespuestaOpcion.opcion_id,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Participacion.estado == EstadoParticipacion.COMPLETADA,
                Participacion.activo.is_(True),
                PreguntaOpcion.activo.is_(True),
            )
            .group_by(
                valor_atributo,
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
            )
            .order_by(
                valor_atributo,
                PreguntaOpcion.orden,
            )
        )

        return db.execute(stmt).all()

    @staticmethod
    def valores_numericos_por_atributo_completadas(
        db: Session,
        pregunta_id: UUID,
        atributo: str,
    ):
        from app.models.respuesta import Respuesta
        from app.models.participacion import Participacion
        from app.models.muestra import MuestraMiembro
        from app.models.enums import EstadoParticipacion

        valor_atributo = MuestraMiembro.atributos_snapshot[atributo].as_string()

        stmt = (
            select(
                valor_atributo.label("segmento"),
                Respuesta.valor_numerico.label("valor"),
            )
            .join(
                Participacion,
                Participacion.id == Respuesta.participacion_id,
            )
            .join(
                MuestraMiembro,
                MuestraMiembro.id == Participacion.muestra_miembro_id,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Respuesta.valor_numerico.is_not(None),
                Participacion.estado == EstadoParticipacion.COMPLETADA,
                Participacion.activo.is_(True),
            )
            .order_by(valor_atributo)
        )

        return db.execute(stmt).all()    

    @staticmethod
    def cruce_opcion_unica_por_edad_completadas(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta, RespuestaOpcion
        from app.models.participacion import Participacion
        from app.models.muestra import MuestraMiembro
        from app.models.encuesta import PreguntaOpcion
        from app.models.enums import EstadoParticipacion

        edad = MuestraMiembro.atributos_snapshot["edad_informada"].as_string()

        stmt = (
            select(
                edad.label("edad"),
                PreguntaOpcion.id.label("opcion_id"),
                PreguntaOpcion.valor.label("valor"),
                PreguntaOpcion.texto.label("texto"),
                func.count(Respuesta.id).label("cantidad"),
            )
            .join(
                Participacion,
                Participacion.id == Respuesta.participacion_id,
            )
            .join(
                MuestraMiembro,
                MuestraMiembro.id == Participacion.muestra_miembro_id,
            )
            .join(
                RespuestaOpcion,
                RespuestaOpcion.respuesta_id == Respuesta.id,
            )
            .join(
                PreguntaOpcion,
                PreguntaOpcion.id == RespuestaOpcion.opcion_id,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Participacion.estado == EstadoParticipacion.COMPLETADA,
                Participacion.activo.is_(True),
                PreguntaOpcion.activo.is_(True),
            )
            .group_by(
                edad,
                PreguntaOpcion.id,
                PreguntaOpcion.valor,
                PreguntaOpcion.texto,
            )
            .order_by(
                edad,
                PreguntaOpcion.orden,
            )
        )

        return db.execute(stmt).all()

    @staticmethod
    def valores_numericos_por_edad_completadas(
        db: Session,
        pregunta_id: UUID,
    ):
        from app.models.respuesta import Respuesta
        from app.models.participacion import Participacion
        from app.models.muestra import MuestraMiembro
        from app.models.enums import EstadoParticipacion

        edad = MuestraMiembro.atributos_snapshot["edad_informada"].as_string()

        stmt = (
            select(
                edad.label("edad"),
                Respuesta.valor_numerico.label("valor"),
            )
            .join(
                Participacion,
                Participacion.id == Respuesta.participacion_id,
            )
            .join(
                MuestraMiembro,
                MuestraMiembro.id == Participacion.muestra_miembro_id,
            )
            .where(
                Respuesta.pregunta_id == pregunta_id,
                Respuesta.valor_numerico.is_not(None),
                Participacion.estado == EstadoParticipacion.COMPLETADA,
                Participacion.activo.is_(True),
            )
            .order_by(edad)
        )

        return db.execute(stmt).all()

    @staticmethod
    def contar_completadas_investigacion(
        db: Session,
        investigacion_id: UUID,
    ) -> int:
        return (
            db.query(
                func.count(
                    func.distinct(MuestraMiembro.contacto_id)
                )
            )
            .join(
                Participacion,
                Participacion.muestra_miembro_id == MuestraMiembro.id,
            )
            .join(
                Campana,
                Participacion.campana_id == Campana.id,
            )
            .filter(
                Campana.investigacion_id == investigacion_id,
                Campana.activo.is_(True),
                Participacion.activo.is_(True),
                Participacion.estado == EstadoParticipacion.COMPLETADA,
            )
            .scalar()
            or 0
        )

    @staticmethod
    def obtener_marco_muestral_investigacion(
        db: Session,
        investigacion_id: UUID,
    ):
        return (
            db.query(
                Muestra.id.label("muestra_id"),
                UniversoSnapshot.id.label("universo_id"),
                UniversoSnapshot.total_evaluados,
                UniversoSnapshot.total_elegibles,
                UniversoSnapshot.total_excluidos,
            )
            .join(
                UniversoSnapshot,
                Muestra.universo_id == UniversoSnapshot.id,
            )
            .filter(
                Muestra.investigacion_id == investigacion_id,
                Muestra.activo.is_(True),
                UniversoSnapshot.activo.is_(True),
                Muestra.estado == EstadoMuestra.CONGELADA,
            )
            .order_by(Muestra.version.desc())
            .first()
        )