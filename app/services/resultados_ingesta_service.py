# app/services/resultados_ingesta_service.py

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.ingesta import Ingesta
from app.repositories.resultados_ingesta_repository import (
    ResultadosIngestaRepository,
)


class ResultadosIngestaService:
    """
    Construye resultados descriptivos de una ingesta.

    Responsabilidades:
    - validar que la ingesta exista;
    - resumir la evidencia persistida;
    - calcular indicadores descriptivos;
    - interpretar de forma conservadora interacciones visibles.

    NO realiza análisis semántico.
    """

    @staticmethod
    def _normalizar_interaccion_visible(valor):
        """
        Interpreta únicamente valores que puedan convertirse
        de forma inequívoca a un número entero.

        Ejemplos:
            "15"        -> 15
            "1"         -> 1
            8           -> 8
            "Editado 1" -> None

        Si existe cualquier ambigüedad, conserva el dato como
        evidencia pero no lo utiliza como métrica cuantitativa.
        """

        if valor is None:
            return None

        if isinstance(valor, bool):
            return None

        if isinstance(valor, int):
            return valor if valor >= 0 else None

        if isinstance(valor, float):
            if valor >= 0 and valor.is_integer():
                return int(valor)
            return None

        if isinstance(valor, str):
            valor_limpio = valor.strip()

            if valor_limpio.isdigit():
                return int(valor_limpio)

        return None

    @staticmethod
    def obtener_resultados(
        db: Session,
        ingesta_id: UUID,
    ) -> dict:

        # ----------------------------------------------------
        # 1. Validar ingesta
        # ----------------------------------------------------

        ingesta = db.get(Ingesta, ingesta_id)

        if ingesta is None:
            raise HTTPException(
                status_code=404,
                detail="Ingesta no encontrada.",
            )

        # ----------------------------------------------------
        # 2. Consultas descriptivas
        # ----------------------------------------------------

        resumen = ResultadosIngestaRepository.resumen(
            db,
            ingesta_id,
        )

        participacion = ResultadosIngestaRepository.participacion(
            db,
            ingesta_id,
        )

        calidad = ResultadosIngestaRepository.calidad(
            db,
            ingesta_id,
        )

        filas_tipos = ResultadosIngestaRepository.distribucion_tipos(
            db,
            ingesta_id,
        )

        filas_actividad_actores = (
            ResultadosIngestaRepository.actividad_actores(
                db,
                ingesta_id,
                limite=10,
            )
        )

        filas_distribucion_actividad = (
            ResultadosIngestaRepository.distribucion_actividad_actores(
                db,
                ingesta_id,
            )
        )        

        filas_interacciones = (
            ResultadosIngestaRepository.interacciones_raw(
                db,
                ingesta_id,
            )
        )

        # ----------------------------------------------------
        # 3. Distribución por tipo
        # ----------------------------------------------------

        distribucion_tipos = []

        for fila in filas_tipos:
            tipo = (
                fila.tipo.value
                if hasattr(fila.tipo, "value")
                else str(fila.tipo)
            )

            distribucion_tipos.append(
                {
                    "tipo": tipo,
                    "cantidad": fila.cantidad,
                }
            )

        # ----------------------------------------------------
        # 4. Interacciones visibles
        # ----------------------------------------------------

        registros_con_dato = len(filas_interacciones)

        registros_normalizables = 0
        registros_no_normalizables = 0
        total_interacciones_normalizadas = 0

        for fila in filas_interacciones:
            interacciones = fila.interacciones

            if not isinstance(interacciones, dict):
                registros_no_normalizables += 1
                continue

            visible_raw = interacciones.get("visible_raw")

            valor_normalizado = (
                ResultadosIngestaService
                ._normalizar_interaccion_visible(
                    visible_raw
                )
            )

            if valor_normalizado is None:
                registros_no_normalizables += 1
                continue

            registros_normalizables += 1
            total_interacciones_normalizadas += valor_normalizado

        # ----------------------------------------------------
        # 5. Actividad de actores
        # ----------------------------------------------------

        actividad_actores = []

        for fila in filas_actividad_actores:
            actividad_actores.append(
                {
                    "actor_fuente_id": fila.actor_fuente_id,
                    "autor": (
                        fila.autor
                        or "Autor no identificado"
                    ),
                    "intervenciones": fila.intervenciones,
                }
            )

        distribucion_actividad_actores = []

        for fila in filas_distribucion_actividad:
            distribucion_actividad_actores.append(
                {
                    "intervenciones": fila.intervenciones,
                    "cantidad_actores": fila.cantidad_actores,
                }
            )
        # ----------------------------------------------------
        # 6. Totales derivados
        # ----------------------------------------------------

        total_contenidos = resumen.total_contenidos

        contenidos_completos = (
            total_contenidos - participacion["truncados"]
        )

        porcentaje_confianza_alta = (
            round(
                (
                    calidad.confianza_alta
                    / total_contenidos
                )
                * 100,
                2,
            )
            if total_contenidos > 0
            else 0.0
        )

        porcentaje_texto_recuperado = (
            round(
                (
                    calidad.con_texto
                    / total_contenidos
                )
                * 100,
                2,
            )
            if total_contenidos > 0
            else 0.0
        )

        porcentaje_autor_identificado = (
            round(
                (
                    calidad.con_autor
                    / total_contenidos
                )
                * 100,
                2,
            )
            if total_contenidos > 0
            else 0.0
        )

        # ----------------------------------------------------
        # 7. Resultado
        # ----------------------------------------------------

        return {
            "ingesta": {
                "id": ingesta.id,
                "contexto_id": ingesta.contexto_id,
                "metodo": (
                    ingesta.metodo.value
                    if hasattr(ingesta.metodo, "value")
                    else str(ingesta.metodo)
                ),
                "estado": (
                    ingesta.estado.value
                    if hasattr(ingesta.estado, "value")
                    else str(ingesta.estado)
                ),
                "archivo_nombre": ingesta.archivo_nombre,
                "fecha_captura": ingesta.fecha_captura,
                "parser": ingesta.parser,
                "parser_version": ingesta.parser_version,
                "cantidad_registros_declarados": (
                    ingesta.cantidad_registros
                ),
            },

            "resumen": {
                "total_contenidos": resumen.total_contenidos,
                "publicaciones": resumen.publicaciones,
                "comentarios": resumen.comentarios,
                "respuestas": resumen.respuestas,
                "mensajes": resumen.mensajes,
                "otros": resumen.otros,
                "actores_unicos": resumen.actores_unicos,
            },

            "cobertura": {
                "con_interaccion_visible": participacion["con_interaccion"],
                "sin_interaccion_visible": participacion["sin_interaccion"],
                "editados": participacion["editados"],
                "truncados": participacion["truncados"],
                "no_truncados": contenidos_completos,
            },

            "calidad": {
                "con_texto": calidad.con_texto,
                "con_autor": calidad.con_autor,
                "con_actor": calidad.con_actor,
                "con_fecha_visible": calidad.con_fecha_visible,
                "con_fecha_normalizada": (
                    calidad.con_fecha_normalizada
                ),
                "confianza_alta": calidad.confianza_alta,
                "confianza_media": calidad.confianza_media,
                "confianza_baja": calidad.confianza_baja,
                "confianza_no_determinada": (
                    calidad.confianza_no_determinada
                ),
                "porcentaje_confianza_alta": (
                    porcentaje_confianza_alta
                ),
                "porcentaje_texto_recuperado": (
                    porcentaje_texto_recuperado
                ),
                "porcentaje_autor_identificado": (
                    porcentaje_autor_identificado
                ),
            },

            "distribucion_tipos": distribucion_tipos,
            "actividad_actores": actividad_actores,
            "distribucion_actividad_actores": (
                distribucion_actividad_actores
            ),            
            "interacciones": {
                "registros_con_dato_visible": registros_con_dato,
                "registros_numericos": registros_normalizables,
                "registros_ambiguos": registros_no_normalizables,
                "total_visible_normalizado": total_interacciones_normalizadas,
            },
        }

