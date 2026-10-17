# app\adquisicion_social\plataformas\instagram.py

from __future__ import annotations

import re
from datetime import datetime
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from app.adquisicion_social.contrato_evidencias import (
    EvidenciaAdquirida,
    ResultadoAdquisicion,
)


def _texto(elemento) -> str | None:
    if elemento is None:
        return None
    valor = elemento.get_text(" ", strip=True)
    return valor or None


def _fecha_local(instante: str | None) -> str | None:
    if not instante:
        return None
    try:
        fecha = datetime.fromisoformat(instante.replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            return None
        return fecha.astimezone(ZoneInfo("America/Argentina/Buenos_Aires")).date().isoformat()
    except ValueError:
        return None


def adquirir_instagram_mhtml(ruta: str | Path) -> ResultadoAdquisicion:
    archivo = Path(ruta)
    mensaje = BytesParser(policy=policy.default).parsebytes(archivo.read_bytes())

    origen = (
        mensaje.get("Snapshot-Content-Location")
        or mensaje.get("Content-Location")
    )

    if not origen:
        raise ValueError("La captura no declara una dirección de origen.")

    url = urlsplit(str(origen).strip())
    host = (url.hostname or "").lower()

    if url.scheme != "https" or host not in (
        "instagram.com", "www.instagram.com"
    ):
        raise ValueError("La captura no declara un origen válido de Instagram.")

    coincidencia = re.match(r"^/p/([A-Za-z0-9_-]+)/?", url.path)
    if not coincidencia:
        raise ValueError("La captura no corresponde a una publicación de Instagram.")

    codigo_publicacion = coincidencia.group(1)
    url_publicacion = f"https://www.instagram.com/p/{codigo_publicacion}/"

    parte_html = next(
        (parte for parte in mensaje.walk()
         if parte.get_content_type() == "text/html"),
        None,
    )

    if parte_html is None:
        raise ValueError("La captura no contiene HTML recuperable.")

    contenido_html = parte_html.get_payload(decode=True)
    if not contenido_html:
        raise ValueError("La captura contiene HTML vacío.")

    sopa = BeautifulSoup(
        contenido_html.decode("utf-8", errors="replace"),
        "html.parser",
    )

    dialogo = sopa.select_one('[role="dialog"]')
    contenedor = dialogo or sopa.select_one("article")

    if contenedor is None:
        raise ValueError(
            "No se encontró la publicación abierta en la captura."
        )

    bloques = contenedor.select("div._a9zr")

    if not bloques:
        raise ValueError(
            "No se reconoció la estructura de la publicación."
        )

    bloque_principal = next(
        (bloque for bloque in bloques
         if bloque.select_one("h2") and bloque.select_one("time[datetime]")),
        None,
    )

    if bloque_principal is None:
        raise ValueError(
            "No se pudo identificar el contenido principal de la publicación."
        )

    enlace_autor = bloque_principal.select_one("h2 a")
    autor_publicacion = _texto(enlace_autor)
    texto_publicacion = _texto(bloque_principal.select_one("h1"))

    tiempo_publicacion = bloque_principal.select_one("time[datetime]")
    instante_publicacion = tiempo_publicacion.get("datetime")
    fecha_publicacion = _fecha_local(instante_publicacion)

    evidencias = []

    for bloque in bloques:
        if bloque is bloque_principal:
            continue

        tiempo = bloque.select_one("time[datetime]")
        enlace_comentario = tiempo.find_parent("a") if tiempo else None

        if enlace_comentario is None:
            continue

        direccion = enlace_comentario.get("href", "")
        coincidencia_comentario = re.search(
            rf"/p/{re.escape(codigo_publicacion)}/c/(\d+)/",
            direccion,
        )

        if not coincidencia_comentario:
            continue

        autor = _texto(bloque.select_one("h3 a"))
        contenido = _texto(bloque.select_one("span._ap3a"))

        if not autor or not contenido:
            continue

        instante_comentario = tiempo.get("datetime")
        identificador = coincidencia_comentario.group(1)

        evidencias.append(
            EvidenciaAdquirida(
                fuente="INSTAGRAM",
                formato="COMENTARIO",
                contenido=contenido,
                autor=autor,
                fecha=_fecha_local(instante_comentario),
                identificador_origen=f"{codigo_publicacion}/c/{identificador}",
                atributos={
                    "fecha_hora_original": instante_comentario,
                    "url_comentario": (
                        f"{url_publicacion}c/{identificador}/"
                    ),
                },
            )
        )

    # El texto visible puede indicar un número de interacciones,
    # pero no garantiza que sea el total completo de la publicación.
    texto_visible = _texto(contenedor) or ""
    referencia_comentarios = re.search(
        r"(\d[\d.,]*)\s+comentarios de Facebook",
        texto_visible,
        flags=re.IGNORECASE,
    )

    metricas = {
        "comentarios_recuperados": len(evidencias),
        "comentarios_totales_instagram": None,
        "reacciones": None,
        "compartidos": None,
        "referencias_externas": {
            "facebook_comentarios": {
                "valor": (
                    int(referencia_comentarios.group(1).replace(".", "").replace(",", ""))
                    if referencia_comentarios else None
                ),
                "texto_origen": (
                    referencia_comentarios.group(0)
                    if referencia_comentarios else None
                ),
                "verificado": False,
            }
        },
    }

    advertencias = [
        "La captura representa una vista parcial de la publicación.",
        "Los comentarios recuperados no representan necesariamente la totalidad.",
        "Las reacciones no se interpretan como apoyo o rechazo.",
        "La fecha local se calcula en America/Argentina/Buenos_Aires.",
        "El origen declarado en MHTML no acredita autenticidad del archivo.",
    ]

    if referencia_comentarios:
        advertencias.append(
            "El contador identificado corresponde a comentarios de Facebook; "
            "no se interpreta como total de comentarios de Instagram."
        )

    return ResultadoAdquisicion(
        plataforma="INSTAGRAM",
        formato="MHTML",
        url_origen=url_publicacion,
        titulo=_texto(sopa.title),
        fecha_publicacion=fecha_publicacion,
        contenido_principal={
            "autor": autor_publicacion,
            "texto": texto_publicacion,
            "fecha_hora_original": instante_publicacion,
            "identificador_origen": codigo_publicacion,
        },
        evidencias=evidencias,
        metricas=metricas,
        cobertura="PARCIAL_NO_VERIFICADA",
        advertencias=advertencias,
    )
