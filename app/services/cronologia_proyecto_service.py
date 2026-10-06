# app\services\cronologia_proyecto_service.py

from uuid import UUID
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.escucha_contexto_repository import (
    EscuchaContextoRepository,
)
from app.repositories.escucha_repository import (
    EscuchaRepository,
)
from app.repositories.ingesta_repository import (
    IngestaRepository,
)
from app.repositories.proyecto_repository import (
    ProyectoRepository,
)
from app.schemas.cronologia_proyecto import (
    CorteCronologiaProyecto,
    CronologiaProyecto,
)
from app.services.resultado_semantico_service import (
    ResultadoSemanticoService,
)
from app.models.resultado_semantico import ResultadoSemantico

class CronologiaProyectoService:
    """
    Reconstruye la cronología observable de un Proyecto
    utilizando exclusivamente información ya persistida.

    No crea ni modifica datos.
    No reingiere contenidos.
    No recalcula análisis semánticos.
    """

    def __init__(self):
        self.proyecto_repository = ProyectoRepository()
        self.contexto_inicial_repository = (
            ContextoInicialProyectoRepository()
        )
        self.escucha_repository = EscuchaRepository()
        self.escucha_contexto_repository = (
            EscuchaContextoRepository()
        )
        self.ingesta_repository = IngestaRepository()

    def reconstruir(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> CronologiaProyecto:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        cortes: list[CorteCronologiaProyecto] = []

        # =====================================================
        # T0 · LÍNEA BASE DEL PROYECTO
        # =====================================================

        contexto_inicial = (
            self.contexto_inicial_repository
            .obtener_actual_por_proyecto(
                db,
                proyecto_id,
            )
        )

        if contexto_inicial:
            cortes.append(
                CorteCronologiaProyecto(
                    etiqueta="T0",
                    tipo="CONTEXTO_INICIAL",
                    fecha_referencia=contexto_inicial.creado_en,
                    contexto_inicial_id=contexto_inicial.id,
                    estado=contexto_inicial.estado,
                )
            )

        # =====================================================
        # INGESTAS DE TODAS LAS ESCUCHAS DEL PROYECTO
        # =====================================================

        escuchas = self.escucha_repository.listar_por_proyecto(
            db,
            proyecto_id,
        )

        capturas = []

        for escucha in escuchas:
            relaciones = (
                self.escucha_contexto_repository
                .listar_por_escucha(
                    db,
                    escucha.id,
                )
            )

            for relacion in relaciones:
                contexto = relacion.contexto

                ingestas = (
                    self.ingesta_repository
                    .listar_por_contexto(
                        db,
                        contexto.id,
                    )
                )

                for ingesta in ingestas:
                    resultado = (
                        ResultadoSemanticoService.obtener_ultimo(
                            db,
                            ingesta.id,
                        )
                    )

                    capturas.append(
                        {
                            "fecha": ingesta.fecha_captura,
                            "escucha": escucha,
                            "contexto": contexto,
                            "ingesta": ingesta,
                            "resultado": resultado,
                        }
                    )

        # La numeración T1...Tn pertenece al Proyecto,
        # no a una fuente individual.
        capturas.sort(
            key=lambda item: item["fecha"]
        )

        for posicion, captura in enumerate(
            capturas,
            start=1,
        ):
            escucha = captura["escucha"]
            contexto = captura["contexto"]
            ingesta = captura["ingesta"]
            resultado = captura["resultado"]

            cortes.append(
                CorteCronologiaProyecto(
                    etiqueta=f"T{posicion}",
                    tipo="INGESTA_ESCUCHA",
                    fecha_referencia=ingesta.fecha_captura,
                    escucha_id=escucha.id,
                    escucha_nombre=escucha.nombre,
                    contexto_fuente_id=contexto.id,
                    contexto_fuente_titulo=contexto.titulo,
                    ingesta_id=ingesta.id,
                    cantidad_registros=ingesta.cantidad_registros,
                    resultado_semantico_id=(
                        resultado.id
                        if resultado
                        else None
                    ),
                    resultado_semantico_estado=(
                        resultado.estado
                        if resultado
                        else None
                    ),
                    estado=str(
                        getattr(
                            ingesta.estado,
                            "value",
                            ingesta.estado,
                        )
                    ),
                )
            )

        return CronologiaProyecto(
            proyecto_id=proyecto.id,
            proyecto_nombre=proyecto.nombre,
            marco_analisis=proyecto.marco_analisis,
            cantidad_cortes=len(cortes),
            cortes=cortes,
        )

    def preparar_lectura_evolutiva(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> dict[str, Any]:
        """
        Prepara los cortes ya analizados de un Proyecto para
        su posterior interpretación evolutiva.

        No modifica datos.
        No reanaliza contenidos.
        No ejecuta inferencia.
        No persiste una nueva interpretación.
        """

        cronologia = self.reconstruir(
            db,
            proyecto_id,
        )

        contexto_inicial = (
            self.contexto_inicial_repository
            .obtener_actual_por_proyecto(
                db,
                proyecto_id,
            )
        )

        cortes: list[dict[str, Any]] = []

        # =====================================================
        # T0 · ESTADO INICIAL DEL CONOCIMIENTO
        # =====================================================

        if contexto_inicial:
            cortes.append(
                {
                    "etiqueta": "T0",
                    "tipo": "CONTEXTO_INICIAL",
                    "fecha_referencia": (
                        contexto_inicial.creado_en
                    ),
                    "estado": contexto_inicial.estado,
                    "informe_estructurado": (
                        contexto_inicial.informe_estructurado
                    ),
                }
            )

        # =====================================================
        # T1...TN · RESULTADOS SEMÁNTICOS YA PERSISTIDOS
        # =====================================================

        for corte in cronologia.cortes:
            if corte.tipo != "INGESTA_ESCUCHA":
                continue

            if corte.resultado_semantico_id is None:
                continue

            resultado = db.get(
                ResultadoSemantico,
                corte.resultado_semantico_id,
            )

            if resultado is None:
                continue

            cortes.append(
                {
                    "etiqueta": corte.etiqueta,
                    "tipo": corte.tipo,
                    "fecha_referencia": (
                        corte.fecha_referencia
                    ),
                    "escucha_id": corte.escucha_id,
                    "escucha_nombre": corte.escucha_nombre,
                    "contexto_fuente_id": (
                        corte.contexto_fuente_id
                    ),
                    "contexto_fuente_titulo": (
                        corte.contexto_fuente_titulo
                    ),
                    "ingesta_id": corte.ingesta_id,
                    "cantidad_registros": (
                        corte.cantidad_registros
                    ),
                    "resultado_semantico_id": resultado.id,
                    "resultado_semantico": resultado.resultado,
                }
            )

        return {
            "proyecto_id": cronologia.proyecto_id,
            "proyecto_nombre": cronologia.proyecto_nombre,
            "marco_analisis": cronologia.marco_analisis,
            "cantidad_cortes": len(cortes),
            "cortes": cortes,
        }    