# app/services/importador_fuente_service.py
from fastapi import HTTPException, status

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.ingesta_repository import IngestaRepository
from app.repositories.contexto_fuente_repository import ContextoFuenteRepository
from app.repositories.fuente_repository import FuenteRepository
from app.repositories.contenido_repository import ContenidoRepository
from app.repositories.actor_fuente_repository import ActorFuenteRepository

from app.services.actor_fuente_service import ActorFuenteService
from app.services.parsers.fuente_parser import ResultadoParseo

from app.models.actor_fuente import ActorFuente
from app.models.contenido import Contenido
from app.models.enums import (
    TipoContenidoFuente,
    ConfianzaExtraccion,
)


# ============================================================
# RESULTADO DE IMPORTACIÓN
# ============================================================

@dataclass
class ResultadoImportacionFuente:
    ingesta_id: UUID

    registros_recibidos: int = 0
    actores_creados: int = 0
    actores_reutilizados: int = 0
    contenidos_creados: int = 0
    contenidos_omitidos: int = 0

    advertencias: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)

    metadata: dict[str, Any] = field(default_factory=dict)


# ============================================================
# IMPORTADOR DE FUENTES
# ============================================================

class ImportadorFuenteService:
    
    @staticmethod
    def _sanitizar_texto_bd(
        valor: Any,
    ) -> str:
        if valor is None:
            return ""

        return str(valor).replace("\x00", "").strip()

    @classmethod
    def _sanitizar_json_bd(
        cls,
        valor: Any,
    ) -> Any:
        if isinstance(valor, str):
            return valor.replace("\x00", "")

        if isinstance(valor, dict):
            return {
                clave: cls._sanitizar_json_bd(contenido)
                for clave, contenido in valor.items()
            }

        if isinstance(valor, list):
            return [
                cls._sanitizar_json_bd(contenido)
                for contenido in valor
            ]

        if isinstance(valor, tuple):
            return [
                cls._sanitizar_json_bd(contenido)
                for contenido in valor
            ]

        return valor
        
    def __init__(self):
        self.ingesta_repository = IngestaRepository()
        self.contexto_repository = ContextoFuenteRepository()
        self.fuente_repository = FuenteRepository()
        self.actor_repository = ActorFuenteRepository()
        self.actor_service = ActorFuenteService()
        self.contenido_repository = ContenidoRepository()

    def importar(
        self,
        db: Session,
        ingesta_id: UUID,
        resultado_parseo: ResultadoParseo,
        dry_run: bool = True,
    ) -> ResultadoImportacionFuente:

        resultado = ResultadoImportacionFuente(
            ingesta_id=ingesta_id,
            registros_recibidos=len(
                resultado_parseo.registros
            ),
        )
        # ----------------------------------------------------
        # 1. La Ingesta debe existir
        # ----------------------------------------------------

        ingesta = self.ingesta_repository.obtener_por_id(
            db,
            ingesta_id,
        )

        if not ingesta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingesta no encontrada",
            )

        # ----------------------------------------------------
        # 2. El Contexto de la Ingesta debe existir
        # ----------------------------------------------------

        contexto = self.contexto_repository.obtener_por_id(
            db,
            ingesta.contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        # ----------------------------------------------------
        # 3. La Fuente del Contexto debe existir
        # ----------------------------------------------------

        fuente = self.fuente_repository.obtener_por_id(
            db,
            contexto.fuente_id,
        )

        if not fuente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente no encontrada",
            )

        # ----------------------------------------------------
        # 4. El canal parseado debe coincidir con la Fuente
        # ----------------------------------------------------

        if fuente.canal != resultado_parseo.canal:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El canal del archivo parseado no coincide "
                    "con el canal de la fuente"
                ),
            )

        # ----------------------------------------------------
        # 5. El método parseado debe coincidir con la Ingesta
        # ----------------------------------------------------

        if ingesta.metodo != resultado_parseo.metodo:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El método del archivo parseado no coincide "
                    "con el método de la ingesta"
                ),
            )
        
        # ----------------------------------------------------
        # Por ahora solamente validamos la entrada.
        #
        # NO INSERTAMOS.
        # NO HACEMOS COMMIT.
        # ----------------------------------------------------

        if resultado_parseo.errores:
            resultado.errores.extend(
                resultado_parseo.errores
            )

            return resultado

        if not resultado_parseo.registros:
            resultado.advertencias.append(
                "El parser no produjo registros para importar"
            )

            return resultado

        # ----------------------------------------------------
        # 6. Resolver actores en modo simulación
        #
        # NO crea actores.
        # Solamente determina cuáles ya existen y cuáles
        # deberían crearse durante la importación real.
        # ----------------------------------------------------

        claves_procesadas: set[str] = set()

        actores_existentes = 0
        actores_nuevos = 0
        registros_sin_autor = 0

        for registro in resultado_parseo.registros:

            autor_visible = registro.get(
                "autor_visible"
            )

            if not autor_visible:
                registros_sin_autor += 1
                continue

            clave = self.actor_service.normalizar_clave(
                autor_visible
            )

            if not clave:
                registros_sin_autor += 1
                continue

            # El mismo actor puede aparecer muchas veces
            # dentro del mismo PDF.
            if clave in claves_procesadas:
                continue

            claves_procesadas.add(clave)

            actor = (
                self.actor_repository
                .obtener_por_clave_normalizada(
                    db,
                    fuente.id,
                    clave,
                )
            )

            if actor:
                actores_existentes += 1
            else:
                actores_nuevos += 1

        resultado.actores_reutilizados = actores_existentes
        resultado.actores_creados = actores_nuevos

        # ----------------------------------------------------
        # 7. Detectar contenidos ya importados en esta Ingesta
        #
        # DRY-RUN:
        # NO inserta ni modifica contenidos.
        #
        # La identidad técnica utilizada por el importador
        # es "registro_importacion".
        #
        # NO usamos una firma autor + texto + fecha porque
        # dos observaciones distintas pueden coincidir
        # exactamente en esos valores.
        # ----------------------------------------------------

        contenidos_existentes = (
            self.contenido_repository.listar_por_ingesta(
                db,
                ingesta.id,
            )
        )

        indices_importados: set[int] = set()

        for contenido in contenidos_existentes:

            metadata = contenido.metadata_original or {}

            indice = metadata.get(
                "registro_importacion"
            )

            if isinstance(indice, int):
                indices_importados.add(indice)

        coincidencias_existentes = 0
        contenidos_nuevos_estimados = 0

        for numero, _registro in enumerate(
            resultado_parseo.registros,
            start=1,
        ):

            if numero in indices_importados:
                coincidencias_existentes += 1
            else:
                contenidos_nuevos_estimados += 1

        resultado.contenidos_omitidos = (
            coincidencias_existentes
        )

        resultado.metadata = {
            "dry_run": dry_run,
            "canal": resultado_parseo.canal.value,
            "metodo": resultado_parseo.metodo.value,
            "archivo_nombre": resultado_parseo.archivo_nombre,
            "cantidad_paginas": resultado_parseo.cantidad_paginas,
            "actores_unicos_parseados": len(
                claves_procesadas
            ),
            "registros_sin_autor": registros_sin_autor,
            "contenidos_existentes_ingesta": len(
                contenidos_existentes
            ),
            "coincidencias_existentes": coincidencias_existentes,
            "contenidos_nuevos_estimados": contenidos_nuevos_estimados,
        }

        return resultado

    def ejecutar_importacion(
        self,
        db: Session,
        ingesta_id: UUID,
        resultado_parseo: ResultadoParseo,
    ) -> ResultadoImportacionFuente:

        # ----------------------------------------------------
        # 1. Ejecutar primero todas las validaciones
        #    y cálculos del dry-run.
        # ----------------------------------------------------

        resultado = self.importar(
            db=db,
            ingesta_id=ingesta_id,
            resultado_parseo=resultado_parseo,
            dry_run=True,
        )

        if resultado.errores:
            return resultado

        ingesta = self.ingesta_repository.obtener_por_id(
            db,
            ingesta_id,
        )

        if not ingesta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingesta no encontrada",
            )

        contexto = self.contexto_repository.obtener_por_id(
            db,
            ingesta.contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        fuente = self.fuente_repository.obtener_por_id(
            db,
            contexto.fuente_id,
        )

        if not fuente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente no encontrada",
            )

        # ----------------------------------------------------
        # 2. Cargar actores ya existentes de esta Fuente
        # ----------------------------------------------------

        actores_cache: dict[str, ActorFuente] = {}

        actores_existentes = (
            self.actor_repository.listar_por_fuente(
                db,
                fuente.id,
            )
        )

        for actor in actores_existentes:

            if actor.clave_normalizada:
                actores_cache[
                    actor.clave_normalizada
                ] = actor

        # ----------------------------------------------------
        # 3. Firmas de contenidos que ya existen
        #
        # Esto permite conservar el contenido piloto
        # previamente creado y evita duplicarlo.
        # ----------------------------------------------------

        contenidos_existentes = (
            self.contenido_repository.listar_por_ingesta(
                db,
                ingesta.id,
            )
        )

        actores_creados = 0
        actores_reutilizados: set[str] = set()

        contenidos_creados = 0
        contenidos_omitidos = 0

        try:
            # ----------------------------------------------------
            # Índices técnicos ya persistidos por este importador.
            #
            # Dos observaciones pueden tener exactamente el mismo
            # autor, texto y fecha visible. Eso NO demuestra que
            # sean el mismo contenido.
            # ----------------------------------------------------

            indices_importados: set[int] = set()

            for contenido in contenidos_existentes:

                metadata = contenido.metadata_original or {}

                indice = metadata.get(
                    "registro_importacion"
                )

                if isinstance(indice, int):
                    indices_importados.add(indice)

            # ------------------------------------------------
            # 4. Procesar los registros parseados
            # ------------------------------------------------

            for numero, registro in enumerate(
                resultado_parseo.registros,
                start=1,
            ):

                autor_visible = self._sanitizar_texto_bd(
                    registro.get("autor_visible")
                )

                clave_actor = (
                    self.actor_service.normalizar_clave(
                        autor_visible
                    )
                    or ""
                )

                actor = None

                # --------------------------------------------
                # Resolver ActorFuente
                # --------------------------------------------

                if clave_actor:

                    actor = actores_cache.get(
                        clave_actor
                    )

                    if actor:
                        actores_reutilizados.add(
                            clave_actor
                        )

                    else:
                        actor = ActorFuente(
                            fuente_id=fuente.id,
                            nombre_visible=autor_visible,
                            clave_normalizada=clave_actor,
                            metadata_original={
                                "origen": "PDF",
                                "primera_ingesta_id": str(
                                    ingesta.id
                                ),
                            },
                        )

                        self.actor_repository.agregar(
                            db,
                            actor,
                        )

                        actores_cache[
                            clave_actor
                        ] = actor

                        actores_creados += 1

                # --------------------------------------------
                # Firma de observación
                # --------------------------------------------

                texto_original = self._sanitizar_texto_bd(
                    registro.get("texto_original")
                )

                fecha_visible = self._sanitizar_texto_bd(
                    registro.get("fecha_visible")
                )

                responde_a_visible = self._sanitizar_texto_bd(
                    registro.get("responde_a")
                )

                # --------------------------------------------
                # Identidad técnica dentro de esta Ingesta
                # --------------------------------------------

                if numero in indices_importados:
                    contenidos_omitidos += 1
                    continue

                # --------------------------------------------
                # Tipo
                # --------------------------------------------

                tipo_raw = registro.get(
                    "tipo_contenido"
                )

                if tipo_raw == "RESPUESTA":
                    tipo = TipoContenidoFuente.RESPUESTA
                else:
                    tipo = TipoContenidoFuente.COMENTARIO

                # --------------------------------------------
                # Confianza
                # --------------------------------------------

                confianza_raw = registro.get(
                    "confianza_extraccion"
                )

                try:
                    confianza = ConfianzaExtraccion(
                        confianza_raw
                    )
                except (ValueError, TypeError):
                    confianza = (
                        ConfianzaExtraccion.NO_DETERMINADA
                    )

                # --------------------------------------------
                # Interacciones observables
                #
                # El significado exacto del valor depende de
                # la plataforma y del tipo de contenido.
                #
                # El importador no lo interpreta:
                # preserva el valor observado por el parser.
                # --------------------------------------------

                interacciones_raw = registro.get(
                    "interacciones_visibles"
                )

                interacciones = None

                if interacciones_raw is not None:
                    interacciones = {
                        "visible_raw": interacciones_raw
                    }

                # --------------------------------------------
                # Crear Contenido
                #
                # id_externo = None:
                # el PDF no proporciona un identificador
                # verificable de plataforma por comentario.
                #
                # contenido_padre_id = None:
                # "Responde a" se conserva como evidencia
                # visible, pero todavía no fabricamos una
                # relación padre/hijo.
                # --------------------------------------------

                contenido = Contenido(
                    ingesta_id=ingesta.id,
                    contexto_id=contexto.id,
                    actor_fuente_id=(
                        actor.id
                        if actor
                        else None
                    ),
                    contenido_padre_id=None,
                    id_externo=None,
                    tipo=tipo,
                    autor_visible_original=(
                        autor_visible or None
                    ),
                    texto_original=(
                        texto_original or None
                    ),
                    responde_a_visible=(
                        responde_a_visible or None
                    ),
                    fecha_origen=None,
                    fecha_visible_original=(
                        fecha_visible or None
                    ),
                    interacciones=interacciones,
                    editado=bool(
                        registro.get("editado", False)
                    ),
                    truncado=bool(
                        registro.get("truncado", False)
                    ),
                    confianza_extraccion=confianza,
                    metadata_original=self._sanitizar_json_bd(
                        {
                            **(
                                registro.get(
                                    "metadata_original"
                                )
                                or {}
                            ),
                            "registro_importacion": numero,
                        }
                    ),
                )

                self.contenido_repository.agregar(
                    db,
                    contenido,
                )

                indices_importados.add(numero)

                contenidos_creados += 1

            # ------------------------------------------------
            # 5. Confirmar TODO junto
            # ------------------------------------------------

            db.commit()

        except Exception:

            # ------------------------------------------------
            # Si falla cualquier fila:
            #
            # actores nuevos       → rollback
            # contenidos nuevos    → rollback
            #
            # El contenido piloto anterior NO se pierde,
            # porque pertenece a una transacción ya
            # confirmada anteriormente.
            # ------------------------------------------------

            db.rollback()
            raise

        # ----------------------------------------------------
        # 6. Resultado final
        # ----------------------------------------------------

        resultado.actores_creados = actores_creados
        resultado.actores_reutilizados = len(
            actores_reutilizados
        )

        resultado.contenidos_creados = (
            contenidos_creados
        )

        resultado.contenidos_omitidos = (
            contenidos_omitidos
        )

        resultado.metadata.update(
            {
                "dry_run": False,
                "transaccion_confirmada": True,
                "contenidos_finales_ingesta": (
                    len(contenidos_existentes)
                    + contenidos_creados
                ),
            }
        )

        return resultado

