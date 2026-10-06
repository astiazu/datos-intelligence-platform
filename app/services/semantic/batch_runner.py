# app/services/semantic/batch_runner.py

from __future__ import annotations

from dataclasses import dataclass
import time
from app.schemas.entrada_semantica import EntradaSemantica
from app.schemas.resultado_semantico import ResultadoSemanticoV1
from app.services.semantic.base import SemanticBackend


@dataclass
class ResultadoLoteSemantico:
    numero_lote: int
    total_lotes: int
    contenidos: int
    contenido_ids: list[str]
    resultado: ResultadoSemanticoV1 | None
    error: str | None = None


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
    ) -> list[ResultadoLoteSemantico]:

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
            ultimo_error: Exception | None = None

            for intento in range(1, max_intentos + 1):
                try:
                    resultado = self._backend.analizar(
                        entrada_lote
                    )
                    ultimo_error = None
                    break

                except Exception as exc:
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