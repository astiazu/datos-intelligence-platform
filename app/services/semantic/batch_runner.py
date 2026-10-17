# app/services/semantic/batch_runner.py

from __future__ import annotations

from dataclasses import dataclass
import time
from uuid import UUID

from app.schemas.entrada_semantica import EntradaSemantica
from app.schemas.resultado_semantico import ResultadoSemanticoV1
from app.schemas.clasificacion_observatorio import (
    ClasificacionObservatorio,
    validar_cobertura_clasificacion,
)
from app.services.semantic.base import SemanticBackend



@dataclass
class ResultadoLoteSemantico:
    numero_lote: int
    total_lotes: int
    contenidos: int
    contenido_ids: list[str]
    resultado: ResultadoSemanticoV1 | None
    error: str | None = None
    clasificacion_observatorio: ClasificacionObservatorio | None = None


@dataclass
class ResultadoClasificacionesObservatorio:
    estado: str
    clasificacion: ClasificacionObservatorio
    total_esperados: int
    total_clasificados: int
    contenido_ids_clasificados: list[str]
    contenido_ids_pendientes: list[str]
    lotes_fallidos: list[int]

class SemanticBatchRunner:
    """
    Ejecuta un SemanticBackend sobre un corpus dividido en lotes.

    Responsabilidades:
    - dividir la EntradaSemantica;
    - conservar trazabilidad de los contenidos de cada lote;
    - ejecutar cada lote independientemente;
    - devolver resultados parciales.

    NO consolida hallazgos.
    NO persiste resultados.
    NO conoce proveedores concretos.
    """

    def __init__(
        self,
        backend: SemanticBackend,
        tamano_lote: int = 25,
    ) -> None:
        if tamano_lote <= 0:
            raise ValueError(
                "tamano_lote debe ser mayor que cero."
            )

        self._backend = backend
        self._tamano_lote = tamano_lote


    def ejecutar(
        self,
        entrada: EntradaSemantica,
        *,
        modo_observatorio: bool = False,
    ) -> list[ResultadoLoteSemantico]:


        if modo_observatorio:
            if (
                (entrada.contexto.metadata or {}).get("modo_analisis")
                != "OBSERVATORIO_DIGITAL"
            ):
                raise ValueError(
                    "El modo Observatorio requiere un contexto "
                    "OBSERVATORIO_DIGITAL."
                )

            if not callable(
                getattr(self._backend, "analizar_observatorio", None)
            ):
                raise ValueError(
                    "El backend no implementa analizar_observatorio."
                )

        contenidos = entrada.contenidos

        if not contenidos:
            raise ValueError(
                "EntradaSemantica no contiene evidencias para analizar."
            )

        lotes = [
            contenidos[indice:indice + self._tamano_lote]
            for indice in range(
                0,
                len(contenidos),
                self._tamano_lote,
            )
        ]

        resultados: list[ResultadoLoteSemantico] = []

        total_lotes = len(lotes)

        for indice, contenidos_lote in enumerate(
            lotes,
            start=1,
        ):
            entrada_lote = EntradaSemantica(
                ingesta_id=entrada.ingesta_id,
                fecha_captura=entrada.fecha_captura,
                contexto=entrada.contexto,
                contenidos=contenidos_lote,
            )

            print(
                f"Analizando lote {indice}/{total_lotes} "
                f"({len(contenidos_lote)} contenidos)..."
            )

            max_intentos = 3
            resultado = None
            clasificacion_observatorio = None
            ultimo_error: Exception | None = None

            for intento in range(1, max_intentos + 1):
                try:

                    if modo_observatorio:
                        (
                            resultado,
                            clasificacion_observatorio,
                        ) = self._backend.analizar_observatorio(
                            entrada_lote
                        )
                        if clasificacion_observatorio is None:
                            raise ValueError(
                                "El backend no devolvió clasificaciones "
                                "del Observatorio."
                            )
                    else:
                        resultado = self._backend.analizar(
                            entrada_lote
                        )

                    ultimo_error = None
                    break

                except Exception as exc:
                    resultado = None
                    clasificacion_observatorio = None
                    ultimo_error = exc

                    print(
                        f"Lote {indice}/{total_lotes} - "
                        f"intento {intento}/{max_intentos} fallido: "
                        f"{type(exc).__name__}: {exc}"
                    )

                    if intento < max_intentos:
                        espera = 2 ** intento

                        print(
                            f"Reintentando lote {indice}/{total_lotes} "
                            f"en {espera} segundos..."
                        )

                        time.sleep(espera)

            if resultado is not None:
                resultados.append(
                    ResultadoLoteSemantico(
                        numero_lote=indice,
                        total_lotes=total_lotes,
                        contenidos=len(contenidos_lote),
                        contenido_ids=[
                            str(contenido.contenido_id)
                            for contenido in contenidos_lote
                        ],
                        resultado=resultado,
                        error=None,
                        clasificacion_observatorio=clasificacion_observatorio,
                    )
                )

                print(
                    f"Lote {indice}/{total_lotes} completado."
                )

            else:
                resultados.append(
                    ResultadoLoteSemantico(
                        numero_lote=indice,
                        total_lotes=total_lotes,
                        contenidos=len(contenidos_lote),
                        contenido_ids=[
                            str(contenido.contenido_id)
                            for contenido in contenidos_lote
                        ],
                        resultado=None,
                        error=(
                            str(ultimo_error)
                            if ultimo_error is not None
                            else "Error semántico desconocido."
                        ),
                    )
                )

                print(
                    f"Lote {indice}/{total_lotes} pendiente "
                    f"después de {max_intentos} intentos."
                )

        return resultados


