"""Extracción conservadora de metadatos de publicaciones públicas Facebook.

No navega, no usa credenciales, no ejecuta IA y no persiste contenido.
El llamador entrega HTML obtenido por un mecanismo permitido y auditable.
"""
from __future__ import annotations

import re

from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class PublicacionFacebookPublica:
    plataforma: str
    url: str
    identidad_publicacion: str | None
    titulo: str | None
    descripcion: str | None
    autor: str | None
    publicado_en: str | None
    me_gusta: int | None
    comentarios: int | None
    compartidos: int | None
    recuperado_en: str
    fuente: str
    estado: str


class ExtractorFacebookPublico:
    DOMINIOS = frozenset({
        'facebook.com', 'www.facebook.com', 'm.facebook.com',
        'web.facebook.com', 'mbasic.facebook.com', 'fb.watch',
    })
    @staticmethod
    def _id_publicacion(valor: str) -> str | None:
        valor = str(valor or "").strip()

        if re.fullmatch(r"[0-9]+", valor):
            return valor

        if re.fullmatch(r"pfbid[A-Za-z0-9]+", valor):
            return valor

        return None

    @classmethod
    def identificar_publicacion(cls, url: str) -> str | None:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

        if parsed.scheme != "https" or host not in cls.DOMINIOS:
            return None

        segmentos = [s for s in parsed.path.split("/") if s]
        parametros = parse_qs(parsed.query)

        if host == "fb.watch":
            return None

        # Reels y videos con identificador numérico.
        if (
            len(segmentos) >= 2
            and segmentos[0] in {"reel", "videos"}
            and segmentos[1].isdigit()
        ):
            return f"FACEBOOK:{segmentos[1]}"

        # Videos bajo /pagina/videos/ID o /pagina/videos/slug/ID.
        if "videos" in segmentos:
            pos = segmentos.index("videos")
            posteriores = segmentos[pos + 1:]

            if len(posteriores) in (1, 2) and posteriores[-1].isdigit():
                return f"FACEBOOK:{posteriores[-1]}"

        # Formato Watch.
        if segmentos and segmentos[0] == "watch":
            valor = parametros.get("v", [""])[0]
            return f"FACEBOOK:{valor}" if valor.isdigit() else None

        # Permalink: admite identificadores numéricos y pfbid.
        if "story_fbid" in parametros:
            valor = parametros["story_fbid"][0]
            identidad = cls._id_publicacion(valor)
            return f"FACEBOOK:{identidad}" if identidad else None

        # Publicaciones de páginas y perfiles.
        if "posts" in segmentos:
            posicion = segmentos.index("posts")
            posteriores = segmentos[posicion + 1:]

            if len(posteriores) in (1, 2):
                identidad = cls._id_publicacion(posteriores[-1])
                return f"FACEBOOK:{identidad}" if identidad else None

        return None


    @classmethod
    def extraer(cls, url: str, html: str) -> PublicacionFacebookPublica:
        parsed = urlparse(url)
        if parsed.scheme != 'https' or (parsed.hostname or '').lower() not in cls.DOMINIOS:
            raise ValueError('La URL no pertenece a un dominio Facebook permitido mediante HTTPS.')
        soup = BeautifulSoup(html, 'html.parser')

        def meta(*nombres: str) -> str | None:
            for nombre in nombres:
                for atributo in ('property', 'name'):
                    elemento = soup.find('meta', attrs={atributo: nombre})
                    if elemento and elemento.get('content'):
                        return str(elemento['content']).strip()
            return None

        titulo = meta('og:title')
        descripcion = meta('og:description', 'description')
        autor = meta('article:author')
        publicado_en = meta('article:published_time')
        # Open Graph no garantiza contadores públicos. Nunca convertir su ausencia en cero.
        # Una página de login o bloqueo no constituye evidencia recuperada.
        disponible = bool(titulo or descripcion)
        return PublicacionFacebookPublica(
            plataforma='FACEBOOK', url=url,
            identidad_publicacion=cls.identificar_publicacion(url),
            titulo=titulo, descripcion=descripcion, autor=autor,
            publicado_en=publicado_en, me_gusta=None, comentarios=None,
            compartidos=None, recuperado_en=datetime.now(timezone.utc).isoformat(),
            fuente='OPEN_GRAPH', estado='PARCIAL' if disponible else 'SIN_METADATOS',
        )
