# app\analytics\parsers\facebook_pdf_parser.py
import re
from typing import Any


class FacebookPDFParser:
    NOMBRE = "DATOS Facebook PDF Parser"
    VERSION = "1.0"
    """
    Parser específico para PDFs capturados desde Facebook.

    IMPORTANTE:
    Esta clase conserva las reglas del parser Facebook que ya fueron
    validadas en DATOS. Su responsabilidad es exclusivamente transformar
    las páginas de texto extraídas del PDF en registros normalizados.
    """

    # Autor · fecha
    # Ejemplos:
    # Eliana Cimino · 1 día
    # Alejandro Casasnovas · 5 h
    # Miguel Moran · 2 días
    PATRON_AUTOR_FECHA = re.compile(
        r"^(?P<autor>.+?)\s*·\s*(?P<fecha>.+?)$"
    )

    # Responder
    # Responder 1
    # Responder Editado 1
    PATRON_RESPONDER = re.compile(
        r"^Responder(?:\s+(?P<resto>.*))?$",
        re.IGNORECASE,
    )

    # Responde a Elii Leyria
    PATRON_RESPONDE_A = re.compile(
        r"^Responde a\s+(?P<autor>.+)$",
        re.IGNORECASE,
    )

    # Pie de página Facebook
    PATRON_FECHA_CAPTURA = re.compile(
        r"^\d{1,2}/\d{1,2}/\d{2,4},.*Facebook$",
        re.IGNORECASE,
    )

    # URL del pie
    PATRON_URL_FACEBOOK = re.compile(
        r"^https?://(?:www\.)?facebook\.com/",
        re.IGNORECASE,
    )

    def extraer(
        self,
        paginas_texto: list[str],
    ) -> list[dict[str, Any]]:

        registros: list[dict[str, Any]] = []

        # ====================================================
        # 1. Crear flujo continuo de líneas
        #
        # IMPORTANTE:
        # un comentario puede comenzar al final de una página
        # y continuar en la siguiente.
        # ====================================================

        flujo: list[dict[str, Any]] = []

        for numero_pagina, texto_pagina in enumerate(
            paginas_texto,
            start=1,
        ):
            for linea in texto_pagina.splitlines():

                linea = linea.strip()

                if not linea:
                    continue

                # Eliminamos únicamente el pie técnico
                # repetido por Facebook/PDF.
                if self.PATRON_FECHA_CAPTURA.match(linea):
                    continue

                if self.PATRON_URL_FACEBOOK.match(linea):
                    continue

                flujo.append(
                    {
                        "texto": linea,
                        "pagina": numero_pagina,
                    }
                )

        # ====================================================
        # 2. Cada "Autor · fecha" cierra el texto que está
        #    inmediatamente antes.
        # ====================================================

        for indice, item in enumerate(flujo):

            linea = item["texto"]

            match = self.PATRON_AUTOR_FECHA.match(linea)

            if not match:
                continue

            autor = match.group("autor").strip()
            fecha_visible = match.group("fecha").strip()

            texto_lineas: list[str] = []

            cursor = indice - 1

            while cursor >= 0:

                anterior = flujo[cursor]["texto"]

                if self._es_limite_texto(anterior):
                    break

                texto_lineas.insert(
                    0,
                    anterior,
                )

                cursor -= 1

            texto_original = " ".join(
                texto_lineas
            ).strip()

            # Puede existir evidencia física de un contenido
            # (Autor · fecha) cuyo texto no haya quedado
            # visible/capturado en el PDF.
            #
            # NO descartamos el registro y NO inventamos texto.
            # Se conserva como observación incompleta.

            texto_no_observado = not bool(texto_original)

            # Página donde comienza el texto observado.
            pagina_origen = (
                flujo[cursor + 1]["pagina"]
                if cursor + 1 < len(flujo)
                else item["pagina"]
            )

            # =================================================
            # 3. Analizar metadata posterior al autor
            # =================================================

            responde_a_lista: list[str] = []
            editado = False
            interacciones_raw = None

            pos = indice + 1

            while pos < len(flujo):

                posterior = flujo[pos]["texto"]

                # Otro autor = terminó nuestro bloque.
                if self.PATRON_AUTOR_FECHA.match(posterior):
                    break

                responder = self.PATRON_RESPONDER.match(
                    posterior
                )

                if responder:
                    resto = (
                        responder.group("resto") or ""
                    ).strip()

                    if resto:
                        interacciones_raw = resto

                        if "Editado" in resto:
                            editado = True

                    pos += 1
                    continue

                respuesta = self.PATRON_RESPONDE_A.match(
                    posterior
                )

                if respuesta:
                    responde_a_lista.append(
                        respuesta
                        .group("autor")
                        .strip()
                    )

                    pos += 1
                    continue

                # "Ver 1 respuesta", "Ver 2 respuestas", etc.
                if (
                    posterior.lower().startswith("ver ")
                    and "respuesta" in posterior.lower()
                ):
                    pos += 1
                    continue

                # Encontramos texto del siguiente contenido.
                break

            # Facebook puede imprimir más de un "Responde a"
            # dentro del mismo bloque visual.
            #
            # NO fabricamos varios contenidos.
            # Conservamos todos en metadata y usamos el primero
            # como referencia visible principal.

            responde_a = (
                responde_a_lista[0]
                if responde_a_lista
                else None
            )

            truncado = (
                "… Ver más" in texto_original
                or "... Ver más" in texto_original
                or texto_original.endswith("Ver más")
            )

            tipo = (
                "RESPUESTA"
                if responde_a
                else "COMENTARIO"
            )

            registro = {
                "tipo_contenido": tipo,
                "autor_visible": autor,
                "fecha_visible": fecha_visible,
                "texto_original": texto_original,
                "responde_a": responde_a,
                "interacciones_visibles": interacciones_raw,
                "editado": editado,
                "truncado": truncado,
                "pagina_origen": pagina_origen,
                "confianza_extraccion": (
                    "BAJA"
                    if texto_no_observado
                    else "ALTA"
                ),
                "metadata_original": {
                    "pagina_origen": pagina_origen,
                    "pagina_autor": item["pagina"],
                    "origen": "PDF",
                    "responde_a_visibles": responde_a_lista,
                    "texto_no_observado": texto_no_observado,
                },
            }

            registros.append(registro)

        return registros

    def _es_linea_ignorada(
        self,
        linea: str,
    ) -> bool:

        if self.PATRON_FECHA_CAPTURA.match(linea):
            return True

        if self.PATRON_URL_FACEBOOK.match(linea):
            return True

        return False

    def _es_limite_texto(
        self,
        linea: str,
    ) -> bool:

        # Otro autor/fecha marca el comienzo de otro bloque.
        if self.PATRON_AUTOR_FECHA.match(linea):
            return True

        # Responder pertenece al comentario anterior.
        if self.PATRON_RESPONDER.match(linea):
            return True

        # Responde a... también marca frontera.
        if self.PATRON_RESPONDE_A.match(linea):
            return True

        if linea.startswith("Ver ") and "respuesta" in linea.lower():
            return True

        if linea == "Todos los comentarios":
            return True

        if self.PATRON_FECHA_CAPTURA.match(linea):
            return True

        if self.PATRON_URL_FACEBOOK.match(linea):
            return True

        return False