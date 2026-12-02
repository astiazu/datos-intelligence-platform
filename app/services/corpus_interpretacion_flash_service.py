"""Prepara un corpus documental auditable para interpretar el Informe Flash.

Lectura pura: no adquiere, acredita, clasifica ni modifica evidencias.
Las métricas y sus series históricas se incorporan por otro servicio.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from typing import Any

from app.services.nube_palabras_digital_service import (
    _es_marca_temporal_aislada,
    _limpiar_comentario_facebook,
    _limpiar_documento_publicacion,
)


def _texto(valor: Any) -> str:
    return valor.strip() if isinstance(valor, str) else ""


def _diccionario(valor: Any) -> dict:
    return valor if isinstance(valor, dict) else {}


def _lista(valor: Any) -> list:
    return valor if isinstance(valor, list) else []


def _clave_url(url: str) -> str:
    # Igual que la selección documental de la nube; no altera la URL original.
    return url.rstrip("/").casefold()


def _huella(*partes: Any) -> str:
    contenido = json.dumps(partes, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


def _seleccionar_evidencias(informe: dict) -> tuple[list[dict], dict]:
    indice = informe.get("evidencias")
    complementos = informe.get("evidencias_youtube_complementarias")
    if not isinstance(indice, list):
        raise ValueError("El Informe Flash no contiene una lista válida de evidencias")
    if complementos is not None and not isinstance(complementos, list):
        raise ValueError("Los complementos de YouTube deben ser una lista")

    fichas_indice = [e for e in indice if isinstance(e, dict)]
    urls_indice = {
        _clave_url(_texto(e.get("url")))
        for e in fichas_indice if _texto(e.get("url"))
    }
    fichas = [(e, "INDICE_EXTERNO") for e in fichas_indice]
    urls_complementarias: set[str] = set()
    admitidos = 0
    for evidencia in _lista(complementos):
        if not isinstance(evidencia, dict):
            continue
        url = _texto(evidencia.get("url"))
        clave = _clave_url(url)
        if not (
            evidencia.get("origen_evidencia") == "DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO"
            and evidencia.get("clasificacion_documental") == "CANDIDATO_DOCUMENTAL"
            and evidencia.get("estado_temporal") == "DENTRO_PERIODO"
            and clave not in urls_indice
        ):
            continue
        # La nube admite una URL vacía, pero no es una referencia auditable.
        if not clave or clave in urls_complementarias:
            continue
        urls_complementarias.add(clave)
        fichas.append((evidencia, "YOUTUBE_COMPLEMENTARIO"))
        admitidos += 1
    return fichas, {
        "fichas_indice": len(fichas_indice),
        "fichas_complementarias_seleccionadas": admitidos,
        "fichas_consideradas": len(fichas),
        "entradas_indice_invalidas": len(indice) - len(fichas_indice),
    }


def _texto_publicacion(ficha: dict) -> tuple[str, list[str]]:
    doc = _diccionario(ficha.get("documento_evaluado"))
    datos = _diccionario(ficha.get("datos"))
    campos = (
        ("titulo", (("documento_evaluado.titulo", doc.get("titulo")),
                    ("titulo_inventario", ficha.get("titulo_inventario")),
                    ("datos.titulo", datos.get("titulo")))),
        ("descripcion", (("documento_evaluado.descripcion", doc.get("descripcion")),
                         ("descripcion_inventario", ficha.get("descripcion_inventario")),
                         ("datos.descripcion", datos.get("descripcion")))),
        ("contenido", (("documento_evaluado.contenido", doc.get("contenido")),
                       ("datos.contenido", datos.get("contenido")))),
    )
    valores: dict[str, str] = {}
    procedencia: list[str] = []
    for nombre, alternativas in campos:
        for origen, valor in alternativas:
            if _texto(valor):
                valores[nombre] = _texto(valor)
                procedencia.append(origen)
                break
    texto = _limpiar_documento_publicacion(
        titulo=valores.get("titulo", ""),
        descripcion=valores.get("descripcion", ""),
        contenido=valores.get("contenido", ""),
        plataforma=_texto(ficha.get("plataforma")),
    )
    return texto, procedencia


def construir_corpus_interpretacion_flash(informe: dict) -> dict:
    """Devuelve documentos y cobertura sin tocar el informe recibido.

    Los comentarios se registran como testimonios textuales, no como
    indicadores representativos de opinión pública.
    """
    if not isinstance(informe, dict):
        raise ValueError("Informe Flash inválido")
    marco = informe.get("marco")
    if not isinstance(marco, dict):
        raise ValueError("Marco inválido")

    fichas, cobertura = _seleccionar_evidencias(informe)
    publicaciones: list[dict] = []
    comentarios: list[dict] = []
    vistos_publicaciones: set[str] = set()
    vistos_comentarios: set[str] = set()
    plataformas = Counter()
    cobertura.update({
        "publicaciones_con_texto": 0,
        "publicaciones_sin_texto": 0,
        "publicaciones_duplicadas": 0,
        "comentarios_con_texto": 0,
        "comentarios_sin_texto": 0,
        "comentarios_duplicados": 0,
    })

    for posicion, (ficha, origen_evidencia) in enumerate(fichas):
        url = _texto(ficha.get("url"))
        unidad_id = _texto(ficha.get("unidad_id"))
        clave = unidad_id or _clave_url(url) or f"posicion:{posicion}"
        if clave in vistos_publicaciones:
            cobertura["publicaciones_duplicadas"] += 1
            continue
        vistos_publicaciones.add(clave)
        plataforma = _texto(ficha.get("plataforma")).upper() or "SIN_CLASIFICAR"
        plataformas[plataforma] += 1
        texto, procedencia = _texto_publicacion(ficha)
        referencia = {
            "id_evidencia": unidad_id or clave,
            "url": url or None,
            "plataforma": plataforma,
            "origen_evidencia": origen_evidencia,
        }
        if texto:
            publicaciones.append({**referencia, "texto": texto,
                                  "campos_fuente": procedencia})
            cobertura["publicaciones_con_texto"] += 1
        else:
            cobertura["publicaciones_sin_texto"] += 1

        datos = _diccionario(ficha.get("datos"))
        colecciones = [ficha.get("interacciones_recuperadas"),
                       datos.get("interacciones_recuperadas")]
        conversacion = ficha.get("conversacion_publica") or datos.get("conversacion_publica")
        if isinstance(conversacion, dict):
            colecciones.append(conversacion.get("comentarios"))

        for coleccion in colecciones:
            for comentario in _lista(coleccion):
                if not isinstance(comentario, dict):
                    continue
                original = _texto(comentario.get("texto") or comentario.get("contenido"))
                limpio = (_limpiar_comentario_facebook(comentario, original)
                          if plataforma == "FACEBOOK" else original)
                if _es_marca_temporal_aislada(limpio):
                    limpio = ""
                identificador = _texto(comentario.get("identificador") or
                                       comentario.get("id_estable") or comentario.get("id"))
                autor = _texto(comentario.get("autor"))
                fecha = _texto(comentario.get("fecha") or
                               comentario.get("fecha_hora_original"))
                clave_comentario = (f"{clave}:id:{identificador}" if identificador
                                    else f"{clave}:hash:{_huella(limpio.casefold(), autor.casefold(), fecha)}")
                if clave_comentario in vistos_comentarios:
                    cobertura["comentarios_duplicados"] += 1
                    continue
                vistos_comentarios.add(clave_comentario)
                if not limpio:
                    cobertura["comentarios_sin_texto"] += 1
                    continue
                comentarios.append({**referencia, "id_comentario": clave_comentario,
                                    "texto": limpio, "autor": autor or None,
                                    "fecha": fecha or None})
                cobertura["comentarios_con_texto"] += 1

    cobertura["publicaciones_unicas"] = len(vistos_publicaciones)
    cobertura["comentarios_unicos"] = len(vistos_comentarios)
    cobertura["plataformas"] = dict(sorted(plataformas.items()))
    return {
        "version_corpus": 1,
        "inventario_id": _texto(informe.get("inventario_id")) or None,
        "marco": marco,
        "publicaciones": publicaciones,
        "comentarios": comentarios,
        "cobertura": cobertura,
        "advertencias": [
            "La inclusión documental no implica representatividad de la conversación.",
            "Los comentarios disponibles no constituyen una muestra representativa.",
            "Este corpus no contiene métricas ni series históricas.",
        ],
    }


def obtener_respaldo_interpretacion_flash(
    corpus: dict,
    interpretacion: dict,
) -> dict:
    """Relaciona afirmaciones IA con los textos documentales citados.

    No verifica automáticamente la verdad ni la suficiencia
    semántica de las afirmaciones.
    """
    publicaciones = {
        item["id_evidencia"]: item
        for item in corpus.get("publicaciones", [])
    }
    comentarios = {
        item["id_comentario"]: item
        for item in corpus.get("comentarios", [])
    }

    contenido = interpretacion.get("interpretacion", interpretacion)
    auditoria = []

    for categoria in ("temas", "narrativas", "hallazgos"):
        for posicion, item in enumerate(contenido.get(categoria, []), 1):
            referencias = []
            faltantes = []

            for identificador in item.get("ids_evidencia", []):
                documento = publicaciones.get(identificador)

                if documento is None:
                    faltantes.append(identificador)
                    continue

                referencias.append({
                    "tipo": "PUBLICACION",
                    "id": identificador,
                    "url": documento.get("url"),
                    "plataforma": documento.get("plataforma"),
                    "texto": documento.get("texto"),
                    "campos_fuente": documento.get("campos_fuente", []),
                })

            for identificador in item.get("ids_comentario", []):
                comentario = comentarios.get(identificador)

                if comentario is None:
                    faltantes.append(identificador)
                    continue

                referencias.append({
                    "tipo": "COMENTARIO",
                    "id": identificador,
                    "id_evidencia": comentario.get("id_evidencia"),
                    "url": comentario.get("url"),
                    "plataforma": comentario.get("plataforma"),
                    "texto": comentario.get("texto"),
                    "fecha": comentario.get("fecha"),
                })

            auditoria.append({
                "categoria": categoria,
                "posicion": posicion,
                "afirmacion": (
                    item.get("afirmacion")
                    or item.get("descripcion")
                    or item.get("tema")
                ),
                "referencias": referencias,
                "identificadores_faltantes": faltantes,
                "referencias_completas": bool(referencias) and not faltantes,
                "suficiencia_semantica": "NO_EVALUADA",
            })

    return {
        "version_auditoria": 1,
        "inventario_id": corpus.get("inventario_id"),
        "total_afirmaciones": len(auditoria),
        "afirmaciones": auditoria,
        "advertencia": (
            "La existencia de referencias documentales no acredita "
            "automáticamente que sus textos respalden cada afirmación."
        ),
    }
