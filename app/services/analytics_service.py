# app/service/analytics_service.py
from uuid import UUID

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.encuesta import Encuesta, Pregunta
from app.models.enums import EstadoParticipacion, TipoPregunta
from app.models.investigacion import Investigacion
from app.repositories.analytics_repository import AnalyticsRepository

from app.schemas.precision_muestral import ConfiguracionPrecisionMuestral
from app.services.precision_muestral_service import PrecisionMuestralService

from statistics import median

class AnalyticsService:
    ATRIBUTOS_CRUCE_PERMITIDOS = {
        "sexo",
        "barrio",
        "localidad",
        "ocupacion",
        "provincia",
        "departamento",
        "edad_informada",
        "nivel_educativo",
        "situacion_laboral",
    }

    VARIABLES_DERIVADAS_CRUCE = {
        "rango_etario",
    }

    @staticmethod
    def campo(
        db: Session,
        investigacion_id: UUID,
    ) -> dict:

        filas = AnalyticsRepository.contar_participaciones_por_estado(
            db,
            investigacion_id,
        )

        conteos = {
            estado: 0
            for estado in EstadoParticipacion
        }

        for estado, cantidad in filas:
            conteos[estado] = cantidad

        total = sum(conteos.values())

        completadas = conteos[EstadoParticipacion.COMPLETADA]

        contactadas_o_mas = (
            conteos[EstadoParticipacion.CONTACTADA]
            + conteos[EstadoParticipacion.INICIADA]
            + conteos[EstadoParticipacion.COMPLETADA]
            + conteos[EstadoParticipacion.RECHAZADA]
            + conteos[EstadoParticipacion.NO_RESPONDE]
            + conteos[EstadoParticipacion.ABANDONADA]
            + conteos[EstadoParticipacion.INHABILITADA]
        )

        tasa_completitud = (
            round((completadas / total) * 100, 2)
            if total > 0
            else 0.0
        )

        tasa_contacto = (
            round((contactadas_o_mas / total) * 100, 2)
            if total > 0
            else 0.0
        )

        return {
            "investigacion_id": investigacion_id,
            "total_participaciones": total,
            "pendientes": conteos[EstadoParticipacion.PENDIENTE],
            "contactadas": conteos[EstadoParticipacion.CONTACTADA],
            "iniciadas": conteos[EstadoParticipacion.INICIADA],
            "completadas": completadas,
            "rechazadas": conteos[EstadoParticipacion.RECHAZADA],
            "no_responde": conteos[EstadoParticipacion.NO_RESPONDE],
            "abandonadas": conteos[EstadoParticipacion.ABANDONADA],
            "inhabilitadas": conteos[EstadoParticipacion.INHABILITADA],
            "tasa_completitud": tasa_completitud,
            "tasa_contacto": tasa_contacto,
        }

    @staticmethod
    def pregunta_opcion_unica(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)
        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)
        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )
        
        if pregunta.tipo != TipoPregunta.OPCION_UNICA:
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo OPCION_UNICA.",
            )

        filas = AnalyticsRepository.distribucion_opciones_pregunta(
            db,
            pregunta_id,
        )

        total_respuestas = sum(
            fila.cantidad
            for fila in filas
        )

        distribucion = []

        for fila in filas:
            porcentaje = (
                round((fila.cantidad / total_respuestas) * 100, 2)
                if total_respuestas > 0
                else 0.0
            )

            distribucion.append(
                {
                    "opcion_id": fila.id,
                    "valor": fila.valor,
                    "texto": fila.texto,
                    "orden": fila.orden,
                    "cantidad": fila.cantidad,
                    "porcentaje": porcentaje,
                }
            )

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "total_respuestas": total_respuestas,
            "distribucion": distribucion,
        }

    @staticmethod
    def pregunta_numerica(

        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo not in (
            TipoPregunta.ESCALA,
            TipoPregunta.NUMERICA,
        ):
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo ESCALA o NUMERICA.",
            )

        valores = AnalyticsRepository.valores_numericos_pregunta(
            db,
            pregunta_id,
        )

        total_respuestas = len(valores)

        if total_respuestas == 0:
            promedio = None
            minimo = None
            maximo = None
            mediana_valor = None
        else:
            promedio = round(
                sum(valores) / total_respuestas,
                2,
            )
            minimo = min(valores)
            maximo = max(valores)
            mediana_valor = median(valores)

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "total_respuestas": total_respuestas,
            "promedio": promedio,
            "minimo": minimo,
            "maximo": maximo,
            "mediana": mediana_valor,
            "valor_min_configurado": (
                float(pregunta.valor_min)
                if pregunta.valor_min is not None
                else None
            ),
            "valor_max_configurado": (
                float(pregunta.valor_max)
                if pregunta.valor_max is not None
                else None
            ),
        }

    @staticmethod
    def pregunta_abierta(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo not in (
            TipoPregunta.ABIERTA_CORTA,
            TipoPregunta.ABIERTA_LARGA,
        ):
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo ABIERTA_CORTA o ABIERTA_LARGA.",
            )

        filas = AnalyticsRepository.respuestas_texto_pregunta(
            db,
            pregunta_id,
        )

        respuestas = [
            {
                "respuesta_id": fila.id,
                "texto": fila.valor_texto,
            }
            for fila in filas
        ]

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "total_respuestas": len(respuestas),
            "respuestas": respuestas,
        }

    @staticmethod
    def pregunta_si_no(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo != TipoPregunta.SI_NO:
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo SI_NO.",
            )

        filas = AnalyticsRepository.distribucion_booleanos_pregunta(
            db,
            pregunta_id,
        )

        conteos = {
            True: 0,
            False: 0,
        }

        for valor, cantidad in filas:
            conteos[valor] = cantidad

        total_respuestas = conteos[True] + conteos[False]

        porcentaje_si = (
            round((conteos[True] / total_respuestas) * 100, 2)
            if total_respuestas > 0
            else 0.0
        )

        porcentaje_no = (
            round((conteos[False] / total_respuestas) * 100, 2)
            if total_respuestas > 0
            else 0.0
        )

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "total_respuestas": total_respuestas,
            "si": {
                "cantidad": conteos[True],
                "porcentaje": porcentaje_si,
            },
            "no": {
                "cantidad": conteos[False],
                "porcentaje": porcentaje_no,
            },
        }

    @staticmethod
    def pregunta_opcion_multiple(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo != TipoPregunta.OPCION_MULTIPLE:
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo OPCION_MULTIPLE.",
            )

        filas = (
            AnalyticsRepository.distribucion_opciones_multiples_pregunta(
                db,
                pregunta_id,
            )
        )

        total_respuestas = AnalyticsRepository.contar_respuestas_pregunta(
            db,
            pregunta_id,
        )

        total_selecciones = sum(fila.cantidad for fila in filas)

        opciones = []

        for fila in filas:
            porcentaje_respondentes = (
                round((fila.cantidad / total_respuestas) * 100, 2)
                if total_respuestas > 0
                else 0.0
            )

            porcentaje_selecciones = (
                round((fila.cantidad / total_selecciones) * 100, 2)
                if total_selecciones > 0
                else 0.0
            )

            opciones.append(
                {
                    "opcion_id": fila.id,
                    "valor": fila.valor,
                    "texto": fila.texto,
                    "orden": fila.orden,
                    "cantidad": fila.cantidad,
                    "porcentaje_respondentes": porcentaje_respondentes,
                    "porcentaje_selecciones": porcentaje_selecciones,
                }
            )

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "total_respuestas": total_respuestas,
            "total_selecciones": total_selecciones,
            "opciones": opciones,
        }

    @staticmethod
    def cruce_opcion_unica(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
        atributo: str,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo != TipoPregunta.OPCION_UNICA:
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo OPCION_UNICA.",
            )

        AnalyticsService.validar_variable_cruce(atributo)

        if atributo == "rango_etario":
            filas = (
                AnalyticsRepository
                .cruce_opcion_unica_por_edad_completadas(
                    db,
                    pregunta_id,
                )
            )
        else:
            filas = (
                AnalyticsRepository
                .cruce_opcion_unica_por_atributo_completadas(
                    db,
                    pregunta_id,
                    atributo,
                )
            )

        segmentos = {}

        for fila in filas:

            if atributo == "rango_etario":
                segmento = AnalyticsService.derivar_rango_etario(
                    fila.edad
                )
            else:
                segmento = fila.segmento or "SIN_DATO"

            if segmento not in segmentos:
                segmentos[segmento] = {
                    "segmento": segmento,
                    "total_respuestas": 0,
                    "opciones": {},
                }

            segmentos[segmento]["total_respuestas"] += fila.cantidad

            opcion_id = fila.opcion_id

            if opcion_id not in segmentos[segmento]["opciones"]:
                segmentos[segmento]["opciones"][opcion_id] = {
                    "opcion_id": opcion_id,
                    "valor": fila.valor,
                    "texto": fila.texto,
                    "cantidad": 0,
                }

            segmentos[segmento]["opciones"][opcion_id]["cantidad"] += fila.cantidad

        for segmento in segmentos.values():
            total = segmento["total_respuestas"]

            opciones = list(segmento["opciones"].values())

            for opcion in opciones:
                opcion["porcentaje"] = (
                    round((opcion["cantidad"] / total) * 100, 2)
                    if total > 0
                    else 0.0
                )

            segmento["opciones"] = opciones

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "atributo": atributo,
            "solo_completadas": True,
            "segmentos": list(segmentos.values()),
        }

    @staticmethod
    def cruce_numerico(
        db: Session,
        investigacion_id: UUID,
        pregunta_id: UUID,
        atributo: str,
    ) -> dict:

        pregunta = db.get(Pregunta, pregunta_id)

        if pregunta is None or not pregunta.activo:
            raise HTTPException(
                status_code=404,
                detail="Pregunta no encontrada.",
            )

        encuesta = db.get(Encuesta, pregunta.encuesta_id)

        if (
            encuesta is None
            or not encuesta.activo
            or encuesta.investigacion_id != investigacion_id
        ):
            raise HTTPException(
                status_code=404,
                detail="La pregunta no pertenece a la investigación indicada.",
            )

        if pregunta.tipo not in (
            TipoPregunta.ESCALA,
            TipoPregunta.NUMERICA,
        ):
            raise HTTPException(
                status_code=422,
                detail="La pregunta no es de tipo ESCALA o NUMERICA.",
            )

        AnalyticsService.validar_variable_cruce(atributo)

        if atributo == "rango_etario":
            filas = AnalyticsRepository.valores_numericos_por_edad_completadas(
                db,
                pregunta_id,
            )
        else:
            filas = AnalyticsRepository.valores_numericos_por_atributo_completadas(
                db,
                pregunta_id,
                atributo,
            )

        valores_por_segmento = {}

        for fila in filas:

            if atributo == "rango_etario":
                segmento = AnalyticsService.derivar_rango_etario(
                    fila.edad
                )
            else:
                segmento = fila.segmento or "SIN_DATO"

            if segmento not in valores_por_segmento:
                valores_por_segmento[segmento] = []

            valores_por_segmento[segmento].append(
                float(fila.valor)
            )

        segmentos = []

        for segmento, valores in valores_por_segmento.items():
            segmentos.append(
                {
                    "segmento": segmento,
                    "total_respuestas": len(valores),
                    "promedio": round(
                        sum(valores) / len(valores),
                        2,
                    ),
                    "mediana": round(
                        float(median(valores)),
                        2,
                    ),
                    "minimo": min(valores),
                    "maximo": max(valores),
                }
            )

        return {
            "investigacion_id": investigacion_id,
            "pregunta_id": pregunta.id,
            "codigo": pregunta.codigo,
            "texto": pregunta.texto,
            "tipo": pregunta.tipo.value,
            "atributo": atributo,
            "solo_completadas": True,
            "valor_min_configurado": (
                float(pregunta.valor_min)
                if pregunta.valor_min is not None
                else None
            ),
            "valor_max_configurado": (
                float(pregunta.valor_max)
                if pregunta.valor_max is not None
                else None
            ),
            "segmentos": segmentos,
        }
    @staticmethod
    def derivar_rango_etario(edad) -> str:
        if edad is None:
            return "SIN_DATO"

        try:
            edad = int(edad)
        except (TypeError, ValueError):
            return "SIN_DATO"

        if 16 <= edad <= 20:
            return "16-20"

        if 21 <= edad <= 29:
            return "21-29"

        if 30 <= edad <= 44:
            return "30-44"

        if 45 <= edad <= 59:
            return "45-59"

        if edad >= 60:
            return "60+"

        return "SIN_DATO"    
    
    @staticmethod
    def validar_variable_cruce(variable: str) -> None:
        permitidas = (
            AnalyticsService.ATRIBUTOS_CRUCE_PERMITIDOS
            | AnalyticsService.VARIABLES_DERIVADAS_CRUCE
        )

        if variable not in permitidas:
            raise HTTPException(
                status_code=422,
                detail={
                    "mensaje": "Variable no permitida para cruces analíticos.",
                    "variables_permitidas": sorted(permitidas),
                },
            )

    @staticmethod
    def precision_muestral(
        db: Session,
        investigacion_id: UUID,
    ) -> dict:
        investigacion = db.get(Investigacion, investigacion_id)

        if investigacion is None or not investigacion.activo:
            raise HTTPException(
                status_code=404,
                detail="Investigación no encontrada.",
            )

        # 1. Configuración metodológica definida en la investigación.
        configuracion = ConfiguracionPrecisionMuestral.desde_investigacion(
            investigacion
        )

        # 2. Marco real utilizado por la muestra congelada.
        marco = AnalyticsRepository.obtener_marco_muestral_investigacion(
            db,
            investigacion_id,
        )

        if marco is not None:
            configuracion.cantidad_marco_contactos = marco.total_evaluados
            configuracion.cantidad_elegibles = marco.total_elegibles

        # 3. Casos únicos efectivamente completados.
        n_observado = AnalyticsRepository.contar_completadas_investigacion(
            db,
            investigacion_id,
        )

        # 4. Evaluación estadística completa.
        return PrecisionMuestralService.evaluar_desde_configuracion(
            configuracion=configuracion,
            n_observado=n_observado,
        )

    @staticmethod
    def diagnostico_metodologico(
        db: Session,
        investigacion_id: UUID,
    ) -> dict:
        evaluacion = AnalyticsService.precision_muestral(
            db=db,
            investigacion_id=investigacion_id,
        )

        return PrecisionMuestralService.generar_diagnostico_metodologico(
            evaluacion
        )

