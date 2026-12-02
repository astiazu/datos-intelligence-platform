"""Resolución versionada de períodos y continuidad para Búsqueda Digital.

El módulo es puro salvo las funciones explícitas de compatibilidad de inventario.
No ejecuta proveedores ni altera inventarios documentales.
"""
from __future__ import annotations

import hashlib
import json
import os
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from typing import Any

VERSION_RESOLUTOR = "BD-PERIODOS-1"
VERSION_HUELLA_MARCO = "MARCO-EMM-FP-1"


def normalizar_marco(marco: dict[str, Any]) -> dict[str, Any]:
    """Representación canónica que incluye todas las dimensiones estructuradas."""
    if not isinstance(marco, dict):
        raise ValueError("Marco estructurado inválido")

    def dimension(nombre: str) -> list[str]:
        valores = marco.get(nombre)
        if not isinstance(valores, list) or not valores:
            raise ValueError(f"El Marco requiere la dimensión {nombre}")
        canonicos = set()
        for valor in valores:
            texto = " ".join(unicodedata.normalize("NFC", str(valor)).split()).casefold()
            if texto:
                canonicos.add(texto)
        if not canonicos:
            raise ValueError(f"La dimensión {nombre} está vacía")
        return sorted(canonicos)

    return {
        "version_huella": VERSION_HUELLA_MARCO,
        "version_marco": str(marco.get("version") or "DESCONOCIDA"),
        "entidades": dimension("entidades"),
        "contextos": dimension("contextos"),
        "territorios": dimension("territorios"),
        "regla_contextos": str(marco.get("regla_contextos") or ""),
    }


def huella_marco(marco: dict[str, Any]) -> str:
    serializado = json.dumps(normalizar_marco(marco), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()


def _fecha(valor: date | str | None, nombre: str) -> date | None:
    if valor is None:
        return None
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor))
    except ValueError as exc:
        raise ValueError(f"{nombre} debe usar YYYY-MM-DD") from exc


def _menos_anios(fecha: date, anios: int) -> date:
    try:
        return fecha.replace(year=fecha.year - anios)
    except ValueError:  # 29 de febrero en un año no bisiesto.
        return fecha.replace(year=fecha.year - anios, day=28)


def solapamiento_configurado(valor: int | None = None) -> int:
    if valor is None:
        texto = os.getenv("DATOS_BUSQUEDA_SOLAPAMIENTO_DIAS", "7")
        try:
            valor = int(texto)
        except ValueError as exc:
            raise ValueError("DATOS_BUSQUEDA_SOLAPAMIENTO_DIAS debe ser entero") from exc
    if valor < 0 or valor > 365:
        raise ValueError("El solapamiento debe estar entre 0 y 365 días")
    return valor


def evaluar_estado_operativo(diagnosticos: list[dict[str, Any] | None]) -> dict[str, Any]:
    """Evalúa finalización de consultas; no infiere exhaustividad temporal."""
    errores = []
    pendientes = []
    estados = []
    for diagnostico in diagnosticos:
        if not isinstance(diagnostico, dict):
            continue
        estado = str(diagnostico.get("estado") or "").upper()
        if estado:
            estados.append(estado)
        fallidas = diagnostico.get("consultas_fallidas") or []
        if isinstance(fallidas, list):
            errores.extend(fallidas)
        elif isinstance(fallidas, (int, float)) and fallidas:
            errores.append({"consultas_fallidas": fallidas})
        pendientes.extend(diagnostico.get("operaciones_pendientes") or [])
    incompletos = {"PARCIAL", "PARCIAL_SIN_AVANCE", "PARCIAL_LIMITE_SEGURIDAD", "NO_DISPONIBLE", "ERROR"}
    completa = not errores and not pendientes and not any(
        estado in incompletos or estado.startswith("PARCIAL") for estado in estados
    )
    return {
        "estado_operativo": "COMPLETADA" if completa else "PARCIAL_O_PENDIENTE",
        "consultas_fallidas": errores,
        "operaciones_pendientes": pendientes,
        "cobertura_temporal": "NO_ACREDITADA",
    }


