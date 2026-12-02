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
from app.services.web.extractor_metadatos import (
    ExtractorMetadatosWeb,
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
        self.extractor_metadatos = ExtractorMetadatosWeb()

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
        """Búsqueda pública de una página; conserva el contrato original."""
        resultados, _ = self._buscar_primera_pagina(consulta, limite)
        return resultados

    def _extraer_resultados(
        self, soup: BeautifulSoup, consulta: ConsultaBusquedaContexto,
        limite: int, urls_vistas: set[str] | None = None,
    ) -> list[ResultadoBusquedaContexto]:
        vistos = urls_vistas if urls_vistas is not None else set()
        resultados: list[ResultadoBusquedaContexto] = []
        for elemento in soup.select(".result"):
            enlace = elemento.select_one(".result__a")
            if enlace is None:
                continue
            href = enlace.get("href")
            if not href:
                continue
            url = self._normalizar_url_resultado(href)
            if not url:
                continue
            clave = url.rstrip("/").lower()
            if clave in vistos:
                continue
            vistos.add(clave)
            snippet = elemento.select_one(".result__snippet")
            resultados.append(ResultadoBusquedaContexto(
                url=url,
                titulo=enlace.get_text(" ", strip=True) or None,
                descripcion=snippet.get_text(" ", strip=True) if snippet else None,
                consulta=consulta.texto,
                eje=consulta.eje,
                pregunta=consulta.pregunta,
            ))
            if len(resultados) >= limite:
                break
        return resultados

    @staticmethod
    def _formulario_siguiente(soup: BeautifulSoup) -> dict[str, str] | None:
        for formulario in soup.select("form"):
            if formulario.get("method", "get").lower() != "post":
                continue
            campos = {
                campo.get("name"): campo.get("value", "")
                for campo in formulario.select("input[name]")
            }
            if "s" in campos and campos.get("vqd"):
                return campos
        return None

    def _buscar_primera_pagina(
        self, consulta: ConsultaBusquedaContexto, limite: int,
    ) -> tuple[list[ResultadoBusquedaContexto], dict[str, str] | None]:
        limite = max(1, min(limite, 50))
        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"User-Agent": self.USER_AGENT},
            ) as client:
                response = client.get(self.SEARCH_URL, params={"q": consulta.texto})
                response.raise_for_status()
            if response.status_code != 200:
                raise BuscadorNoDisponibleError(
                    f"DuckDuckGo no entregó resultados válidos (HTTP {response.status_code})."
                )
        except httpx.HTTPError as exc:
            raise BuscadorNoDisponibleError(
                f"El buscador web no está disponible: {exc}"
            ) from exc
        soup = BeautifulSoup(response.text, "html.parser")
        resultados = self._extraer_resultados(soup, consulta, limite)
        formulario = self._formulario_siguiente(soup)
        print(f"[DDG PAGINA 1] {consulta.texto!r}: {len(resultados)} resultados; "
              f"continuacion={bool(formulario)}", flush=True)
        return resultados, formulario


    def _buscar_pagina_estado(
        self, consulta: ConsultaBusquedaContexto,
        formulario: dict[str, str], limite: int,
        existentes: list[ResultadoBusquedaContexto], pagina: int,
    ) -> tuple[list[ResultadoBusquedaContexto], str, dict[str, str] | None]:
        """Recupera una página y devuelve también su continuación verificable."""
        try:
            with httpx.Client(
                timeout=self.timeout, follow_redirects=True,
                headers={"User-Agent": self.USER_AGENT},
            ) as client:
                response = client.post(self.SEARCH_URL, data=formulario)

            if response.status_code != 200:
                print(
                    f"[DDG PAGINA {pagina}] {consulta.texto!r}: "
                    f"HTTP {response.status_code}",
                    flush=True,
                )
                return [], f"PENDIENTE_HTTP_{response.status_code}", formulario

            soup = BeautifulSoup(response.text, "html.parser")
            vistos = {
                str(item.url).rstrip("/").casefold()
                for item in existentes
            }
            nuevos = self._extraer_resultados(
                soup, consulta, limite, vistos
            )
            siguiente = self._formulario_siguiente(soup)

            # No confundir HTTP 200 con una página efectivamente avanzada.
            # Un cursor idéntico no autoriza una página lógica nueva.
            if siguiente is not None and siguiente == formulario:
                print(
                    f"[DDG PAGINA {pagina}] {consulta.texto!r}: "
                    f"cursor repetido; nuevos={len(nuevos)}",
                    flush=True,
                )
                return nuevos, "PENDIENTE_CURSOR_REPETIDO", formulario

            # Página vacía sin continuación: fin normal de resultados.
            # Continuación sin evidencia nueva: no avanzar a ciegas.
            if not nuevos and siguiente is not None:
                print(
                    f"[DDG PAGINA {pagina}] {consulta.texto!r}: "
                    "continuacion sin resultados nuevos",
                    flush=True,
                )
                return [], "PENDIENTE_SIN_RESULTADOS_NUEVOS", formulario

            print(
                f"[DDG PAGINA {pagina}] {consulta.texto!r}: "
                f"{len(nuevos)} nuevos; continuacion={bool(siguiente)}",
                flush=True,
            )
            return nuevos, "RECUPERADA", siguiente

        except httpx.HTTPError as exc:
            print(
                f"[DDG PAGINA {pagina}] {consulta.texto!r}: "
                f"{type(exc).__name__}",
                flush=True,
            )
            return [], f"PENDIENTE_{type(exc).__name__}", formulario


    def _buscar_segunda_pagina_estado(
        self, consulta: ConsultaBusquedaContexto,
        formulario: dict[str, str], limite: int,
        existentes: list[ResultadoBusquedaContexto],
    ) -> tuple[list[ResultadoBusquedaContexto], str]:
        """Compatibilidad con llamadas anteriores."""
        nuevos, estado, _ = self._buscar_pagina_estado(
            consulta, formulario, limite, existentes, 2,
        )
        return nuevos, estado

    def _buscar_segunda_pagina(self, consulta, formulario, limite, existentes):
        nuevos, _ = self._buscar_segunda_pagina_estado(consulta, formulario, limite, existentes)
        return nuevos

    def buscar_multifuente(
        self,
        consulta: ConsultaBusquedaContexto,
        limite: int = 20,
        continuidad: dict | None = None,
        presupuesto: int = 3,
        marco: dict | None = None,
        periodo: dict[str, str | None] | None = None,
    ) -> list[ResultadoBusquedaContexto]:
        """
        Descubre resultados generales y por plataforma.

        `periodo` acepta límites ISO `desde` y/o `hasta`. El intervalo
        gobierna el contrato de descubrimiento y su diagnóstico. DuckDuckGo
        no recibe un filtro temporal en esta implementación; el resultado
        declara esa limitación y la ruta conserva su validación posterior.

        No descarga publicaciones, no analiza contenido
        y no persiste información.
        """
        limite = max(1, min(limite, 200))
        texto = consulta.texto.strip()
        periodo_solicitado = {
            "desde": (periodo or {}).get("desde"),
            "hasta": (periodo or {}).get("hasta"),
        }

        from app.services.web.planificador_consultas import planificar_consultas

        from app.services.web.verificacion_marco_busqueda import marco_operativo
        marco = marco if marco is not None else marco_operativo(texto)
        consultas = planificar_consultas(texto, marco)

        # B6.23.12.7.1 — Alternativas públicas para descubrir publicaciones de X.
        # No inventan enlaces ni consultan métricas.
        alternativas_x = [
            alternativa
            for entidad in marco["entidades"]
            for alternativa in (
                f"{entidad} X Twitter publicaciones",
                f"{entidad} twitter.com/status",
            )
        ]

        # Conservar cada consulta con su eje y pregunta originales.
        # Eliminar duplicados por texto sin perder metadatos.
        consultas_unicas = {}

        for c in consultas:
            clave = c.texto.strip().casefold()
            if clave and clave not in consultas_unicas:
                consultas_unicas[clave] = c

        for texto_alternativo in alternativas_x:
            clave = texto_alternativo.strip().casefold()
            if clave and clave not in consultas_unicas:
                consultas_unicas[clave] = ConsultaBusquedaContexto(
                    texto=texto_alternativo,
                    eje="social",
                    pregunta=texto_alternativo,
                )

        consultas = list(consultas_unicas.values())

        # B6.23.13.1: operaciones lógicas persistentes; presupuesto por llamada.
        # El límite de visualización no controla el número de solicitudes.
        presupuesto = max(1, min(int(presupuesto), 10))
        anterior = continuidad if isinstance(continuidad, dict) else {}
        operaciones = anterior.get("operaciones_pendientes")
        if not isinstance(operaciones, list):
            operaciones = []
        periodo_anterior = anterior.get("periodo_solicitado")
        if periodo is not None and periodo_anterior != periodo_solicitado:
            # Una continuación de otro intervalo no acredita consultas para
            # este período. Se inicia una continuidad independiente.
            anterior = {}
            operaciones = []
        elif periodo is None and periodo_anterior not in (
            None, {"desde": None, "hasta": None}
        ):
            anterior = {}
            operaciones = []
        completadas = set(anterior.get("consultas_primera_pagina_completadas") or [])
        consultas_por_clave = {c.texto.strip().casefold(): c for c in consultas}
        # Incorporar consultas nuevas sin duplicar las previamente completadas.
        claves_pendientes = {
            str(op.get("consulta", "")).strip().casefold()
            for op in operaciones if isinstance(op, dict) and op.get("pagina") == 1
        }
        for subconsulta in consultas:
            clave_consulta = subconsulta.texto.strip().casefold()
            if clave_consulta not in completadas and clave_consulta not in claves_pendientes:
                operaciones.append({"consulta": subconsulta.texto, "pagina": 1})
        grupos = []
        estado_consultas = []
        fallidas = []
        ejecutadas = 0
        pendientes_nuevas = []
        # Priorizar primeras páginas pendientes; después, las continuaciones.
        operaciones.sort(key=lambda op: int(op.get("pagina", 1)))
        for op in operaciones:
            if not isinstance(op, dict):
                continue
            texto_busqueda = str(op.get("consulta", ""))
            subconsulta = consultas_por_clave.get(texto_busqueda.strip().casefold())
            if subconsulta is None:
                # No perder operaciones antiguas ante cambios del planificador.
                pendientes_nuevas.append(op)
                continue
            pagina = max(1, int(op.get("pagina", 1)))
            if ejecutadas >= presupuesto:
                pendientes_nuevas.append(op)
                estado_consultas.append({"consulta": texto_busqueda, "pagina": pagina,
                                         "estado": "PENDIENTE_LIMITE"})
                continue
            ejecutadas += 1
            if pagina == 1:
                try:
                    encontrados, formulario = self._buscar_primera_pagina(subconsulta, 50)
                except BuscadorNoDisponibleError as exc:
                    pendientes_nuevas.append(op)
                    fallidas.append({"consulta": texto_busqueda, "error": str(exc)})
                    estado_consultas.append({"consulta": texto_busqueda, "pagina": 1,
                                             "estado": "PENDIENTE_ERROR", "error": str(exc)})
                    continue
                completadas.add(texto_busqueda.strip().casefold())
                grupos.append(encontrados)
                estado_consultas.append({"consulta": texto_busqueda, "pagina": 1,
                                         "estado": "RECUPERADA", "resultados": len(encontrados),
                                         "continuacion": bool(formulario)})
                if formulario:
                    pendientes_nuevas.append({"consulta": texto_busqueda, "pagina": 2,
                                             "formulario": formulario})
            else:
                formulario = op.get("formulario")
                if not isinstance(formulario, dict) or not formulario.get("vqd"):
                    # Un cursor legado ausente no autoriza saltar páginas.
                    pendientes_nuevas.append({"consulta": texto_busqueda, "pagina": 1})
                    completadas.discard(texto_busqueda.strip().casefold())
                    estado_consultas.append({"consulta": texto_busqueda, "pagina": pagina,
                                             "estado": "PENDIENTE_RECONSTRUIR_CURSOR"})
                    continue
                nuevos, estado, siguiente = self._buscar_pagina_estado(
                    subconsulta, formulario, 50, [], pagina,
                )
                grupos.append(nuevos)
                estado_consultas.append({"consulta": texto_busqueda, "pagina": pagina,
                                         "estado": estado, "resultados": len(nuevos)})
                if estado != "RECUPERADA":
                    pendientes_nuevas.append(op)
                elif siguiente:
                    pendientes_nuevas.append({"consulta": texto_busqueda,
                                             "pagina": pagina + 1, "formulario": siguiente})
        pendientes_estado = [e for e in estado_consultas if e["estado"].startswith("PENDIENTE")]
        for op in pendientes_nuevas:
            if not any(e["consulta"] == op["consulta"] and e["pagina"] == op["pagina"]
                       for e in pendientes_estado):
                pendientes_estado.append({"consulta": op["consulta"],
                                          "pagina": op["pagina"], "estado": "PENDIENTE_CONTINUAR"})
        self.diagnostico_busqueda = {
            "version": "B6.23.13.1-incremental",
            "periodo_solicitado": periodo_solicitado,
            "diagnostico_temporal": {
                "duckduckgo": {
                    "capacidad": "SIN_FILTRO_TEMPORAL_NATIVO_EN_IMPLEMENTACION",
                    "filtro_temporal_aplicado": False,
                    "rango_enviado_al_proveedor": None,
                    "cobertura_temporal": "NO_ACREDITABLE",
                    "periodo_solicitado": periodo_solicitado,
                    "limitacion": (
                        "La consulta HTML actual solo envía el texto de búsqueda; "
                        "el período se conserva para auditoría y validación posterior."
                    ),
                }
            },
            "estado_consultas": estado_consultas,
            "continuaciones_pendientes": pendientes_estado,
            "operaciones_pendientes": pendientes_nuevas,
            "consultas_primera_pagina_completadas": sorted(completadas),
            "solicitudes_realizadas": ejecutadas,
            "consultas_totales": len(consultas),
            "consultas_planificadas": [{"consulta": c.texto, "eje": c.eje, "pregunta": c.pregunta} for c in consultas],
            "consultas_primera_pagina_completadas_total": len(completadas),
            "consultas_exitosas": sum(1 for e in estado_consultas if e["estado"] == "RECUPERADA"),
            "consultas_fallidas": fallidas,
            "estado": "PARCIAL" if pendientes_nuevas else "COMPLETA",
        }
        if not grupos and fallidas and not anterior:
            raise BuscadorNoDisponibleError("No fue posible consultar ninguna fuente.")

        # Diagnóstico: consultas realizadas no implican publicaciones encontradas.
        # Registrar únicamente conteos; no realizar solicitudes adicionales.
        from urllib.parse import urlparse as _urlparse
        for nombre, dominio in (
            ("FACEBOOK", "facebook.com"),
            ("INSTAGRAM", "instagram.com"),
            ("YOUTUBE", "youtube.com"),
            ("X", "x.com"),
            ("TWITTER", "twitter.com"),
        ):
            urls_fuente = {
                str(r.url).rstrip("/").casefold()
                for grupo in grupos for r in grupo
                if ((_urlparse(str(r.url)).hostname or "").lower() == dominio
                    or (_urlparse(str(r.url)).hostname or "").lower().endswith("." + dominio))
            }
            print(f"[BUSQUEDA COBERTURA] {nombre}: {len(urls_fuente)} URLs candidatas", flush=True)

        resultados = []
        urls_vistas = set()

        # Intercalar resultados para que una sola fuente
        # no ocupe todos los lugares disponibles.
        profundidad = max(
            (len(grupo) for grupo in grupos),
            default=0,
        )

        # B6.23.7: priorizar enlaces sociales REALES, independientemente
        # de qué consulta los descubrió. No inventar URLs ni duplicarlas.
        # Conservamos el orden relativo dentro de cada categoría.
        from urllib.parse import urlparse as _parse

        def es_social(url: str) -> bool:
            host = (_parse(url).hostname or "").casefold()
            dominios = ("facebook.com", "instagram.com", "youtube.com",
                        "youtu.be", "x.com", "twitter.com", "tiktok.com")
            return any(host == d or host.endswith("." + d) for d in dominios)

        candidatos = []
        for posicion in range(profundidad):
            for grupo in grupos:
                if posicion >= len(grupo):
                    continue
                resultado = grupo[posicion]
                url_normalizada = str(resultado.url).rstrip("/").casefold()
                if url_normalizada in urls_vistas:
                    continue
                urls_vistas.add(url_normalizada)
                candidatos.append(resultado)

        sociales = [r for r in candidatos if es_social(str(r.url))]
        generales = [r for r in candidatos if not es_social(str(r.url))]
        resultados = sociales + generales
        print(f"[BUSQUEDA SELECCION] {len(candidatos)} URLs distintas; "
              f"{len(sociales)} sociales antes del limite; "
              f"{sum(es_social(str(r.url)) for r in resultados)} sociales seleccionadas", flush=True)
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

        metadatos = self.extractor_metadatos.extraer(
            soup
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

        # Priorizar el contenido principal cuando existe.
        principal = (
            soup.find("article")
            or soup.find("main")
            or soup.find(attrs={"role": "main"})
        )

        # Evitar confundir navegación con contenido documental.
        raiz = principal if principal is not None else soup

        for elemento in raiz(
            ["nav", "footer", "header"]
        ):
            elemento.decompose()

        contenido = raiz.get_text(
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

        self._validar_suficiencia_documental(
            contenido=contenido,
            url=str(response.url),
        )
        
        return DocumentoRecuperadoContexto(
            url=str(response.url),
            titulo=titulo,
            tipo_contenido=content_type,
            contenido=contenido,
            recuperado_en=datetime.now(timezone.utc),
            publicado_en=metadatos.publicado_en,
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
    def _validar_suficiencia_documental(
        contenido: str,
        url: str,
    ) -> None:
        """
        Rechaza respuestas HTML que no contienen
        evidencia textual documental suficiente.
        """

        from urllib.parse import urlparse

        dominio = (
            urlparse(url).hostname or ""
        ).lower()

        lineas = [
            linea.strip()
            for linea in contenido.splitlines()
            if linea.strip()
        ]

        navegacion = {
            "acerca de",
            "prensa",
            "derechos de autor",
            "comunicarte con nosotros",
            "creadores",
            "anunciar",
            "desarrolladores",
            "condiciones",
            "privacidad",
            "políticas y seguridad",
            "cómo funciona youtube",
            "prueba funciones nuevas",
        }

        lineas_sustantivas = [
            linea
            for linea in lineas
            if linea.casefold() not in navegacion
            and not linea.startswith("©")
        ]

        es_youtube = (
            dominio == "youtube.com"
            or dominio.endswith(".youtube.com")
            or dominio == "youtu.be"
        )

        if es_youtube:
            # El HTML público de YouTube no garantiza
            # acceso al contenido audiovisual.
            # Un título aislado no constituye evidencia
            # textual suficiente del video.
            if len(lineas_sustantivas) <= 1:
                raise DocumentoNoRecuperableError(
                    "YouTube: sólo se recuperaron "
                    "metadatos o navegación, sin "
                    "contenido documental suficiente."
                )
                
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