def reunir_clasificaciones_observatorio(
    lotes: list[ResultadoLoteSemantico],
    ids_esperados: set[UUID],
) -> ResultadoClasificacionesObservatorio:
    """
    Reúne clasificaciones individuales del Observatorio.

    No consolida hallazgos semánticos.
    No llama a Gemini.
    No persiste información.

    Rechaza inconsistencias de identificadores.
    Conserva resultados válidos ante fallos de otros lotes.
    """
    if not ids_esperados:
        raise ValueError(
            "Se requieren identificadores esperados."
        )

    clasificaciones = []
    ids_clasificados: set[UUID] = set()
    ids_asignados: set[UUID] = set()
    lotes_fallidos: list[int] = []

    for lote in lotes:
        ids_lote = [
            UUID(contenido_id)
            for contenido_id in lote.contenido_ids
        ]
        conjunto_lote = set(ids_lote)

        if len(ids_lote) != len(conjunto_lote):
            raise ValueError(
                f"El lote {lote.numero_lote} contiene IDs duplicados."
            )

        if not conjunto_lote.issubset(ids_esperados):
            raise ValueError(
                f"El lote {lote.numero_lote} contiene IDs desconocidos."
            )

        if ids_asignados.intersection(conjunto_lote):
            raise ValueError(
                "Existen contenidos asignados a más de un lote."
            )

        ids_asignados.update(conjunto_lote)

        if lote.resultado is None:
            if lote.clasificacion_observatorio is not None:
                raise ValueError(
                    f"El lote {lote.numero_lote} tiene clasificaciones "
                    "sin resultado semántico."
                )

            lotes_fallidos.append(lote.numero_lote)
            continue

        if lote.clasificacion_observatorio is None:
            raise ValueError(
                f"El lote {lote.numero_lote} no contiene "
                "clasificaciones del Observatorio."
            )

        validar_cobertura_clasificacion(
            lote.clasificacion_observatorio,
            conjunto_lote,
        )

        clasificaciones.extend(
            lote.clasificacion_observatorio.clasificaciones
        )
        ids_clasificados.update(conjunto_lote)

    pendientes = ids_esperados - ids_clasificados

    clasificacion_reunida = ClasificacionObservatorio(
        clasificaciones=clasificaciones
    )

    if not ids_clasificados:
        estado = "FALLIDO"
    elif pendientes:
        estado = "PARCIAL"
    else:
        estado = "COMPLETO"

    return ResultadoClasificacionesObservatorio(
        estado=estado,
        clasificacion=clasificacion_reunida,
        total_esperados=len(ids_esperados),
        total_clasificados=len(ids_clasificados),
        contenido_ids_clasificados=sorted(
            str(identificador)
            for identificador in ids_clasificados
        ),
        contenido_ids_pendientes=sorted(
            str(identificador)
            for identificador in pendientes
        ),
        lotes_fallidos=lotes_fallidos,
    )
