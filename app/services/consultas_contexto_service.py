# app\services\consultas_contexto_service.py

from __future__ import annotations

import re

from app.models.contexto_inicial_proyecto import (
    ContextoInicialProyecto,
)
from app.models.plan_investigacion_contexto import (
    PlanInvestigacionContexto,
)
from app.services.buscador_contexto_provider import (
    ConsultaBusquedaContexto,
)


class ConsultasContextoService:
    """
    Compila un Plan de Investigación conceptual
    en consultas documentales aptas para búsqueda web.

    El Plan define QUÉ investigar.
    Este servicio traduce ese propósito a CÓMO buscarlo.

    No busca.
    No recupera documentos.
    No persiste evidencia.
    No utiliza IA.
    """

    MAX_EJES = 4
    MAX_PREGUNTAS = 4

    def construir(
        self,
        contexto: ContextoInicialProyecto,
        plan: PlanInvestigacionContexto,
    ) -> list[ConsultaBusquedaContexto]:

        objeto = contexto.objeto_analisis.strip()
        ambito = (contexto.ambito or "").strip()

        consultas: list[ConsultaBusquedaContexto] = [
            ConsultaBusquedaContexto(
                texto=self._unir(objeto, ambito),
            )
        ]

        for eje in (plan.ejes or [])[: self.MAX_EJES]:
            eje = str(eje).strip()

            if not eje:
                continue

            terminos = self._terminos_busqueda(eje)

            consultas.append(
                ConsultaBusquedaContexto(
                    texto=self._unir(
                        objeto,
                        ambito,
                        terminos,
                    ),
                    eje=eje,
                )
            )

        for pregunta in (
            plan.preguntas or []
        )[: self.MAX_PREGUNTAS]:

            pregunta = str(pregunta).strip()

            if not pregunta:
                continue

            terminos = self._terminos_busqueda(
                pregunta,
                excluir=[
                    objeto,
                    ambito,
                ],
            )

            consultas.append(
                ConsultaBusquedaContexto(
                    texto=self._unir(
                        objeto,
                        ambito,
                        terminos,
                    ),
                    pregunta=pregunta,
                )
            )

        return self._sin_duplicados(consultas)

    @staticmethod
    def _terminos_busqueda(
        texto: str,
        excluir: list[str] | None = None,
    ) -> str:

        texto = texto.lower()

        for valor in excluir or []:
            if valor:
                texto = texto.replace(
                    valor.lower(),
                    " ",
                )

        texto = re.sub(
            r"[¿?¡!.,;:()]+",
            " ",
            texto,
        )

        palabras_vacias = {
            "a",
            "al",
            "de",
            "del",
            "el",
            "en",
            "es",
            "existen",
            "ha",
            "la",
            "las",
            "lo",
            "los",
            "o",
            "por",
            "que",
            "qué",
            "respecto",
            "se",
            "sobre",
            "su",
            "sus",
            "un",
            "una",
            "y",
        }

        palabras = [
            palabra
            for palabra in texto.split()
            if palabra not in palabras_vacias
            and len(palabra) > 2
        ]

        return " ".join(palabras[:6])

    @staticmethod
    def _unir(
        *partes: str,
    ) -> str:

        return " ".join(
            parte.strip()
            for parte in partes
            if parte and parte.strip()
        )

    @staticmethod
    def _sin_duplicados(
        consultas: list[ConsultaBusquedaContexto],
    ) -> list[ConsultaBusquedaContexto]:

        resultado: list[ConsultaBusquedaContexto] = []
        vistos: set[str] = set()

        for consulta in consultas:
            clave = " ".join(
                consulta.texto.lower().split()
            )

            if clave in vistos:
                continue

            vistos.add(clave)
            resultado.append(consulta)

        return resultado