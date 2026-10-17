
# app/services/web/extractor_metadatos.py

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class MetadatosWeb:
    publicado_en: datetime | None = None


class ExtractorMetadatosWeb:
    """
    Extrae fechas de publicación verificables desde HTML.

    No descarga, no interpreta semánticamente
    y no persiste información.
    """

    MESES = {
        "enero": 1, "febrero": 2, "marzo": 3,
        "abril": 4, "mayo": 5, "junio": 6,
        "julio": 7, "agosto": 8, "septiembre": 9,
        "setiembre": 9, "octubre": 10,
        "noviembre": 11, "diciembre": 12,
    }

    SELECTORES_FECHA = (
        "article time[datetime], "
        "main time[datetime], "
        "time[itemprop='datePublished'], "
        "[itemprop='datePublished'], "
        "[class*='published-date'], "
        "[class*='publication-date'], "
        "[class*='post-date'], "
        "[class*='entry-date'], "
        "[class*='article-date'], "
        "[class*='fecha-publicacion'], "
        "[class*='fecha-noticia'], "
        "[class*='fecha-publicada'], "
        ".published, .date"
    )

    def extraer(
        self,
        soup: BeautifulSoup,
    ) -> MetadatosWeb:
        return MetadatosWeb(
            publicado_en=self._extraer_fecha_publicacion(soup)
        )

    @classmethod
    def _parsear_fecha(cls, valor: str | None) -> datetime | None:
        if not valor:
            return None

        texto = str(valor).strip()
        if not texto:
            return None

        # Fechas ISO 8601.
        try:
            fecha = datetime.fromisoformat(
                texto.replace("Z", "+00:00")
            )
            return (
                fecha if fecha.tzinfo
                else fecha.replace(tzinfo=timezone.utc)
            )
        except ValueError:
            pass

        # Fechas numéricas: día/mes/año (uso argentino).
        patron_numerico = (
            r"(?<!\d)(\d{1,2})[/-](\d{1,2})"
            r"[/-](\d{4})(?!\d)"
        )
        coincidencia = re.search(patron_numerico, texto)

        if coincidencia:
            dia, mes, anio = map(int, coincidencia.groups())
            try:
                return datetime(
                    anio, mes, dia, tzinfo=timezone.utc
                )
            except ValueError:
                return None

        # Ejemplos: 8 octubre 2026;
        # 8 de octubre de 2026.
        patron_espanol = (
            r"(?<!\d)(\d{1,2})\s+"
            r"(?:de\s+)?([a-záéíóú]+)\s+"
            r"(?:de\s+)?(\d{4})(?!\d)"
        )
        coincidencia = re.search(
            patron_espanol,
            texto.lower(),
        )

        if coincidencia:
            dia_texto, mes_texto, anio_texto = (
                coincidencia.groups()
            )
            mes = cls.MESES.get(mes_texto)

            if mes:
                try:
                    return datetime(
                        int(anio_texto),
                        mes,
                        int(dia_texto),
                        tzinfo=timezone.utc,
                    )
                except ValueError:
                    return None

        return None

    @classmethod
    def _fecha_json_ld(cls, soup: BeautifulSoup) -> datetime | None:
        def recorrer(objeto):
            if isinstance(objeto, list):
                for elemento in objeto:
                    resultado = recorrer(elemento)
                    if resultado:
                        return resultado
                return None

            if not isinstance(objeto, dict):
                return None

            tipos = objeto.get("@type", [])
            if isinstance(tipos, str):
                tipos = [tipos]

            tipos_validos = {
                "Article",
                "NewsArticle",
                "BlogPosting",
                "ReportageNewsArticle",
                "SocialMediaPosting",
            }

            if any(
                str(tipo).split("/")[-1] in tipos_validos
                for tipo in tipos
            ):
                fecha = cls._parsear_fecha(
                    objeto.get("datePublished")
                )
                if fecha:
                    return fecha

            # Recorrer estructuras de JSON-LD,
            # sin asumir que dateModified es publicación.
            for clave in ("@graph", "mainEntity", "mainEntityOfPage"):
                if clave in objeto:
                    resultado = recorrer(objeto[clave])
                    if resultado:
                        return resultado

            return None

        for script in soup.find_all(
            "script", attrs={"type": "application/ld+json"}
        ):
            try:
                datos = json.loads(script.string or script.get_text())
            except (ValueError, TypeError):
                continue

            fecha = recorrer(datos)
            if fecha:
                return fecha

        return None

    @classmethod
    def _extraer_fecha_publicacion(
        cls,
        soup: BeautifulSoup,
    ) -> datetime | None:
        # 1. Metadatos explícitos de publicación.
        propiedades = {
            "article:published_time",
            "datepublished",
            "pubdate",
            "publishdate",
            "publish_date",
            "dc.date.issued",
            "citation_publication_date",
        }

        for meta in soup.find_all("meta"):
            identificador = (
                meta.get("property")
                or meta.get("name")
                or meta.get("itemprop")
                or ""
            ).strip().lower()

            if identificador not in propiedades:
                continue

            fecha = cls._parsear_fecha(
                meta.get("content")
            )
            if fecha:
                return fecha

        # 2. Datos estructurados de artículos.
        fecha = cls._fecha_json_ld(soup)
        if fecha:
            return fecha

        # 3. HTML visible o atributos de elementos
        # identificados como fecha de publicación.
        for elemento in soup.select(cls.SELECTORES_FECHA):
            for atributo in (
                "datetime",
                "content",
                "data-date",
                "data-datetime",
                "title",
            ):
                fecha = cls._parsear_fecha(
                    elemento.get(atributo)
                )
                if fecha:
                    return fecha

            fecha = cls._parsear_fecha(
                elemento.get_text(" ", strip=True)
            )
            if fecha:
                return fecha

        return None
