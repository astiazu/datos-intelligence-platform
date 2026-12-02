# app\services\cache_adquisicion_digital.py


"""Caché persistente para adquisiciones de Búsqueda Digital (sin consultas externas)."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

BASE = Path(__file__).resolve().parents[2] / "storage" / "cache_busqueda_digital"
_TIPOS = frozenset({"busquedas", "metricas", "perfiles_instagram",
                    "inventarios_externos", "evidencias_documentales", "archivos_importados",
                    "continuidad_busqueda"})
_LOCK = Lock()

_SIN_CONTROL_ANTECEDENTE = object()

class ConflictoActualizacionCache(RuntimeError):
    """El antecedente cambio durante la recuperacion."""

def _ruta(tipo: str, clave: str) -> Path:
    if tipo not in _TIPOS:
        raise ValueError("Tipo de caché no admitido")
    digest = hashlib.sha256(clave.encode("utf-8")).hexdigest()
    return BASE / tipo / f"{digest}.json"

def _carpeta_historica(tipo: str, clave: str) -> Path:
    if tipo not in _TIPOS:
        raise ValueError("Tipo de caché no admitido")
    digest = hashlib.sha256(clave.encode("utf-8")).hexdigest()
    return BASE / f"historico_{tipo}" / digest

def leer(tipo: str, clave: str) -> dict | None:
    ruta = _ruta(tipo, clave)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if not isinstance(datos, dict) or datos.get("version") != 1:
        raise ValueError(f"Registro de caché inválido: {ruta}")
    return datos


def historial(tipo: str, clave: str) -> list[dict]:
    """Recupera las observaciones históricas sin modificar archivos."""
    registros = []
    for ruta in sorted(_carpeta_historica(tipo, clave).glob("*.json")):
        try:
            dato = json.loads(ruta.read_text(encoding="utf-8"))
            if isinstance(dato, dict) and dato.get("version") == 1:
                registros.append(dato)
        except (OSError, ValueError):
            continue
    return registros


def historial_metricas(clave: str) -> list[dict]:
    """Compatibilidad con el endpoint histórico de métricas."""
    return historial("metricas", clave)

def leer_registros_metricas_por_clave() -> list[dict]:
    """Recupera registros actuales e historicos sin modificarlos.

    Conserva la clave de almacenamiento y la procedencia.
    Evita duplicar el registro actual cuando ya existe
    una copia identica en el historico.

    No decide identidad, acreditacion ni admision.
    """
    registros = []
    observaciones = set()

    carpetas = (
        ("HISTORICO", BASE / "historico_metricas"),
        ("CACHE_ACTUAL", BASE / "metricas"),
    )

    for origen, carpeta in carpetas:

        for ruta in sorted(carpeta.rglob("*.json")):

            try:
                registro = json.loads(
                    ruta.read_text(encoding="utf-8")
                )

            except (OSError, ValueError):
                continue

            if not isinstance(registro, dict):
                continue

            if registro.get("version") != 1:
                continue

            if not isinstance(
                registro.get("contenido"), dict
            ):
                continue

            clave = (
                ruta.parent.name
                if origen == "HISTORICO"
                else ruta.stem
            )

            if (
                len(clave) != 64
                or any(
                    c not in "0123456789abcdef"
                    for c in clave
                )
            ):
                continue

            firma = hashlib.sha256(
                json.dumps(
                    registro,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode("utf-8")
            ).hexdigest()

            identificador = (clave, firma)

            if (
                origen == "CACHE_ACTUAL"
                and identificador in observaciones
            ):
                continue

            observaciones.add(identificador)

            registros.append({
                "clave_cache": clave,
                "origen_cache": origen,
                "registro": registro,
            })

    return registros

def resolver_identidades_metricas(
    registros: list[dict],
    identidades_por_url: dict[str, str],
    plataforma: str,
) -> dict:
    """Asocia registros por identidad tecnica y clave de almacenamiento.

    No modifica registros originales.
    No acredita metricas retroactivamente.
    No incorpora publicaciones ajenas al corpus solicitado.
    """
    identidades_solicitadas = {
        identidad
        for identidad in identidades_por_url.values()
        if identidad
    }

    identidades_por_clave = {}

    # Asociaciones obtenidas desde las URLs del corpus.
    for url, identidad in identidades_por_url.items():

        if not url or not identidad:
            continue

        clave = hashlib.sha256(
            url.encode("utf-8")
        ).hexdigest()

        identidades_por_clave.setdefault(
            clave, set()
        ).add(identidad)

    # Asociaciones conservadas en los registros.
    registros_plataforma = []

    for item in registros:

        datos = item["registro"]["contenido"]

        if datos.get("plataforma") != plataforma:
            continue

        registros_plataforma.append(item)

        identidad = datos.get("identificador_tecnico")

        if (
            isinstance(identidad, str)
            and identidad.startswith(f"{plataforma}:")
            and identidad.split(":", 1)[1]
        ):
            identidades_por_clave.setdefault(
                item["clave_cache"], set()
            ).add(identidad)

    grupos = {}
    pendientes = []
    conflictos = []

    for item in registros_plataforma:

        clave = item["clave_cache"]

        identidades = identidades_por_clave.get(
            clave, set()
        )

        if len(identidades) > 1:
            conflictos.append({
                **item,
                "identidades_en_conflicto": sorted(
                    identidades
                ),
            })
            continue

        if not identidades:
            pendientes.append(item)
            continue

        identidad = next(iter(identidades))

        if identidad not in identidades_solicitadas:
            continue

        datos = item["registro"]["contenido"]

        if datos.get("identificador_tecnico") == identidad:
            metodo = "IDENTIFICADOR_DIRECTO"

        else:
            metodo = "ASOCIACION_POR_CLAVE_CACHE"

        grupos.setdefault(
            identidad, []
        ).append({
            **item,
            "identidad_asociada": identidad,
            "metodo_asociacion": metodo,
        })

    return {
        "grupos": grupos,
        "pendientes": pendientes,
        "conflictos": conflictos,
    }

def _snapshot(tipo: str, clave: str, registro: dict) -> None:
    """Crea una observación histórica independiente."""
    carpeta = _carpeta_historica(tipo, clave)
    carpeta.mkdir(parents=True, exist_ok=True)

    nombre = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        + "-" + uuid4().hex + ".json"
    )
    destino = carpeta / nombre
    temporal = carpeta / ("." + nombre + ".tmp")

    try:
        temporal.write_text(
            json.dumps(registro, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.link(temporal, destino)
    finally:
        temporal.unlink(missing_ok=True)


def guardar(
    tipo: str,
    clave: str,
    contenido: dict,
    *,
    antecedente_esperado=_SIN_CONTROL_ANTECEDENTE,
    conservar_conflicto: bool = False,
) -> dict:
    registro = {
        "version": 1,
        "guardado_en": datetime.now(timezone.utc).isoformat(),
        "contenido": contenido,
    }
    ruta = _ruta(tipo, clave)
    conflicto = False
    consolidar = tipo == "evidencias_documentales" and conservar_conflicto and bool(contenido.get("intento_id"))
    with _LOCK:
        vigente = leer(tipo, clave)
        conflicto = antecedente_esperado is not _SIN_CONTROL_ANTECEDENTE and vigente != antecedente_esperado
        if consolidar:
            observaciones = historial(tipo, clave)
            ids = {
                datos["intento_id"]
                for observacion in [*observaciones, vigente]
                if isinstance(observacion, dict)
                and isinstance(datos := observacion.get("contenido"), dict)
                and isinstance(datos.get("intento_id"), str)
                and datos["intento_id"]
            }
            intento_id = contenido["intento_id"]
            cantidad = len(ids | {intento_id})
            registro["contenido"] = {**contenido, "cantidad_intentos": cantidad}
            if conflicto:
                if intento_id not in ids:
                    _snapshot(tipo, clave, registro)
                if vigente is not None and isinstance(vigente.get("contenido"), dict):
                    registro = {**vigente, "contenido": {**vigente["contenido"], "cantidad_intentos": cantidad}}
        elif conflicto:
            if conservar_conflicto:
                _snapshot(tipo, clave, registro)
            raise ConflictoActualizacionCache(
                "El antecedente de cache cambio durante la recuperacion"
            )

        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.parent / f".{ruta.stem}-{uuid4().hex}.tmp"
        try:
            temporal.write_text(
                json.dumps(registro, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            if not (consolidar and conflicto and vigente is not None):
                # Preservar obligatoriamente el registro vigente
                # antes de autorizar su sustitucion.
                anterior = leer(tipo, clave)

                if anterior is not None:

                    observaciones = historial(tipo, clave)

                    antecedente_preservado = any(
                        observacion == anterior
                        for observacion in observaciones
                    )

                    if not antecedente_preservado:
                        _snapshot(tipo, clave, anterior)

                _snapshot(tipo, clave, registro)
            os.replace(temporal, ruta)
        finally:
            temporal.unlink(missing_ok=True)
    if conflicto:
        raise ConflictoActualizacionCache(
            "El antecedente de cache cambio durante la recuperacion"
        )
    return registro


# Importación documental dirigida. Estas funciones son aditivas: los consumidores
# históricos de leer/guardar/historial no necesitan cambiar.
def guardar_archivo_original(nombre: str, contenido: bytes) -> dict:
    """Preserva los bytes originales una sola vez, por SHA-256.

    No interpreta el contenido ni ejecuta búsquedas. Devuelve una referencia
    estable que puede asociarse a un inventario y sus evidencias derivadas.
    """
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("Nombre de archivo requerido")
    if not isinstance(contenido, bytes) or not contenido:
        raise ValueError("Archivo original vacío o inválido")
    if len(contenido) > 30 * 1024 * 1024:
        raise ValueError("Archivo original supera el límite de 30 MiB")

    digest = hashlib.sha256(contenido).hexdigest()
    destino = BASE / "originales" / f"{digest}.bin"
    with _LOCK:
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists():
            temporal = destino.parent / f".{digest}-{uuid4().hex}.tmp"
            try:
                temporal.write_bytes(contenido)
                try:
                    os.link(temporal, destino)  # Nunca reemplazar un original.
                except FileExistsError:
                    pass
            finally:
                temporal.unlink(missing_ok=True)
        if hashlib.sha256(destino.read_bytes()).hexdigest() != digest:
            raise ValueError("Integridad del archivo original comprometida")

    # No modificar una referencia existente al importar nuevamente los mismos bytes.
    previo = leer("archivos_importados", digest)
    if previo is None:
        guardar("archivos_importados", digest, {
            "sha256": digest,
            "nombre_original": Path(nombre).name,
            "tamano_bytes": len(contenido),
            "estado": "ORIGINAL_INMUTABLE",
        })
    return {"sha256": digest, "nombre_original": Path(nombre).name,
            "tamano_bytes": len(contenido), "ya_registrado": previo is not None}


def leer_archivo_original(sha256: str) -> bytes | None:
    """Devuelve los bytes originales y comprueba su integridad."""
    if not isinstance(sha256, str) or len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256):
        raise ValueError("SHA-256 inválido")
    ruta = BASE / "originales" / f"{sha256}.bin"
    try:
        contenido = ruta.read_bytes()
    except FileNotFoundError:
        return None
    if hashlib.sha256(contenido).hexdigest() != sha256:
        raise ValueError("Integridad del archivo original comprometida")
    return contenido


def guardar_inventario_externo(inventario_id: str, contenido: dict) -> dict:
    """Guarda un estado de inventario y una observación histórica independiente."""
    if not inventario_id or not isinstance(contenido, dict):
        raise ValueError("Inventario inválido")
    return guardar("inventarios_externos", inventario_id, contenido)


def guardar_evidencia_documental(unidad_id: str, contenido: dict) -> dict:
    """Versiona una unidad documental; no confunde URL con unidad_id.

    El llamador conserva procedencia, URL de origen, relaciones y estado EMM
    en contenido. Este almacén no decide admisión ni altera Informe Flash.
    """
    if not unidad_id or not isinstance(contenido, dict):
        raise ValueError("Evidencia documental inválida")
    return guardar("evidencias_documentales", unidad_id, contenido)
