# app\services\web\pertinencia_identidad.py

"""B6.23: evaluación conservadora de identidad sobre candidatos web.

No modifica ni descarta candidatos. No utiliza métricas, IA ni consultas de búsqueda
como evidencia de identidad. Un resultado sin evidencia suficiente es AMBIGUO.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata
from typing import Iterable


@dataclass(frozen=True)
class EvaluacionIdentidad:
    estado: str  # PERTINENTE | AMBIGUO | NO_PERTINENTE
    motivos: tuple[str, ...]
    coincidencias: tuple[str, ...]
    version: str = "B6.23-identidad-2"


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", texto.casefold()))


def _contiene(texto_normalizado: str, expresion: str) -> bool:
    expresion = _normalizar(expresion)
    return bool(expresion) and f" {expresion} " in f" {texto_normalizado} "


def evaluar_identidad(
    *,
    entidad: str,
    titulo: str = "",
    descripcion: str = "",
    facetas: Iterable[str] = (),
    identidades_excluidas: Iterable[str] = (),
) -> EvaluacionIdentidad:
    """Evalúa señales textuales explícitas, sin inferir identidad por búsqueda.

    Las facetas son frases contextuales, NO evidencia obligatoria.
    Exclusiones deben ser identidades verificadas, no palabras genéricas.
    """
    texto = _normalizar(f"{titulo or ''} {descripcion or ''}")
    nombre = _normalizar(entidad)
    if not nombre:
        return EvaluacionIdentidad("AMBIGUO", ("entidad_no_definida",), ())

    excluidas = tuple(
        x for x in identidades_excluidas
        if _normalizar(x) != nombre and _contiene(texto, x)
    )
    if excluidas:
        if _contiene(texto, entidad):
            return EvaluacionIdentidad(
                "AMBIGUO", ("entidad_y_otra_identidad_mencionadas",), excluidas
            )
        return EvaluacionIdentidad(
            "NO_PERTINENTE", ("identidad_excluida_sin_entidad_objetivo",), excluidas
        )

    if not _contiene(texto, entidad):
        # Un apellido dentro de un topónimo no equivale al nombre de una persona.
        # Se exige un indicador geográfico explícito, no solo ausencia del nombre.
        partes_nombre = nombre.split()
        if len(partes_nombre) >= 2:
            apellido = re.escape(partes_nombre[-1])
            prefijos_geograficos = (
                "lomas", "villa", "ciudad", "municipio", "municipalidad",
                "provincia", "departamento", "partido", "localidad",
                "pueblo", "valle", "sierra", "sierras", "cerro", "rio",
            )
            patron_lugar = (
                r"(?:^| )(?:(?:" + "|".join(prefijos_geograficos)
                + r") de(?:l)? )" + apellido + r"(?: |$)"
            )
            if re.search(patron_lugar, texto):
                return EvaluacionIdentidad(
                    "NO_PERTINENTE", ("toponimo_no_es_identidad_personal",), ()
                )
        return EvaluacionIdentidad(
            "AMBIGUO", ("identidad_no_confirmada_en_titulo_descripcion",), ()
        )

    facetas_presentes = tuple(
        dict.fromkeys(f for f in facetas if _contiene(texto, f))
    )
    if facetas_presentes:
        return EvaluacionIdentidad(
            "PERTINENTE", ("nombre_y_contexto_explicitos",), facetas_presentes
        )

    return EvaluacionIdentidad(
        "AMBIGUO", ("nombre_coincidente_sin_contexto_suficiente",), (entidad,)
    )
