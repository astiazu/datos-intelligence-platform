# app\services\buscador_contexto_web.py

from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from app.services.buscador_contexto_provider import (
    BuscadorContextoProvider,
    BuscadorNoDisponibleError,
    ConsultaBusquedaContexto,
    DocumentoNoRecuperableError,
    DocumentoRecuperadoContexto,
    ResultadoBusquedaContexto,
)

class BuscadorContextoWeb(BuscadorContextoProvider):
    """
    Buscador documental web v1.0.

    Responsabilidades:
    - descubrir URLs candidatas;
    - recuperar documentos accesibles públicamente;
    - extraer texto visible básico.

    No interpreta el contenido.
    No genera hallazgos.
    No decide si una afirmación es verdadera.
    No persiste evidencia.
    """

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    USER_AGENT = (
        "Mozilla/5.0 (compatible; DATOS-Intelligence/1.0; "
        "+https://datosconsultora.ar)"
    )

    def __init__(
        self,
        timeout: float = 15.0,
    ) -> None:
        self.timeout = timeout

    @property
    def nombre(self) -> str:
        return "BuscadorContextoWeb"

    def esta_configurado(self) -> bool:
        """
        Esta implementación no requiere API key.
        """
        return True

    def buscar(
        self,
        consulta: ConsultaBusquedaContexto,
        limite: int = 10,
    ) -> list[ResultadoBusquedaContexto]:

        limite = max(1, min(limite, 20))

        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"User-Agent": self.USER_AGENT},
            ) as client:

                response = client.get(
                    self.SEARCH_URL,
                    params={"q": consulta.texto},
                )

                response.raise_for_status()

        except (
            httpx.TimeoutException,
            httpx.NetworkError,
            httpx.HTTPStatusError,
        ) as exc:
            raise BuscadorNoDisponibleError(
                f"El buscador web no está disponible: {exc}"
            ) from exc

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        resultados: list[ResultadoBusquedaContexto] = []

        for resultado in soup.select(".result"):

            enlace = resultado.select_one(".result__a")

            if enlace is None:
                continue

            href = enlace.get("href")

            if not href:
                continue

            url_real = self._normalizar_url_resultado(href)

            if not url_real:
                continue

            titulo = enlace.get_text(
                " ",
                strip=True,
            )

            snippet_element = resultado.select_one(
                ".result__snippet"
            )

            descripcion = None

            if snippet_element is not None:
                descripcion = snippet_element.get_text(
                    " ",
                    strip=True,
                )

            resultados.append(
                ResultadoBusquedaContexto(
                    url=url_real,
                    titulo=titulo or None,
                    descripcion=descripcion or None,
                    consulta=consulta.texto,
                    eje=consulta.eje,
                    pregunta=consulta.pregunta,
                )
            )

            if len(resultados) >= limite:
                break

        return resultados

    def recuperar(
        self,
        url: str,
    ) -> DocumentoRecuperadoContexto:

        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"User-Agent": self.USER_AGENT},
            ) as client:

                response = client.get(url)

                response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            raise DocumentoNoRecuperableError(
                f"No se pudo recuperar el documento: "
                f"{url} (HTTP {exc.response.status_code})"
            ) from exc

        except (
            httpx.TimeoutException,
            httpx.NetworkError,
        ) as exc:
            raise DocumentoNoRecuperableError(
                f"No se pudo recuperar el documento: {url}"
            ) from exc

        content_type = response.headers.get(
            "content-type",
            "",
        )

        if "text/html" not in content_type.lower():
            raise DocumentoNoRecuperableError(
                "La versión 1.0 sólo recupera documentos HTML."
            )

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        titulo = None

        if soup.title:
            titulo = soup.title.get_text(
                " ",
                strip=True,
            )

        for elemento in soup(
            [
                "script",
                "style",
                "noscript",
                "svg",
                "iframe",
            ]
        ):
            elemento.decompose()

        contenido = soup.get_text(
            "\n",
            strip=True,
        )

        contenido = self._normalizar_contenido(
            contenido
        )

        if not contenido:
            raise DocumentoNoRecuperableError(
                "La versión 1.0 sólo recupera documentos HTML."
            )

        return DocumentoRecuperadoContexto(
            url=str(response.url),
            titulo=titulo,
            tipo_contenido=content_type,
            contenido=contenido,
            recuperado_en=datetime.now(timezone.utc),
        )

    @staticmethod
    def _normalizar_url_resultado(
        href: str,
    ) -> str | None:
        """
        Convierte enlaces intermediarios de DuckDuckGo
        en la URL real del documento candidato.
        """

        if href.startswith("//"):
            href = f"https:{href}"

        parsed = urlparse(href)

        if parsed.netloc.endswith("duckduckgo.com"):
            parametros = parse_qs(parsed.query)

            destino = parametros.get("uddg")

            if destino:
                url_real = unquote(destino[0])

                if url_real.startswith(("http://", "https://")):
                    return url_real

            return None

        if href.startswith(("http://", "https://")):
            return href

        return None
    
    @staticmethod
    def _normalizar_contenido(
        contenido: str,
    ) -> str:

        lineas = [
            linea.strip()
            for linea in contenido.splitlines()
        ]

        lineas = [
            linea
            for linea in lineas
            if linea
        ]

        return "\n".join(lineas)