def resolver_periodo(
    marco: dict[str, Any], *, desde: date | str | None = None,
    hasta: date | str | None = None, inventario: dict[str, Any] | None = None,
    hoy: date | None = None, solapamiento_dias: int | None = None,
    ampliacion_historica: bool = False,
) -> dict[str, Any]:
    """Resuelve el período solicitado y la ventana efectiva, sin inferir cobertura."""
    hoy = hoy or date.today()
    inicio_explicito, fin_explicito = _fecha(desde, "desde"), _fecha(hasta, "hasta")
    if (inicio_explicito is None) != (fin_explicito is None):
        raise ValueError("Debe proporcionar desde y hasta juntos")
    if inicio_explicito and inicio_explicito > fin_explicito:
        raise ValueError("La fecha inicial es posterior a la final")
    solapamiento = solapamiento_configurado(solapamiento_dias)
    huella = huella_marco(marco)
    base = {
        "version_resolutor": VERSION_RESOLUTOR,
        "version_huella_marco": VERSION_HUELLA_MARCO,
        "huella_marco": huella,
        "identidad_inventario": (inventario or {}).get("identidad_inventario") or f"DATOS:{huella}",
        "modalidad": None,
        "periodo_solicitado": None,
        "periodo_heredado": None,
        "ventana_efectiva_descubrimiento": None,
        "solapamiento_dias": solapamiento,
        "limite_operativo_descubrimiento": None,
        "ventanas_pendientes": list((inventario or {}).get("ventanas_pendientes") or []),
        "cobertura_temporal": "NO_ACREDITADA",
        "proveedores": dict((inventario or {}).get("proveedores") or {}),
        "fecha_actualizacion_metricas": (inventario or {}).get("fecha_actualizacion_metricas"),
        "fecha_ejecucion_descubrimiento": (inventario or {}).get("fecha_ejecucion_descubrimiento"),
        "ventana_ultima_ejecucion": (inventario or {}).get("ventana_ultima_ejecucion"),
        "fecha_consolidacion": (inventario or {}).get("fecha_consolidacion"),
        "identidad_consolidacion": (inventario or {}).get("identidad_consolidacion"),
    }
    limite = _fecha((inventario or {}).get("limite_operativo_descubrimiento"), "límite operativo")
    legado = bool(inventario and inventario.get("origen") == "META_AI" and not limite)
    if ampliacion_historica:
        if not inicio_explicito:
            raise ValueError("La ampliación histórica requiere --desde y --hasta explícitos")
        modalidad = "AMPLIACION_HISTORICA"
        inicio, fin = inicio_explicito, min(fin_explicito, hoy)
    elif inventario:
        modalidad = "ACTUALIZACION_RECIENTE"
        if legado:
            periodo_origen = inventario.get("periodo_original") or {}
            fin_heredado = _fecha(periodo_origen.get("hasta"), "período original hasta")
            if not fin_heredado:
                raise ValueError("El inventario Meta AI legado no contiene fecha final original")
            base["periodo_heredado"] = {
                "hasta": fin_heredado.isoformat(),
                "origen": "PERIODO_HEREDADO_META_AI",
                "cobertura_acreditada": False,
            }
            limite = fin_heredado
        if inicio_explicito:
            inicio, fin = inicio_explicito, min(fin_explicito, hoy)
        elif limite is None:
            inicio, fin = _menos_anios(hoy, 2), hoy
        else:
            inicio, fin = limite - timedelta(days=solapamiento), hoy
        base["periodo_solicitado"] = {"desde": inicio.isoformat(), "hasta": fin.isoformat()}
    else:
        modalidad = "INICIAL"
        inicio = inicio_explicito or _menos_anios(hoy, 2)
        fin = min(fin_explicito, hoy) if fin_explicito else hoy
        base["periodo_solicitado"] = {"desde": inicio.isoformat(), "hasta": fin.isoformat()}
    if inicio > fin:
        raise ValueError("La ventana resuelta comienza después de su fecha final")
    base["modalidad"] = modalidad
    ventana_reciente = {"desde": inicio.isoformat(), "hasta": fin.isoformat()}
    base["ventana_efectiva_descubrimiento"] = ventana_reciente
    base["limite_operativo_descubrimiento"] = limite.isoformat() if limite else None
    pendientes = base["ventanas_pendientes"]
    if pendientes and not ampliacion_historica:
        base["ventana_reintento"] = pendientes[0]
        pendiente = pendientes[0]
        if pendiente.get("desde") and pendiente.get("hasta"):
            base["ventana_actualizacion_reciente"] = ventana_reciente
            base["ventana_efectiva_descubrimiento"] = {
                "desde": pendiente["desde"], "hasta": pendiente["hasta"],
            }
    return base


