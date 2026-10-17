# app\services\adquisicion_web_publica_service.py

from __future__ import annotations

from dataclasses import dataclass

from app.services.buscador_contexto_provider import (
    ConsultaBusquedaContexto,
    ResultadoBusquedaContexto,
)
from app.services.buscador_contexto_web import (
    BuscadorContextoWeb,
)
from app.services.plan_adquisicion_observacion_digital import (
    PlanAdquisicionObservacionDigital,
)

@dataclass(frozen=True)
class ResultadoDescubrimientoWeb:
    consultas: list[ConsultaBusquedaContexto]
    resultados: list[ResultadoBusquedaContexto]


class AdquisicionWebPublicaService:
    """
    Descubrimiento web público para una ejecución de Observación Digital.

    Responsabilidades v1:
    - leer la identidad congelada del corte;
    - construir consultas deterministas;
    - buscar candidatos en la web pública;
    - eliminar URLs duplicadas.

    No interpreta contenido.
    No decide pertinencia definitiva.
    No persiste evidencia.
    No utiliza IA.
    """

    RESULTADOS_POR_CONSULTA = 10

    def __init__(self) -> None:
        self.buscador = BuscadorContextoWeb()

    def descubrir(
        self,
        plan: PlanAdquisicionObservacionDigital,
    ) -> ResultadoDescubrimientoWeb:
        consultas = self.construir_consultas_desde_plan(plan)

        resultados: list[ResultadoBusquedaContexto] = []
        urls_vistas: set[str] = set()

        for consulta in consultas:
            encontrados = self.buscador.buscar(
                consulta=consulta,
                limite=self.RESULTADOS_POR_CONSULTA,
            )

            for resultado in encontrados:
                clave = str(resultado.url).strip().lower()

                if clave in urls_vistas:
                    continue

                urls_vistas.add(clave)
                resultados.append(resultado)

        return ResultadoDescubrimientoWeb(
            consultas=consultas,
            resultados=resultados,
        )

    def construir_consultas_desde_plan(
        self,
        plan: PlanAdquisicionObservacionDigital,
    ) -> list[ConsultaBusquedaContexto]:
        identidades = self._sin_duplicados(plan.identidades)
        contextos = self._sin_duplicados(plan.contextos)
        dimensiones = self._sin_duplicados(plan.dimensiones)

        consultas: list[ConsultaBusquedaContexto] = []

        for identidad in identidades:
            identidad_citada = f'"{identidad}"'

            # 1. Prioridad: identidad vinculada al contexto.
            for contexto in contextos:
                consultas.append(
                    ConsultaBusquedaContexto(
                        texto=f"{identidad_citada} {contexto}",
                        eje="OBSERVACION_DIGITAL",
                        pregunta="Presencia pública digital contextual",
                    )
                )

            # 2. Identidad vinculada a dimensiones del Marco.
            for dimension in dimensiones:
                consultas.append(
                    ConsultaBusquedaContexto(
                        texto=f"{identidad_citada} {dimension}",
                        eje="OBSERVACION_DIGITAL",
                        pregunta="Presencia pública digital temática",
                    )
                )

            # 3. Búsqueda general complementaria.
            consultas.append(
                ConsultaBusquedaContexto(
                    texto=identidad_citada,
                    eje="OBSERVACION_DIGITAL",
                    pregunta="Presencia pública digital",
                )
            )

        return consultas
    
    @staticmethod
    def _sin_duplicados(
        valores: list[str],
    ) -> list[str]:
        resultado: list[str] = []
        vistos: set[str] = set()

        for valor in valores:
            clave = " ".join(
                valor.casefold().split()
            )

            if not clave or clave in vistos:
                continue

            vistos.add(clave)
            resultado.append(valor)

        return resultado