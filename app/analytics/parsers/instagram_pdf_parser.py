# app\analytics\parsers\instagram_pdf_parser.py
import re
from typing import Any


class InstagramPDFParser:
    NOMBRE = "DATOS Instagram PDF Parser"
    VERSION = "1.0"
    """
    Parser específico para PDFs generados mediante
    Instagram -> Imprimir -> Guardar como PDF.

    Recibe las páginas ya extraídas por FuenteParser y devuelve
    registros usando el contrato normalizado de DATOS.

    No realiza interpretación semántica.
    No infiere opiniones, posiciones ni identidades.
    """

    # Ejemplos reales:
    #
    # al.ejandra9275 5 sem
    # lg241ar 4 sem
    # alberto.52643 4 sem · Editado
    #
    # Instagram puede mostrar también días/horas/minutos.
    PATRON_AUTOR_FECHA = re.compile(
        r"^(?P<autor>[A-Za-z0-9._]+)\s+"
        r"(?P<fecha>\d+\s*(?:sem|d|h|min))"
        r"(?:\s*·\s*(?P<editado>Editado))?$",
        re.IGNORECASE,
    )

    # Algunas líneas salen pegadas:
    #
    # 1 Me gusta Responder silviadry1 5 sem
    # Responder carmen3437noemi 5 sem
    #
    # Capturamos el posible comienzo del siguiente registro.
    PATRON_ACCION_CON_SIGUIENTE = re.compile(
        r"^(?P<accion>.*?\bResponder)\s+"
        r"(?P<autor>[A-Za-z0-9._]+)\s+"
        r"(?P<fecha>\d+\s*(?:sem|d|h|min))"
        r"(?:\s*·\s*(?P<editado>Editado))?$",
        re.IGNORECASE,
    )

    # Ejemplos:
    # 8 Me gusta Responder
    # 1 Me gusta Responder
    # Responder
    # 1 Me gusta Responder Ver traducción
    PATRON_ACCION = re.compile(
        r"^(?:(?P<interacciones>\d+)\s+Me gusta\s+)?"
        r"Responder"
        r"(?:\s+Ver traducción)?$",
        re.IGNORECASE,
    )

    PATRON_FECHA_CAPTURA = re.compile(
        r"^\d{1,2}/\d{1,2}/\d{2,4},.*Instagram$",
        re.IGNORECASE,
    )

    PATRON_URL_INSTAGRAM = re.compile(
        r"^https?://(?:www\.)?instagram\.com/",
        re.IGNORECASE,
    )

    PATRON_NUMERO_PAGINA = re.compile(
        r"^\d+/\d+$"
    )

    PATRON_VER_RESPUESTAS = re.compile(
        r"^Ver\s+(?:las\s+)?\d+\s+respuestas?$",
        re.IGNORECASE,
    )

    def extraer(
        self,
        paginas_texto: list[str],
    ) -> list[dict[str, Any]]:

        flujo = self._crear_flujo(paginas_texto)

        registros: list[dict[str, Any]] = []

        registro_actual: dict[str, Any] | None = None
        texto_actual: list[str] = []

        for item in flujo:

            linea = item["texto"]
            pagina = item["pagina"]

            autor_fecha = self.PATRON_AUTOR_FECHA.match(linea)

            # --------------------------------------------------
            # Nuevo contenido
            # --------------------------------------------------

            if autor_fecha:

                if registro_actual is not None:
                    self._cerrar_registro(
                        registros=registros,
                        registro=registro_actual,
                        texto_lineas=texto_actual,
                    )

                registro_actual = self._nuevo_registro(
                    autor=autor_fecha.group("autor"),
                    fecha_visible=autor_fecha.group("fecha"),
                    editado=bool(
                        autor_fecha.group("editado")
                    ),
                    pagina=pagina,
                )

                texto_actual = []
                continue

            # No almacenamos nada hasta encontrar el primer
            # Autor + fecha válido.
            if registro_actual is None:
                continue

            # --------------------------------------------------
            # Acción que cierra el contenido actual
            # --------------------------------------------------

            accion = self.PATRON_ACCION.match(linea)

            if accion:

                interacciones = accion.group("interacciones")

                registro_actual[
                    "interacciones_visibles"
                ] = interacciones

                self._cerrar_registro(
                    registros=registros,
                    registro=registro_actual,
                    texto_lineas=texto_actual,
                )

                registro_actual = None
                texto_actual = []
                continue

            # --------------------------------------------------
            # Controles visuales de Instagram.
            # No forman parte del comentario.
            # --------------------------------------------------

            if self._es_control_interfaz(linea):
                continue

            # --------------------------------------------------
            # Texto observado.
            #
            # El flujo es continuo entre páginas, por lo que
            # también conserva comentarios partidos por Ctrl+P.
            # --------------------------------------------------

            texto_actual.append(linea)

        # Último registro si el PDF termina sin otra frontera.
        if registro_actual is not None:
            self._cerrar_registro(
                registros=registros,
                registro=registro_actual,
                texto_lineas=texto_actual,
            )

        return registros

    # ========================================================
    # CONSTRUCCIÓN DEL FLUJO
    # ========================================================

    def _crear_flujo(
        self,
        paginas_texto: list[str],
    ) -> list[dict[str, Any]]:

        flujo: list[dict[str, Any]] = []

        for numero_pagina, texto_pagina in enumerate(
            paginas_texto,
            start=1,
        ):
            for linea_original in texto_pagina.splitlines():

                linea = linea_original.strip()

                if not linea:
                    continue
                # pypdf puede invertir visualmente:
                #
                # usuario 4 sem · Editado
                #
                # y extraerlo como:
                #
                # usuario · Editado4 sem
                #
                # Normalizamos únicamente esa anomalía estructural
                # antes de aplicar los patrones de Instagram.
                linea = re.sub(
                    r"\s*·\s*Editado\s*(\d+\s*(?:sem|d|h|min))$",
                    r" \1 · Editado",
                    linea,
                    flags=re.IGNORECASE,
                )
                # Pie técnico repetido por Ctrl+P.
                if self.PATRON_FECHA_CAPTURA.match(linea):
                    continue

                if self.PATRON_URL_INSTAGRAM.match(linea):
                    continue

                if self.PATRON_NUMERO_PAGINA.match(linea):
                    continue

                # ------------------------------------------------
                # Instagram/PDF puede pegar:
                #
                # 1 Me gusta Responder usuario 5 sem
                #
                # Lo separamos en dos eventos estructurales:
                #
                # 1 Me gusta Responder
                # usuario 5 sem
                # ------------------------------------------------

                pegada = self.PATRON_ACCION_CON_SIGUIENTE.match(
                    linea
                )

                if pegada:

                    flujo.append(
                        {
                            "texto": pegada.group("accion").strip(),
                            "pagina": numero_pagina,
                        }
                    )

                    nueva_linea = (
                        f"{pegada.group('autor')} "
                        f"{pegada.group('fecha')}"
                    )

                    if pegada.group("editado"):
                        nueva_linea += " · Editado"

                    flujo.append(
                        {
                            "texto": nueva_linea,
                            "pagina": numero_pagina,
                        }
                    )

                    continue

                flujo.append(
                    {
                        "texto": linea,
                        "pagina": numero_pagina,
                    }
                )

        return flujo

    # ========================================================
    # REGISTRO NORMALIZADO DATOS
    # ========================================================

    def _nuevo_registro(
        self,
        autor: str,
        fecha_visible: str,
        editado: bool,
        pagina: int,
    ) -> dict[str, Any]:

        return {
            "autor_visible": autor.strip(),
            "fecha_visible": fecha_visible.strip(),
            "editado": editado,
            "pagina_origen": pagina,
            "pagina_autor": pagina,
            "interacciones_visibles": None,
        }

    def _cerrar_registro(
        self,
        registros: list[dict[str, Any]],
        registro: dict[str, Any],
        texto_lineas: list[str],
    ) -> None:

        texto_original = " ".join(
            linea.strip()
            for linea in texto_lineas
            if linea.strip()
        ).strip()

        texto_no_observado = not bool(texto_original)

        # Instagram representa visualmente las respuestas
        # mediante menciones al usuario al comienzo.
        #
        # Conservamos la mención como evidencia textual.
        # Además registramos el destinatario visible.
        responde_a = self._extraer_mencion_inicial(
            texto_original
        )

        tipo = (
            "RESPUESTA"
            if responde_a
            else "COMENTARIO"
        )

        truncado = (
            "… más" in texto_original
            or "... más" in texto_original
            or texto_original.endswith("más")
        )

        registros.append(
            {
                "tipo_contenido": tipo,
                "autor_visible": registro[
                    "autor_visible"
                ],
                "fecha_visible": registro[
                    "fecha_visible"
                ],
                "texto_original": texto_original,
                "responde_a": responde_a,
                "interacciones_visibles": registro[
                    "interacciones_visibles"
                ],
                "editado": registro["editado"],
                "truncado": truncado,
                "pagina_origen": registro[
                    "pagina_origen"
                ],
                "confianza_extraccion": (
                    "BAJA"
                    if texto_no_observado
                    else "ALTA"
                ),
                "metadata_original": {
                    "pagina_origen": registro[
                        "pagina_origen"
                    ],
                    "pagina_autor": registro[
                        "pagina_autor"
                    ],
                    "origen": "PDF",
                    "plataforma": "INSTAGRAM",
                    "mencion_inicial": responde_a,
                    "texto_no_observado": (
                        texto_no_observado
                    ),
                },
            }
        )

    # ========================================================
    # REGLAS INSTAGRAM
    # ========================================================

    def _extraer_mencion_inicial(
        self,
        texto: str,
    ) -> str | None:

        match = re.match(
            r"^@([A-Za-z0-9._]+)\b",
            texto,
        )

        if not match:
            return None

        return match.group(1)

    def _es_control_interfaz(
        self,
        linea: str,
    ) -> bool:

        normalizada = linea.strip().lower()

        if normalizada in {
            "comentarios",
            "ocultar todas las respuestas",
            "ver traducción",
            "seguir",
            "agrega un comentario...",
        }:
            return True

        if self.PATRON_VER_RESPUESTAS.match(linea):
            return True

        return False