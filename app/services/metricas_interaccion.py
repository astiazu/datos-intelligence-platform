"""Enriquecimiento transversal de métricas observables, sin clasificación semántica.

Los adaptadores por plataforma aportan métricas; esta capa preserva procedencia,
incertidumbre y fecha de captura sin modificar los informes originales.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import Callable


ADAPTADORES: dict[str, Callable[[Path], dict]] = {}


def registrar_adaptador(plataforma: str, lector: Callable[[Path], dict]) -> None:
    ADAPTADORES[plataforma.upper()] = lector


def _lector_facebook(ruta: Path) -> dict:
    from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml
    return leer_facebook_mhtml(ruta)


registrar_adaptador("FACEBOOK", _lector_facebook)


def enriquecer_captura(
    ruta_captura: str | Path,
    *,
    plataforma: str = "FACEBOOK",
    fecha_captura: str | None = None,
    ruta_salida: str | Path | None = None,
) -> dict:
    origen = Path(ruta_captura).resolve()
    if not origen.is_file():
        raise FileNotFoundError(origen)
    plataforma = plataforma.upper()
    if plataforma not in ADAPTADORES:
        raise ValueError(f"No hay adaptador de métricas para {plataforma}")

    captura = ADAPTADORES[plataforma](origen)
    if captura.get("plataforma", "").upper() != plataforma:
        raise ValueError("La plataforma extraída no coincide con el adaptador")

    originales = captura.get("metricas") or {}
    nombres = ("reacciones", "comentarios", "compartidos")
    metricas = {}
    for nombre in nombres:
        valor = originales.get(nombre)
        valido = type(valor) is int and valor >= 0
        metricas[nombre] = {
            "valor": valor if valido else None,
            "estado": "OBSERVADO" if valido else "NO_RECUPERADO",
            "procedencia": "CONTADOR_VISIBLE_EN_MHTML",
        }

    intervenciones = []
    totales = {
        tipo: {'intervenciones': 0, 'con_contador': 0,
               'sin_contador': 0, 'reacciones_observadas': 0}
        for tipo in ('COMENTARIO', 'RESPUESTA')
    }
    for indice, comentario in enumerate(captura.get('comentarios_visibles') or []):
        tipo = comentario.get('tipo_intervencion')
        if tipo not in totales:
            continue
        dato = comentario.get('metricas_interaccion') or {}
        valor = dato.get('reacciones')
        observado = dato.get('estado') == 'OBSERVADO' and type(valor) is int and valor >= 0
        total = totales[tipo]
        total['intervenciones'] += 1
        total['con_contador' if observado else 'sin_contador'] += 1
        if observado:
            total['reacciones_observadas'] += valor
        intervenciones.append({
            'indice_captura': indice,
            'tipo_intervencion': tipo,
            'autor': comentario.get('autor'),
            'texto': comentario.get('texto'),
            'etiqueta_origen': comentario.get('etiqueta_origen'),
            'referencia_respuesta': comentario.get('referencia_respuesta'),
            'id_estable': comentario.get('id_estable'),
            'reacciones': {
                'valor': valor if observado else None,
                'estado': 'OBSERVADO' if observado else dato.get('estado', 'NO_RECUPERADO'),
                'procedencia': dato.get('procedencia'),
                'etiqueta_contador': dato.get('etiqueta_contador'),
            },
        })
    totales['TOTAL'] = {
        clave: sum(totales[tipo][clave] for tipo in ('COMENTARIO', 'RESPUESTA'))
        for clave in ('intervenciones', 'con_contador', 'sin_contador', 'reacciones_observadas')
    }

    resultado = {
        "tipo": "METRICAS_INTERACCION_OBSERVADAS",
        "version_esquema": 2,
        "plataforma": plataforma,
        "url_origen": captura.get("url_origen"),
        "fecha_publicacion": captura.get("fecha_publicacion"),
        "fecha_captura": fecha_captura,  # No inferir de la publicación ni de mtime
        "fecha_extraccion": datetime.now(timezone.utc).isoformat(),
        "fuente": {"formato": "MHTML", "archivo": origen.name},
        "metricas": metricas,
        "interacciones_por_nivel": totales,
        "intervenciones": intervenciones,
        "advertencias": [
            "Los contadores representan lo visible al guardar la captura, no valores actuales.",
            "Reacciones y compartidos no demuestran valoración positiva ni negativa.",
            "El contador de comentarios puede incluir respuestas no recuperadas.",
            "NO_RECUPERADO no equivale a cero.",
            "Las reacciones observadas no equivalen a personas únicas.",
            "La suma de reacciones es un mínimo observado en la captura, no un total exhaustivo.",
        ],
    }
    if ruta_salida is not None:
        destino = Path(ruta_salida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = destino.with_name(f".{destino.name}.{uuid4().hex}.tmp")
        try:
            temporal.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            temporal.replace(destino)
        finally:
            temporal.unlink(missing_ok=True)
    return resultado