def seleccionar_ejecucion_externa(
    raiz: Path, marco: dict[str, Any], inventario_id: str | None = None,
) -> dict[str, Any] | None:
    """Selecciona la última ejecución y recupera el período original estable."""
    objetivo = huella_marco(marco)
    candidatos = []
    for ruta in raiz.glob("*/ejecuciones/*.json"):
        try:
            registro = json.loads(ruta.read_text(encoding="utf-8"))
            respuesta = registro["respuesta"]
            fuente = respuesta["informe_flash_indice"]["marco"]
            consulta = fuente.get("consulta")
            from app.services.web.verificacion_marco_busqueda import marco_operativo
            candidato = marco_operativo(consulta)
            if huella_marco(candidato) != objetivo:
                continue
            if inventario_id and registro.get("inventario_id") != inventario_id:
                continue
            candidatos.append(registro)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    ids = {registro.get("inventario_id") for registro in candidatos}
    if len(ids) > 1:
        raise ValueError("Hay varios inventarios externos compatibles; indique --inventario-id")
    if not candidatos:
        return None
    # El identificador de ejecución incorpora instante UTC; no se usa guardado_en.
    registro = max(candidatos, key=lambda item: item.get("ejecucion_id", ""))
    seleccionado = registro.get("inventario_id")
    if not seleccionado:
        raise ValueError("La ejecución externa no contiene inventario_id")

    ruta_inventario = (
        raiz / seleccionado / f"inventario_externo_{seleccionado}.json"
    )
    try:
        contenido = ruta_inventario.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ValueError(
            f"No se encontró el inventario original {seleccionado}"
        ) from exc
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"El inventario original {seleccionado} no está codificado en UTF-8"
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"No se pudo leer el inventario original {seleccionado}"
        ) from exc

    try:
        inventario = json.loads(contenido)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"El JSON del inventario original {seleccionado} no es válido"
        ) from exc
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"El JSON del inventario original {seleccionado} no es válido"
        ) from exc

    if not isinstance(inventario, dict):
        raise ValueError(
            f"La estructura del inventario original {seleccionado} es incorrecta"
        )
    if inventario.get("inventario_id") != seleccionado:
        raise ValueError(
            "El inventario original no coincide con la ejecución seleccionada"
        )

    marco_original = inventario.get("marco")
    if not isinstance(marco_original, dict):
        raise ValueError("El Marco original del inventario está ausente o es incorrecto")
    consulta_original = marco_original.get("consulta")
    if not isinstance(consulta_original, str) or not consulta_original.strip():
        raise ValueError("El Marco original del inventario está ausente o es incorrecto")
    try:
        marco_original_normalizado = marco_operativo(consulta_original)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            "El Marco original del inventario es incompatible con la selección"
        ) from exc
    if huella_marco(marco_original_normalizado) != objetivo:
        raise ValueError(
            "El Marco del inventario original no coincide con la selección"
        )

    manifiesto = inventario.get("manifiesto_original")
    if not isinstance(manifiesto, dict):
        raise ValueError("El manifiesto original está ausente o es incorrecto")
    periodo_manifiesto = manifiesto.get("periodo")
    if not isinstance(periodo_manifiesto, dict):
        raise ValueError("El período original del manifiesto está ausente o es incorrecto")
    if "inicio" not in periodo_manifiesto or "fin" not in periodo_manifiesto:
        raise ValueError("Período original incompleto")
    if periodo_manifiesto["inicio"] is None or periodo_manifiesto["fin"] is None:
        raise ValueError("Las fechas del período original no pueden ser nulas")
    try:
        desde_original = _fecha(
            periodo_manifiesto["inicio"],
            "inicio del período original",
        )
        hasta_original = _fecha(
            periodo_manifiesto["fin"],
            "fin del período original",
        )
    except ValueError as exc:
        raise ValueError(f"Fechas inválidas del período original: {exc}") from exc
    if desde_original is None or hasta_original is None:
        raise ValueError("Período original incompleto")
    if desde_original > hasta_original:
        raise ValueError("Período original invertido")

    periodo_normalizado = marco_original.get("periodo")
    if not isinstance(periodo_normalizado, dict):
        raise ValueError("El período normalizado del Marco está ausente o es incorrecto")
    if "desde" not in periodo_normalizado or "hasta" not in periodo_normalizado:
        raise ValueError("El período normalizado del Marco está incompleto")
    if periodo_normalizado["desde"] is None or periodo_normalizado["hasta"] is None:
        raise ValueError("Las fechas del período normalizado no pueden ser nulas")
    try:
        desde_normalizado = _fecha(
            periodo_normalizado["desde"], "período normalizado desde"
        )
        hasta_normalizado = _fecha(
            periodo_normalizado["hasta"], "período normalizado hasta"
        )
    except ValueError as exc:
        raise ValueError(f"Fechas inválidas del período normalizado: {exc}") from exc
    if (
        desde_normalizado != desde_original
        or hasta_normalizado != hasta_original
    ):
        raise ValueError(
            "El período normalizado no coincide con el manifiesto original"
        )

    respuesta = registro["respuesta"]
    metadata = respuesta.get("metadata_busqueda") or {}
    return {
        "inventario_id": seleccionado,
        "ejecucion_id": registro["ejecucion_id"],
        "identidad_inventario": seleccionado,
        "origen": "META_AI",
        "periodo_original": {
            "desde": desde_original.isoformat(),
            "hasta": hasta_original.isoformat(),
        },
        "limite_operativo_descubrimiento": metadata.get("limite_operativo_descubrimiento"),
        "ventanas_pendientes": metadata.get("ventanas_pendientes") or [],
        "ventana_ultima_ejecucion": metadata.get("ventana_ultima_ejecucion"),
        "fecha_actualizacion_metricas": metadata.get("fecha_actualizacion_metricas"),
        "fecha_ejecucion_descubrimiento": metadata.get("fecha_ejecucion_descubrimiento"),
        "fecha_consolidacion": metadata.get("fecha_consolidacion"),
        "identidad_consolidacion": metadata.get("identidad_consolidacion"),
        "proveedores": metadata.get("proveedores") or {},
        "metadata_busqueda": metadata,
    }
