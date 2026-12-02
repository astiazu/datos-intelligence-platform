
"""Lecturas candidatas de métricas en metadatos HTML de una URL Facebook.

No sustituye la acreditación de identidad ni convierte metadatos en API oficial.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse
from app.services.web.extractor_facebook_publico import ExtractorFacebookPublico

PATRON = re.compile(r"(?P<numero>\d[\d.,\s\u00a0]*?)\s*(?P<unidad>mil|millones|k|m)?\s+(?P<tipo>reacciones|reactions|comentarios|comments|compartidos|shares|reproducciones|visualizaciones|vistas|views|plays)\b", re.I)
MAPA = {"reacciones": "reacciones", "reactions": "reacciones", "comentarios": "comentarios", "comments": "comentarios", "compartidos": "compartidos", "shares": "compartidos", "reproducciones": "visualizaciones", "visualizaciones": "visualizaciones", "vistas": "visualizaciones", "views": "visualizaciones", "plays": "visualizaciones"}


def _numero(literal: str, unidad: str | None) -> int | None:
    limpio = literal.strip().replace("\u00a0", "").replace(" ", "")
    if not limpio:
        return None
    if unidad:
        # 1,8 mil; 1.8 mil; 23 mil
        decimal = limpio.replace(",", ".")
        if decimal.count(".") > 1:
            return None
        return round(float(decimal) * (1_000_000 if unidad.lower() in ("millones", "m") else 1000))
    return int(limpio.replace(".", "").replace(",", ""))


def extraer_candidatos_html_facebook(url: str, verificacion: dict | None) -> dict:
    """Extrae solo la cabecera de contadores de og:description, nunca el cuerpo libre.

    Exige HTML obtenido directamente de la URL Facebook y devuelve candidatos
    pendientes de cotejo, sin modificar datos DOM históricos.
    """
    if not isinstance(verificacion, dict) or verificacion.get("estado") != "TEXTO_PUBLICO":
        return {}
    if (urlparse(url).hostname or "").lower() not in {"facebook.com", "www.facebook.com", "m.facebook.com", "web.facebook.com"}:
        return {}
    descripcion = str(verificacion.get("descripcion") or "")
    # Cabecera Open Graph: "23 mil reproducciones · 202 reacciones | texto...".
    cabecera = descripcion.split("|", 1)[0].strip()
    if not cabecera or len(cabecera) > 150 or not re.match(r"^\d", cabecera):
        return {}
    partes = re.split(r"\s*[·•]\s*", cabecera)
    if not 1 <= len(partes) <= 4:
        return {}
    candidatos = {}
    for parte in partes:
        m = PATRON.fullmatch(parte.strip())
        if not m:
            return {}
        campo = MAPA[m.group("tipo").lower()]
        if campo in candidatos:
            return {}
        try:
            valor = _numero(m.group("numero"), m.group("unidad"))
        except ValueError:
            return {}
        if valor is None:
            return {}
        candidatos[campo] = {
            "valor": valor,
            "literal": parte.strip(),
            "fuente": "HTML_PUBLICO_URL_OG_DESCRIPTION",
            "estado": "CANDIDATO_IDENTIDAD_PENDIENTE",
            "url_consultada": url,
        }
    return candidatos


def _identidad_html(url: str, verificacion: dict) -> tuple[bool, str]:
    """Acredita el mismo ID de publicación con URL canónica/og:url.

    Una respuesta 200 a la URL solicitada no demuestra por sí sola
    que los metadatos correspondan a esa publicación.
    """
    esperado = ExtractorFacebookPublico.identificar_publicacion(url)
    if not esperado:
        return False, "URL_ORIGEN_SIN_IDENTIFICADOR"
    urls = verificacion.get("urls_identidad_html") or []
    identidades = []
    for item in urls:
        if not isinstance(item, dict):
            continue
        u = str(item.get("url") or "")
        if (urlparse(u).hostname or "").lower() not in {
            "facebook.com", "www.facebook.com", "m.facebook.com", "web.facebook.com"
        }:
            continue
        ident = ExtractorFacebookPublico.identificar_publicacion(u)
        if ident:
            identidades.append(ident)
    if not identidades:
        # Solo lectura directa HTTP 200, sin redirecciones, con ID en la
        # URL efectiva. No equivale a certificación canónica: se etiqueta.
        respuesta = str(verificacion.get("url_respuesta") or "")
        if (urlparse(respuesta).hostname or "").lower() in {
            "facebook.com", "www.facebook.com", "m.facebook.com", "web.facebook.com"
        } and ExtractorFacebookPublico.identificar_publicacion(respuesta) == esperado:
            return True, "ATRIBUCION_URL_DIRECTA_HTML_SIN_CANONICA"
        return False, "SIN_IDENTIFICADOR_EN_METADATOS_HTML"
    if any(ident != esperado for ident in identidades):
        return False, "IDENTIFICADOR_HTML_DIFERENTE"
    return True, "IDENTIDAD_CANONICA_HTML_COINCIDENTE"


def conciliar_facebook(evidencia: dict) -> None:
    """Selecciona contadores HTML identificados, conservando históricos.

    Reacciones se guardan separadas de me_gusta. La selección no
    certifica autoría ni pertenencia al Marco EMM.
    """
    if evidencia.get("plataforma") != "FACEBOOK" or not evidencia.get("identificador_tecnico"):
        return
    verificacion = evidencia.get("verificacion_url")
    candidatos = extraer_candidatos_html_facebook(evidencia.get("url", ""), verificacion)
    if not candidatos:
        return
    datos = evidencia.get("datos") if isinstance(evidencia.get("datos"), dict) else {}
    datos = dict(datos)
    acreditada, motivo = _identidad_html(evidencia.get("url", ""), verificacion)
    equivalencias = {
        "reacciones": "me_gusta",
        "comentarios": "comentarios", 
        "compartidos": "compartidos", 
        "visualizaciones": "visualizaciones"
        }
    diferencias = {}
    lecturas = {}
    for campo, registro in candidatos.items():
        destino = equivalencias[campo]
        anterior = datos.get(destino)
        if anterior is not None and anterior != registro["valor"]:
            diferencias[campo] = {"dom_o_historico": anterior, "html": registro["valor"]}
        registro["valor_dom_o_historico"] = anterior
        if campo == "reacciones":
            registro["advertencia"] = "REACCIONES_NO_EQUIVALEN_NECESARIAMENTE_A_ME_GUSTA"
        registro["estado"] = "ATRIBUIDO_IDENTIDAD_HTML" if acreditada else "CANDIDATO_IDENTIDAD_PENDIENTE"
        if not acreditada:
            continue
        # La última lectura válida prevalece.
        # La fecha de guardado no sustituye la fecha de recuperación.
        procedencias = datos.get("procedencia_metrica") or {}
        procedencia_anterior = procedencias.get(destino) or {}
        heredadas = datos.get("metricas_heredadas") or {}
        herencia = heredadas.get(destino) or {}

        fecha_anterior = (
            procedencia_anterior.get("capturado_en")
            or procedencia_anterior.get("recuperado_en")
            or herencia.get("recuperado_en")
            or herencia.get("guardado_en")
            or datos.get("recuperado_en")
        )

        fecha_html = verificacion.get("consultado_en")

        html_anterior = False

        if fecha_anterior and fecha_html:
            try:
                anterior_dt = datetime.fromisoformat(
                    str(fecha_anterior).replace("Z", "+00:00")
                )
                html_dt = datetime.fromisoformat(
                    str(fecha_html).replace("Z", "+00:00")
                )

                html_anterior = html_dt < anterior_dt

            except (ValueError, TypeError):
                pass

        anterior_valido = (
            isinstance(anterior, int)
            and not isinstance(anterior, bool)
            and anterior >= 0
        )

        registro["seleccion_vigente"] = not (
            anterior_valido and html_anterior
        )
        if anterior is not None:
            lecturas[campo] = {"valor_anterior": anterior, "guardado_en": evidencia.get("guardado_en"), "fuente": datos.get("fuente")}
        if campo == "reacciones":
            if registro["seleccion_vigente"]:
                datos["reacciones"] = registro["valor"]
            else:
                datos.pop("reacciones", None)
        elif registro["seleccion_vigente"]:
            datos[destino] = registro["valor"]
            if campo == "visualizaciones":
                datos["visualizaciones_aproximado"] = bool(re.search(r"\b(mil|millones|k|m)\b", registro["literal"], re.I))
        registro["procedencia_metrica"] = {
            "fuente": registro["fuente"],
            "url_consultada": evidencia.get("url"),
            "identidad": motivo,
            "capturado_en": verificacion.get("consultado_en"),
            "literal": registro["literal"],
        }

        registro["aproximado"] = bool(
            re.search(
                r"\b(mil|millones|k|m)\b",
                registro["literal"],
                re.I,
            )
        )

        if not registro["seleccion_vigente"]:
            if campo == "reacciones":
                procedencias = dict(
                    datos.get("procedencia_metrica") or {}
                )
                procedencias.pop("reacciones", None)
                datos["procedencia_metrica"] = procedencias
                datos.pop("reacciones_aproximado", None)

            continue

        datos.setdefault("procedencia_metrica", {})[campo] = dict(
            registro["procedencia_metrica"]
        )

        datos[f"{campo}_aproximado"] = registro["aproximado"]
        # Una captura HTML fechada sustituye la condición
        # de herencia únicamente del indicador recuperado.
        if verificacion.get("consultado_en"):
            heredadas = datos.get("metricas_heredadas")

            if isinstance(heredadas, dict):
                heredadas = dict(heredadas)
                heredadas.pop(campo, None)

                if heredadas:
                    datos["metricas_heredadas"] = heredadas
                else:
                    datos.pop("metricas_heredadas", None)

            if campo == "visualizaciones":
                datos["estado_visualizaciones"] = (
                    "ATRIBUIDO_IDENTIDAD_HTML"
                )
                        
    evidencia["metricas_html_candidatas"] = candidatos
    evidencia["discrepancias_metricas"] = diferencias
    evidencia["estado_conciliacion_metricas"] = motivo if acreditada else motivo
    if acreditada:
        if lecturas:
            datos.setdefault("lecturas_anteriores_conciliacion", {}).update(lecturas)
        evidencia["datos"] = datos
        evidencia["metricas_html_incorporadas"] = list(candidatos)


def persistir_lecturas_html_facebook(evidencia: dict) -> dict | None:
    """Persiste una captura HTML conciliada como observación técnica.

    No acredita identidad personal ni pertenencia al Marco.
    No transforma métricas heredadas en observaciones nuevas.
    """
    from app.services.cache_adquisicion_digital import (
        guardar,
        historial_metricas,
    )

    if evidencia.get("plataforma") != "FACEBOOK":
        return None

    if evidencia.get("estado_conciliacion_metricas") not in {
        "IDENTIDAD_CANONICA_HTML_COINCIDENTE",
        "ATRIBUCION_URL_DIRECTA_HTML_SIN_CANONICA",
    }:
        return None

    identificador = evidencia.get("identificador_tecnico")
    if not identificador:
        return None

    candidatos = evidencia.get("metricas_html_candidatas") or {}
    incorporadas = set(evidencia.get("metricas_html_incorporadas") or [])
    datos = evidencia.get("datos") or {}

    equivalencias = {
        "reacciones": "reacciones",
        "visualizaciones": "visualizaciones",
        "comentarios": "comentarios",
        "compartidos": "compartidos",
    }

    observacion = {
        "plataforma": "FACEBOOK",
        "identidad_publicacion": identificador,
        "identidad_verificada": False,
        "metricas_atribuibles": False,
        "fuente": "HTML_PUBLICO_URL_OG_DESCRIPTION",
        "recuperado_en": (
            evidencia.get("verificacion_url") or {}
        ).get("consultado_en"),
        "evidencia_contadores": {},
        "procedencia_metrica": {},
    }

    for origen, destino in equivalencias.items():
        if origen not in incorporadas:
            continue

        candidato = candidatos.get(origen)
        if not isinstance(candidato, dict):
            continue

        valor = candidato.get("valor")
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            continue

        observacion[destino] = valor
        procedencia = candidato.get("procedencia_metrica")

        if isinstance(procedencia, dict):
            observacion["procedencia_metrica"][destino] = dict(
                procedencia
            )       
        observacion["evidencia_contadores"][origen] = {
            "valor_literal": candidato.get("literal"),
            "estado_extraccion": candidato.get("estado"),
            "fuente": candidato.get("fuente"),
        }

        observacion[f"{destino}_aproximado"] = bool(
            candidato.get("aproximado", False)
        )

    indicadores = (
        "reacciones",
        "visualizaciones",
        "comentarios",
        "compartidos",
    )

    if not any(campo in observacion for campo in indicadores):
        return None

    clave = f"facebook-dom-b6236-v1|{identificador}"

    # Evitar duplicar la misma captura HTML en una reejecución.
    for registro in historial_metricas(clave):
        anterior = registro.get("contenido") or {}
        if anterior.get("fuente") != observacion["fuente"]:
            continue
        if anterior.get("recuperado_en") != observacion["recuperado_en"]:
            continue
        if all(
            anterior.get(campo) == observacion.get(campo)
            for campo in indicadores
        ):
            return None

    return guardar("metricas", clave, observacion)
