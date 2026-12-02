# app\services\web\extractor_metricas_sociales.py

from __future__ import annotations
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse
from bs4 import BeautifulSoup

@dataclass(frozen=True)
class MetricasSocialesPublicas:
    plataforma: str
    autor: str | None
    descripcion: str | None
    publicado_en: datetime | None
    me_gusta: int | None
    comentarios: int | None
    imagen_url: str | None
    me_gusta_aproximado: bool = False
    recuperado_en: datetime | None = None
    fuente: str = "OPEN_GRAPH"
    autor_identificador: str | None = None
    autor_procedencia: str | None = None
    identidad_verificada: bool = False
    metricas_atribuibles: bool = False
    verificacion_identidad_tecnica: dict | None = None

class ExtractorMetricasSociales:
    @staticmethod
    def identificar_publicacion(url: str) -> str | None:
        try:
            p = urlparse(url)

            if p.scheme != "https":
                return None

            if (p.hostname or "").lower() not in {
                "instagram.com",
                "www.instagram.com",
            }:
                return None

            if p.username or p.password:
                return None

            if p.port not in (None, 443):
                return None

            coincidencia = re.fullmatch(
                r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)/?",
                p.path,
            )

            if not coincidencia:
                return None

            return f"INSTAGRAM:{coincidencia.group(1)}"

        except (ValueError, TypeError):
            return None

    @staticmethod
    def _meta(soup: BeautifulSoup, prop: str) -> str | None:
        el = soup.find("meta", attrs={"property": prop})
        return str(el.get("content")).strip() if el and el.get("content") else None

    @classmethod
    def verificar_identidad_publicacion(
        cls,
        url: str,
        soup: BeautifulSoup,
    ) -> dict:

        solicitada = cls.identificar_publicacion(url)

        referencias = []

        for elemento in soup.find_all(
            "meta",
            attrs={"property": "og:url"},
        ):
            valor = str(
                elemento.get("content") or ""
            ).strip()

            if valor:
                referencias.append({
                    "tipo": "og:url",
                    "url": valor,
                    "identificador": (
                        cls.identificar_publicacion(valor)
                    ),
                })

        for elemento in soup.find_all(
            "link",
            rel="canonical",
        ):
            valor = str(
                elemento.get("href") or ""
            ).strip()

            if valor:
                referencias.append({
                    "tipo": "canonical",
                    "url": valor,
                    "identificador": (
                        cls.identificar_publicacion(valor)
                    ),
                })

        coincidente = (
            bool(solicitada)
            and bool(referencias)
            and all(
                referencia["identificador"] == solicitada
                for referencia in referencias
            )
        )

        if not solicitada:
            estado = "URL_SOLICITADA_NO_IDENTIFICABLE"

        elif not referencias:
            estado = "SIN_IDENTIDAD_DOCUMENTAL"

        elif coincidente:
            estado = "IDENTIDAD_CANONICA_HTML_COINCIDENTE"

        else:
            estado = "IDENTIDAD_DOCUMENTAL_NO_COINCIDENTE"

        return {
            "solicitada": solicitada,
            "recuperada": (
                solicitada if coincidente else None
            ),
            "metodo": "INSTAGRAM_OG_URL_CANONICAL",
            "estado": estado,
            "coincidente": coincidente,
            "referencias": referencias,
        }

    @staticmethod
    def _cantidad(texto: str, patron: str) -> int | None:
        m = re.search(patron, texto, re.I)
        if not m:
            return None
        literal = m.group(1).strip().replace("\u00a0", " ").replace("\u202f", " ").replace(" ", "")
        unidad = (m.group(2) or "").lower()
        try:
            if unidad:
                # Con unidad, 3,1 mil / 3.1k son decimales; 1.234 mil es agrupación.
                if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", literal):
                    numero = float(literal.replace(".", "").replace(",", ""))
                else:
                    numero = float(literal.replace(",", "."))
                factor = 1_000_000 if unidad in {"m", "millones", "million"} else 1_000
                return round(numero * factor)
            if not re.fullmatch(r"\d+|\d{1,3}(?:[.,]\d{3})+", literal):
                return None
            return int(literal.replace(".", "").replace(",", ""))
        except ValueError:
            return None

    def extraer(self, url: str, html: str) -> MetricasSocialesPublicas:
        soup = BeautifulSoup(html, "html.parser")
        verificacion = (
            self.verificar_identidad_publicacion(
                url,
                soup,
            )
        )
        desc = self._meta(soup, "og:description") or ""
        titulo = self._meta(soup, "og:title")
        imagen = self._meta(soup, "og:image")

        twitter = soup.find("meta", attrs={"name": "twitter:title"})
        titulo_twitter = (
            str(twitter.get("content") or "").strip()
            if twitter else ""
        )

        autor = None
        publicado = None
        descripcion = None

        # Formato actual de Instagram:
        # Texto de publicación - @usuario on October 24, 2026
        patron_actual = (
            r"\s+-\s+@([A-Za-z0-9._]{1,30})"
            r"\s+on\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})"
            r"\s*:?\s*$"
        )

        m = re.search(patron_actual, desc, re.I)

        if m:
            autor = m.group(1)
            descripcion = desc[:m.start()].strip()

            try:
                publicado = datetime.strptime(
                    f"{m.group(2)} {m.group(3)} {m.group(4)}",
                    "%B %d %Y",
                ).replace(tzinfo=timezone.utc)
            except ValueError:
                publicado = None

        # Compatibilidad con el formato histórico.
        if not m:
            patron_historico = (
                r"-\s*([A-Za-z0-9._]{1,30})\s+on\s+"
                r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})"
                r"\s*:?\s*$"
            )
            m_historico = re.search(patron_historico, desc, re.I)

            if m_historico:
                autor = m_historico.group(1)
                descripcion = (
                    desc[m_historico.end():].strip().strip('"')
                )

                try:
                    publicado = datetime.strptime(
                        f"{m_historico.group(2)} "
                        f"{m_historico.group(3)} "
                        f"{m_historico.group(4)}",
                        "%B %d %Y",
                    ).replace(tzinfo=timezone.utc)
                except ValueError:
                    publicado = None

        # Autor desde metadatos de la cuenta.
        if not autor and titulo_twitter:
            usuario = re.search(
                r"\(@([A-Za-z0-9._]{1,30})\)",
                titulo_twitter,
            )
            if usuario:
                autor = usuario.group(1)

        # Respaldo: autor explícito en el encabezado
        # "Nombre on Instagram".
        if not autor and titulo:
            encabezado = re.search(
                r"^(.+?)\s+on\s+Instagram\s*:",
                titulo,
                re.I | re.S,
            )
            if encabezado:
                usuario = re.search(
                    r"@([A-Za-z0-9._]{1,30})",
                    encabezado.group(1),
                )
                if usuario:
                    autor = usuario.group(1)

        # No confundir menciones dentro del contenido con autoría.
        if descripcion is None:
            descripcion = titulo or desc or None

        # Mantener extracción existente de contadores.
        patron_numero = r"(\d[\d.,]*)\s*(mil|millones|million|k|m)?"

        likes = self._cantidad(
            desc,
            patron_numero + r"\s+(?:likes?|me\s+gusta)\b",
        )

        comments = self._cantidad(
            desc,
            patron_numero + r"\s+(?:comments?|comentarios?)\b",
        )

        approx = bool(
            re.search(
                r"\d[\d.,]*\s*(?:mil|millones|million|k|m)"
                r"\s+(?:likes?|me\s+gusta)\b",
                desc,
                re.I,
            )
        )

        return MetricasSocialesPublicas(
            plataforma="INSTAGRAM",
            autor=autor,
            descripcion=descripcion,
            publicado_en=publicado,
            me_gusta=likes,
            comentarios=comments,
            imagen_url=imagen,
            me_gusta_aproximado=approx,
            recuperado_en=datetime.now(timezone.utc),
            autor_identificador=autor,
            autor_procedencia=(
                "METADATOS_AUTOR_PUBLICACION" if autor else None
            ),
            identidad_verificada=(
                verificacion["coincidente"]
            ),
            metricas_atribuibles=(
                verificacion["coincidente"]
            ),
            verificacion_identidad_tecnica=verificacion,            
        )
    




