"""B6.23: evidencia contextual y relaciones explícitas en candidatos descubiertos.

No consulta redes ni acredita titularidad de perfiles. No usa métricas para identidad.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlparse


VERSION = "B6.23-relaciones-1"


def normalizar(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto or "")
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in s if not unicodedata.combining(c)).casefold()))


def contiene(texto: str, frase: str) -> bool:
    f = normalizar(frase)
    return bool(f) and f" {f} " in f" {normalizar(texto)} "


# Grupos de indicios semánticos generales, no asociados a una persona particular.
# Una coincidencia aislada sin el nombre completo NO acredita identidad.
FACETAS = {
    "POLITICA": ("candidato", "candidata", "candidatura", "intendente", "intendenta", "elecciones", "concejal"),
    "GESTION_PUBLICA": ("secretario", "secretaria", "turismo", "cultura", "municipalidad", "comuna", "gestion"),
    "MUSICA": ("musico", "musica", "folclore", "folklore", "folk", "cantante", "guitarra", "festival", "pena", "peña", "recital", "artista"),
}


def facetas_en(texto: str, consulta: str) -> tuple[str, ...]:
    """Intersección de grupos temáticos presentes en consulta y resultado."""
    resultado = []
    for grupo, terminos in FACETAS.items():
        if any(contiene(consulta, t) for t in terminos) and any(contiene(texto, t) for t in terminos):
            resultado.append(grupo)
    return tuple(resultado)


def contextos_en(texto: str, contextos: tuple[str, ...]) -> tuple[str, ...]:
    """Detecta topónimos y frases expresas, sin convertir términos genéricos en prueba."""
    encontrados = []
    for contexto in contextos:
        if contiene(texto, contexto):
            encontrados.append(contexto)
            continue
        # En frases compuestas, rescatar topónimos explícitos con dos o más palabras.
        palabras = normalizar(contexto).split()
        for i in range(len(palabras) - 1):
            fragmento = " ".join(palabras[i:i+2])
            if fragmento not in {"de turismo", "de cultura", "a intendente", "en cordoba"} and contiene(texto, fragmento):
                encontrados.append(fragmento)
                break
    return tuple(dict.fromkeys(encontrados))


def relaciones_explicitas(nombre: str, candidatos: list[dict]) -> list[dict]:
    """Conserva documentos que mencionan nombre completo y una faceta.

    NO infiere que un nombre artístico, canal o usuario social sea propiedad de la persona.
    """
    hallazgos = []
    for item in candidatos:
        titulo = str(item.get("titulo") or "")
        descripcion = str(item.get("descripcion") or "")
        texto = f"{titulo} {descripcion}"
        if not contiene(texto, nombre):
            continue
        grupos = tuple(g for g, ts in FACETAS.items() if any(contiene(texto, t) for t in ts))
        if not grupos:
            continue
        url = str(item.get("url") or "")
        if urlparse(url).scheme not in ("http", "https"):
            continue
        hallazgos.append({"url": url, "nombre": nombre, "facetas": list(grupos),
                          "evidencia": "TITULO_DESCRIPCION", "verificacion": "PENDIENTE_CONTENIDO",
                          "version": VERSION})
    return hallazgos
