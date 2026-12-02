"""Lectura longitudinal, sin escrituras, de inventarios externos archivados.

No altera acreditaciones, inventarios, ni historiales técnicos.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

_RAIZ = Path(__file__).resolve().parents[2] / "storage" / "importaciones_externas"
_INDICADORES = ("visualizaciones", "me_gusta", "comentarios", "compartidos", "reacciones")
_ID_INVENTARIO = re.compile(r"^[0-9a-f]{24}$")


def _url_clave(url: str) -> str:
    """Normalización conservadora: no elimina parámetros identificadores."""
    valor = str(url or "").strip()
    try:
        partes = urlsplit(valor)
    except ValueError:
        return ""
    if partes.scheme.lower() not in ("http", "https") or not partes.hostname:
        return ""
    host = partes.netloc.lower()
    ruta = partes.path.rstrip("/") or "/"
    return urlunsplit((partes.scheme.lower(), host, ruta, partes.query, ""))


def _fecha(valor: object) -> str | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        fecha = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            return None
        return fecha.isoformat()
    except ValueError:
        return None


def _numero(valor: object) -> bool:
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and math.isfinite(valor) and valor >= 0)


def leer_evolucion_inventario(
    inventario_id: str,
    urls: list[str],
    *,
    raiz: Path | None = None,
) -> dict:
    """Devuelve lecturas del índice para las URL solicitadas, con auditoría.

    Una ejecución no equivale a una captura. Si falta fecha de captura,
    la observación queda diferenciada como fecha de recuperación o archivo.
    """
    if not _ID_INVENTARIO.fullmatch(inventario_id):
        raise ValueError("Identificador de inventario inválido")
    claves = {_url_clave(u) for u in urls}
    claves.discard("")
    if not claves:
        raise ValueError("No se recibieron URL válidas")

    carpeta = (raiz or _RAIZ) / inventario_id / "ejecuciones"
    if not carpeta.is_dir():
        raise FileNotFoundError("No existe el historial del inventario solicitado")

    observaciones: list[dict] = []
    auditoria: list[dict] = []
    vistos: set[tuple] = set()
    ejecuciones_validas = 0

    for archivo in sorted(carpeta.glob("*.json")):
        try:
            registro = json.loads(archivo.read_text(encoding="utf-8"))
            if (registro.get("version") != 1 or registro.get("inventario_id") != inventario_id
                    or registro.get("ejecucion_id") != archivo.stem):
                auditoria.append({"archivo": archivo.name, "motivo": "IDENTIDAD_EJECUCION_INVALIDA"})
                continue
            respuesta = registro["respuesta"]
            indice = respuesta["informe_flash_indice"]
            evidencias = indice["evidencias"]
            if not isinstance(evidencias, list):
                raise TypeError("evidencias no es una lista")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            auditoria.append({"archivo": archivo.name, "motivo": "ARCHIVO_ILEGIBLE", "tipo": type(exc).__name__})
            continue

        ejecuciones_validas += 1
        ids_ejecucion: set[str] = set()
        for evidencia in evidencias:
            if not isinstance(evidencia, dict):
                continue
            url = _url_clave(evidencia.get("url"))
            if url not in claves:
                continue
            if url in ids_ejecucion:
                auditoria.append({"ejecucion_id": registro["ejecucion_id"], "url": url,
                                  "motivo": "PUBLICACION_DUPLICADA_EN_EJECUCION"})
                continue
            ids_ejecucion.add(url)
            datos = evidencia.get("datos")
            if not isinstance(datos, dict):
                continue
            heredadas = evidencia.get("metricas_historicas_conservadas") or {}
            if not isinstance(heredadas, dict):
                heredadas = {}
            procedencias = datos.get("procedencia_metrica") or {}
            if not isinstance(procedencias, dict):
                procedencias = {}

            for indicador in _INDICADORES:
                valor = datos.get(indicador)
                if not _numero(valor):
                    continue
                if indicador in heredadas:
                    auditoria.append({"ejecucion_id": registro["ejecucion_id"], "url": url,
                                      "indicador": indicador, "motivo": "METRICA_HEREDADA_NO_ES_NUEVA_LECTURA"})
                    continue
                origen = procedencias.get(indicador) or {}
                if not isinstance(origen, dict):
                    origen = {}
                captura = _fecha(origen.get("capturado_en"))
                recuperacion = _fecha(datos.get("recuperado_en"))
                archivo_fecha = _fecha(registro.get("guardado_en"))
                fecha = captura or recuperacion or archivo_fecha
                tipo_fecha = ("CAPTURA" if captura else "RECUPERACION" if recuperacion else
                              "ARCHIVO" if archivo_fecha else "SIN_FECHA")
                if not fecha:
                    auditoria.append({"ejecucion_id": registro["ejecucion_id"], "url": url,
                                      "indicador": indicador, "motivo": "SIN_FECHA_UTILIZABLE"})
                    continue
                # Duplicados de una misma captura entre ejecuciones: no se cuentan dos veces.
                identidad = (url, indicador, fecha, valor, origen.get("fuente") or datos.get("fuente"))
                if identidad in vistos:
                    auditoria.append({"ejecucion_id": registro["ejecucion_id"], "url": url,
                                      "indicador": indicador, "motivo": "LECTURA_REPETIDA"})
                    continue
                vistos.add(identidad)
                observaciones.append({
                    "url": url,
                    "plataforma": datos.get("plataforma") or evidencia.get("plataforma"),
                    "indicador": indicador,
                    "valor": valor,
                    "fecha": fecha,
                    "tipo_fecha": tipo_fecha,
                    "capturado_en": captura,
                    "recuperado_en": recuperacion,
                    "guardado_en": archivo_fecha,
                    "fuente": origen.get("fuente") or datos.get("fuente"),
                    "literal": origen.get("literal"),
                    "identidad_metrica": origen.get("identidad"),
                    "identidad_verificada": datos.get("identidad_verificada") is True,
                    "metricas_atribuibles": datos.get("metricas_atribuibles") is True,
                    "inventario_id": inventario_id,
                    "ejecucion_id": registro["ejecucion_id"],
                    "origen": "INVENTARIO_EXTERNO",
                })

    observaciones.sort(key=lambda o: (o["fecha"], o["url"], o["indicador"]))
    return {
        "inventario_id": inventario_id,
        "ejecuciones_validas": ejecuciones_validas,
        "total_observaciones": len(observaciones),
        "observaciones": observaciones,
        "auditoria": auditoria,
    }