# B6.23.13.3 - Perfiles públicos: independiente de métricas de publicaciones.
@dataclass(frozen=True)
class PerfilInstagramPublico:
    usuario: str
    url: str
    nombre: str | None
    biografia: str | None
    seguidores: int | None
    seguidores_aproximados: bool
    literal_seguidores: str | None
    recuperado_en: datetime
    fuente: str = "META_HTML_PUBLICO"


def identificar_perfil_instagram(url: str) -> str | None:
    p = urlparse(url)
    if p.scheme != "https" or (p.hostname or "").lower() not in {"instagram.com", "www.instagram.com"}:
        return None
    if p.username or p.password or p.port not in (None, 443) or p.query or p.fragment:
        return None
    m = re.fullmatch(r"/([A-Za-z0-9._]{1,30})/?", p.path)
    if not m:
        return None
    usuario = m.group(1)
    if usuario.lower() in {"p", "reel", "reels", "tv", "stories", "explore", "accounts", "direct", "about", "developer", "privacy", "legal"}:
        return None
    return usuario


def _contador_seguidores(texto: str) -> tuple[int | None, bool, str | None]:
    # Exigir etiqueta inequívoca. Nunca extraer cifras genéricas de un perfil.
    patron = r"(?<!\w)([0-9][0-9.,\s]*\s*(?:k|m|mil|millones)?)\s*(?:followers|seguidores)(?!\w)"
    m = re.search(patron, texto, re.I)
    if not m:
        return None, False, None
    literal = m.group(1).strip()
    n = re.fullmatch(r"([0-9][0-9.,\s]*?)\s*(k|m|mil|millones)?", literal, re.I)
    if not n:
        return None, False, None
    numero, unidad = n.group(1).replace(" ", ""), (n.group(2) or "").lower()
    try:
        if unidad:
            if "." in numero and "," in numero:
                numero = numero.replace(".", "").replace(",", ".")
            elif "," in numero:
                numero = numero.replace(",", ".")
            valor = round(float(numero) * (1_000_000 if unidad in {"m", "millones"} else 1000))
            return valor, True, literal
        # 1,234 / 1.234 => separadores de miles, no decimales.
        if not re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+|\d+", numero):
            return None, False, None
        return int(numero.replace(",", "").replace(".", "")), False, literal
    except ValueError:
        return None, False, None


