# app\adquisicion_social\contrato_evidencias.py

"""Contrato común para evidencias procedentes de distintas fuentes.

No ejecuta IA, no persiste información y no interpreta sentimientos.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class EvidenciaAdquirida:
    fuente: str
    formato: str
    contenido: str | None = None
    autor: str | None = None
    fecha: str | None = None
    identificador_origen: str | None = None
    multimedia: list[dict[str, Any]] = field(default_factory=list)
    atributos: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResultadoAdquisicion:
    plataforma: str
    formato: str
    url_origen: str | None = None
    titulo: str | None = None
    fecha_publicacion: str | None = None
    contenido_principal: dict[str, Any] = field(default_factory=dict)
    evidencias: list[EvidenciaAdquirida] = field(default_factory=list)
    metricas: dict[str, Any] = field(default_factory=dict)
    cobertura: str = "NO_VERIFICADA"
    advertencias: list[str] = field(default_factory=list)

    def como_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalizar_facebook(resultado: dict[str, Any]) -> ResultadoAdquisicion:
    """Adapta el extractor Facebook existente sin modificarlo."""
    if resultado.get("plataforma") != "FACEBOOK":
        raise ValueError("El resultado no corresponde al extractor Facebook.")

    evidencias = [
        EvidenciaAdquirida(
            fuente="FACEBOOK",
            formato="COMENTARIO",
            contenido=comentario.get("texto"),
            autor=comentario.get("autor"),
            fecha=comentario.get("fecha"),
            identificador_origen=comentario.get("id_estable"),
            multimedia=comentario.get("multimedia") or [],
            atributos={
                "editado_visible": comentario.get("editado_visible", False),
            },
        )
        for comentario in resultado.get("comentarios_visibles", [])
    ]

    return ResultadoAdquisicion(
        plataforma="FACEBOOK",
        formato=resultado.get("formato", "MHTML"),
        url_origen=resultado.get("url_origen"),
        titulo=resultado.get("titulo"),
        fecha_publicacion=resultado.get("fecha_publicacion"),
        contenido_principal=resultado.get("contenido_publicacion") or {},
        evidencias=evidencias,
        metricas=resultado.get("metricas") or {},
        cobertura=resultado.get("cobertura", "NO_VERIFICADA"),
        advertencias=resultado.get("advertencias") or [],
    )

def adquirir_facebook_mhtml(ruta: str | Path) -> ResultadoAdquisicion:
    """Extrae y normaliza una captura Facebook MHTML."""
    from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml

    return normalizar_facebook(leer_facebook_mhtml(Path(ruta)))  