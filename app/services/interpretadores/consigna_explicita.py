# app\services\interpretadores\consigna_explicita.py
from __future__ import annotations

import re
import unicodedata

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OpcionConsigna:
    clave: str
    etiqueta: str
    alias: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ConfiguracionConsignaExplicita:
    pregunta: str
    opciones: tuple[OpcionConsigna, ...]
    version: str = "consigna_explicita_v1"


class InterpretadorConsignaExplicita:
    """
    Interpretador especializado para contextos que contienen
    una consigna explícita con opciones identificables.

    Esta primera versión:
    - no persiste resultados;
    - no modifica la evidencia;
    - no presupone representatividad estadística;
    - no contiene opciones específicas de ningún contexto;
    - debe conservar trazabilidad hacia la evidencia original.
    """

    def __init__(
        self,
        configuracion: ConfiguracionConsignaExplicita,
    ):
        self.configuracion = configuracion

    @staticmethod
    def normalizar_texto(texto: str | None) -> str:
        """
        Normalización exclusivamente técnica para comparación.

        No modifica el texto original almacenado.
        """
        if not texto:
            return ""

        texto = texto.lower().strip()

        texto = unicodedata.normalize(
            "NFD",
            texto,
        )

        texto = "".join(
            caracter
            for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )

        texto = re.sub(
            r"[^a-z0-9\s]",
            " ",
            texto,
        )

        texto = re.sub(
            r"\s+",
            " ",
            texto,
        )

        return texto.strip()

    def detectar_menciones(
        self,
        texto: str | None,
    ) -> list[str]:
        """
        Devuelve las claves de las opciones mencionadas explícitamente.

        IMPORTANTE:
        una mención NO equivale a una elección.
        """

        texto_normalizado = self.normalizar_texto(texto)

        if not texto_normalizado:
            return []

        menciones: list[str] = []

        for opcion in self.configuracion.opciones:

            expresiones = (
                opcion.etiqueta,
                *opcion.alias,
            )

            encontrada = False

            for expresion in expresiones:

                expresion_normalizada = self.normalizar_texto(
                    expresion
                )

                if not expresion_normalizada:
                    continue

                patron = (
                    r"(?<!\w)"
                    + re.escape(expresion_normalizada)
                    + r"(?!\w)"
                )

                if re.search(
                    patron,
                    texto_normalizado,
                ):
                    encontrada = True
                    break

            if encontrada:
                menciones.append(
                    opcion.clave
                )

        return menciones