def extraer_perfil_instagram(url: str, html: str) -> PerfilInstagramPublico:
    usuario = identificar_perfil_instagram(url)
    if usuario is None:
        raise ValueError("URL_NO_ES_PERFIL_INSTAGRAM")
    soup = BeautifulSoup(html, "html.parser")
    def meta(clave):
        for atributo in ("property", "name"):
            elemento = soup.find("meta", attrs={atributo: clave})
            if elemento and elemento.get("content"):
                return str(elemento["content"]).strip()
        return None
    titulo = meta("og:title") or (soup.title.get_text(" ", strip=True) if soup.title else "")
    descripcion = meta("og:description") or meta("description") or ""
    # Solo aceptar un contador de la ficha del perfil, nunca un número de posts.
    seguidores, aproximados, literal = _contador_seguidores(descripcion)
    if seguidores is None:
        seguidores, aproximados, literal = _contador_seguidores(titulo)
    nombre = None
    match = re.match(r"^(.+?)\s*\(@" + re.escape(usuario) + r"\)", titulo, re.I)
    if match:
        nombre = match.group(1).strip()
    # No asumir que una descripción Open Graph es una biografía completa.
    biografia = meta("description")
    return PerfilInstagramPublico(
        usuario=usuario, url=f"https://www.instagram.com/{usuario}/",
        nombre=nombre, biografia=biografia, seguidores=seguidores,
        seguidores_aproximados=aproximados, literal_seguidores=literal,
        recuperado_en=datetime.now(timezone.utc),
    )
