# app\adquisicion_social\registro_adaptadores.py


"""Registro de adaptadores de adquisición disponibles.

No analiza sentimientos ni ejecuta modelos de IA.
"""
from __future__ import annotations

from pathlib import Path
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit



from app.adquisicion_social.contrato_evidencias import (
    ResultadoAdquisicion,
    adquirir_facebook_mhtml,
)
from app.adquisicion_social.plataformas.instagram import adquirir_instagram_mhtml

class FormatoNoSoportado(ValueError):
    pass

def validar_origen_facebook_bytes(datos: bytes) -> None:
    """Verifica el origen Facebook declarado en las cabeceras MHTML."""
    mensaje = BytesParser(policy=policy.default).parsebytes(
        datos, headersonly=True
    )

    origen = (
        mensaje.get("Snapshot-Content-Location")
        or mensaje.get("Content-Location")
    )

    if not origen:
        raise FormatoNoSoportado(
            "No pudimos verificar que esta captura provenga de Facebook."
        )

    try:
        url = urlsplit(str(origen).strip())
        host = (url.hostname or "").lower()
        valido = (
            url.scheme == "https"
            and (host == "facebook.com" or host.endswith(".facebook.com"))
        )
    except ValueError:
        valido = False

    if not valido:
        raise FormatoNoSoportado(
            "Esta captura no corresponde a una página de Facebook."
        )


def validar_origen_facebook(archivo: Path) -> None:
    """Valida el archivo mediante el mismo criterio que la API."""
    validar_origen_facebook_bytes(archivo.read_bytes())

    
    
def adquirir_archivo(
    ruta: str | Path,
    *,
    plataforma: str,
) -> ResultadoAdquisicion:
    archivo = Path(ruta)
    plataforma_normalizada = plataforma.strip().upper()

    if not archivo.is_file():
        raise FileNotFoundError(
            f"No se encontró el archivo: {archivo.name}"
        )

    if (
        plataforma_normalizada == "FACEBOOK"
        and archivo.suffix.lower() in (".mhtml", ".mht")
    ):
        validar_origen_facebook(archivo)
        return adquirir_facebook_mhtml(archivo)

    if (
        plataforma_normalizada == "INSTAGRAM"
        and archivo.suffix.lower() in (".mhtml", ".mht")
    ):
        return adquirir_instagram_mhtml(archivo)
        
    raise FormatoNoSoportado(
        "Todavía no disponemos de un extractor validado "
        f"para {plataforma_normalizada} / {archivo.suffix.lower()}."
    )