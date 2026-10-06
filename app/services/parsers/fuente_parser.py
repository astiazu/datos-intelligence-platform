# app/services/parsers/fuente_parser.py

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from app.analytics.parsers.facebook_pdf_parser import FacebookPDFParser
from app.analytics.parsers.instagram_pdf_parser import InstagramPDFParser

from app.models.enums import (
    CanalFuente,
    MetodoIngesta,
)


# ============================================================
# RESULTADO NORMALIZADO DEL PARSER
# ============================================================

@dataclass
class ResultadoParseo:
    canal: CanalFuente
    metodo: MetodoIngesta

    archivo_nombre: str
    cantidad_paginas: int = 0
    cantidad_registros: int = 0

    registros: list[dict[str, Any]] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)

    metadata: dict[str, Any] = field(default_factory=dict)


# ============================================================
# PARSER GENERAL DE FUENTES
# ============================================================

class FuenteParser:

    def __init__(self):
        self.parsers_pdf = {
            CanalFuente.FACEBOOK: FacebookPDFParser(),
            CanalFuente.INSTAGRAM: InstagramPDFParser(),
        }
    
    def obtener_identidad_parser_pdf(
        self,
        canal: CanalFuente,
    ) -> tuple[str, str]:

        parser = self.parsers_pdf.get(canal)

        if parser is None:
            return (
                "DATOS PDF Parser",
                "1.0",
            )

        return (
            getattr(parser, "NOMBRE", "DATOS PDF Parser"),
            getattr(parser, "VERSION", "1.0"),
        )
    
    def parsear(
        self,
        archivo: str | Path,
        canal: CanalFuente,
        metodo: MetodoIngesta,
    ) -> ResultadoParseo:

        ruta = Path(archivo)

        # ----------------------------------------------------
        # 1. Validaciones físicas
        # ----------------------------------------------------

        if not ruta.exists():
            raise FileNotFoundError(
                f"El archivo no existe: {ruta}"
            )

        if not ruta.is_file():
            raise ValueError(
                f"La ruta no corresponde a un archivo: {ruta}"
            )

        # ----------------------------------------------------
        # 2. Selección del mecanismo de lectura
        # ----------------------------------------------------

        if metodo == MetodoIngesta.PDF_MANUAL:
            return self._parsear_pdf(
                ruta=ruta,
                canal=canal,
                metodo=metodo,
            )

        raise ValueError(
            f"Método de ingesta todavía no soportado: {metodo.value}"
        )

    # ========================================================
    # PDF
    # ========================================================

    def _parsear_pdf(
        self,
        ruta: Path,
        canal: CanalFuente,
        metodo: MetodoIngesta,
    ) -> ResultadoParseo:

        resultado = ResultadoParseo(
            canal=canal,
            metodo=metodo,
            archivo_nombre=ruta.name,
        )

        try:
            reader = PdfReader(str(ruta))

            resultado.cantidad_paginas = len(reader.pages)

            paginas_texto: list[str] = []

            for numero_pagina, pagina in enumerate(
                reader.pages,
                start=1,
            ):
                try:
                    texto = pagina.extract_text() or ""
                    paginas_texto.append(texto)

                    if not texto.strip():
                        resultado.advertencias.append(
                            f"Página {numero_pagina}: sin texto extraíble"
                        )

                except Exception as exc:
                    paginas_texto.append("")

                    resultado.advertencias.append(
                        f"Página {numero_pagina}: "
                        f"error al extraer texto ({exc})"
                    )

            resultado.metadata = {
                "extension": ruta.suffix.lower(),
                "paginas_con_texto": sum(
                    1
                    for texto in paginas_texto
                    if texto.strip()
                ),
                "paginas_sin_texto": sum(
                    1
                    for texto in paginas_texto
                    if not texto.strip()
                ),
            }

            # ------------------------------------------------
            # Parser específico según canal
            # ------------------------------------------------

            parser = self.parsers_pdf.get(canal)

            if parser is not None:
                registros = parser.extraer(
                    paginas_texto
                )

                resultado.registros = registros
                resultado.cantidad_registros = len(registros)

                resultado.metadata.update(
                    self._estadisticas_registros(registros)
                )

                return resultado

            resultado.advertencias.append(
                f"No existe todavía parser PDF "
                f"para el canal {canal.value}"
            )

            return resultado

        except Exception as exc:
            resultado.errores.append(
                f"No fue posible procesar el PDF: {exc}"
            )

            return resultado

    # ========================================================
    # ESTADÍSTICAS / DRY-RUN
    # ========================================================

    def _estadisticas_registros(
        self,
        registros: list[dict[str, Any]],
    ) -> dict[str, Any]:

        autores = {
            r["autor_visible"].strip().lower()
            for r in registros
            if r.get("autor_visible")
        }

        respuestas = sum(
            1
            for r in registros
            if r.get("tipo_contenido") == "RESPUESTA"
        )

        truncados = sum(
            1
            for r in registros
            if r.get("truncado")
        )

        editados = sum(
            1
            for r in registros
            if r.get("editado")
        )

        return {
            "autores_unicos": len(autores),
            "respuestas_detectadas": respuestas,
            "truncados_detectados": truncados,
            "editados_detectados": editados,
        }