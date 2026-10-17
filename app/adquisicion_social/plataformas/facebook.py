# app\adquisicion_social\plataformas\facebook.py

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from email import policy
from email.parser import BytesParser
from pathlib import Path
from bs4 import BeautifulSoup

MESES = {nombre: i for i, nombre in enumerate((
    'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'
).split(), 1)}
PATRON_FECHA = re.compile(r'(\d{1,2}) de ([a-záéíóú]+) de (\d{4})', re.I)


def fecha_es(texto: str) -> str | None:
    match = PATRON_FECHA.search(texto)
    if not match:
        return None
    dia, mes, anio = match.groups()
    numero = MESES.get(mes.lower())
    if not numero:
        return None
    try:
        return date(int(anio), numero, int(dia)).isoformat()
    except ValueError:
        return None

def fecha_relativa_facebook(texto: str, mensaje) -> dict:
    """
    Interpreta una fecha relativa utilizando la fecha de guardado
    del MHTML, nunca la fecha de ejecución del análisis.
    """
    encabezado = mensaje.get("Date")
    if not encabezado:
        return {"fecha": None, "origen": "SIN_REFERENCIA_TEMPORAL"}

    try:
        referencia = parsedate_to_datetime(encabezado)
        if referencia.tzinfo is None:
            return {"fecha": None, "origen": "REFERENCIA_SIN_ZONA_HORARIA"}
    except (TypeError, ValueError):
        return {"fecha": None, "origen": "REFERENCIA_INVALIDA"}

    # El equipo que guarda la captura debe tener correctamente
    # configurada su zona horaria local.
    referencia = referencia.astimezone()

    patron = re.search(
        r"\bhace\s+(\d+)\s+(minutos?|horas?|d[ií]as?)\b",
        texto,
        re.IGNORECASE,
    )
    if not patron:
        return {"fecha": None, "origen": "FECHA_RELATIVA_NO_RECONOCIDA"}

    cantidad = int(patron.group(1))
    unidad = patron.group(2).lower()

    if unidad.startswith("minuto"):
        diferencia = timedelta(minutes=cantidad)
    elif unidad.startswith("hora"):
        diferencia = timedelta(hours=cantidad)
    else:
        diferencia = timedelta(days=cantidad)

    estimada = referencia - diferencia

    return {
        "fecha": estimada.date().isoformat(),
        "origen": "ESTIMADA_RELATIVA_MHTML",
        "expresion_original": patron.group(0),
        "referencia_captura": referencia.isoformat(),
        "precision": "ESTIMADA",
    }

def extraer_url_origen(mensaje) -> str | None:
    for encabezado in ("Snapshot-Content-Location", "Content-Location"):
        valor = mensaje.get(encabezado)
        if valor and valor.startswith(("https://", "http://")):
            return valor.strip()
    return None

def extraer_multimedia_comentario(articulo) -> list[dict]:
    elementos = []

    for img in articulo.select("img"):
        alt = (img.get("alt") or "").strip()
        src = img.get("src") or ""

        if not src.startswith(("https://", "http://")):
            continue

        if "emoji.php" in src and alt:
            tipo = "EMOJI"
        elif "gif" in alt.lower() or "giphy" in alt.lower():
            tipo = "GIF"
        elif alt:
            tipo = "IMAGEN"
        else:
            continue

        elementos.append({
            "tipo": tipo,
            "descripcion": alt,
            "url_recurso": src,
        })

    # Evita duplicados accidentales del mismo recurso,
    # conservando repeticiones de emojis si son distintas
    # apariciones dentro del comentario.
    return elementos

def extraer_contenido_publicacion(sopa: BeautifulSoup) -> dict:
    primer_comentario = sopa.select_one(
        '[role="article"][aria-label^="Comentario de "]'
    )

    imagenes = []

    for img in sopa.select("img"):
        if primer_comentario and img.find_parent(
            attrs={"role": "article"}
        ):
            continue

        src = img.get("src") or ""

        if not src.startswith("https://scontent."):
            continue

        imagenes.append({
            "tipo": "IMAGEN",
            "descripcion": img.get("alt") or None,
            "url_recurso": src,
        })
    
    candidatos = []

    for nodo in sopa.select('span[dir="auto"]'):
        if nodo.find_parent(attrs={"role": "article"}):
            continue

        texto = nodo.get_text(" ", strip=True)

        if len(texto) >= 200:
            candidatos.append(texto)

    texto_principal = max(candidatos, key=len) if candidatos else None

    return {
        "texto": texto_principal,
        "estado_texto": "RECUPERADO" if texto_principal else "NO_RECUPERADO",
        "imagenes": imagenes,
        "advertencias": (
            ["Las imágenes no fueron interpretadas visualmente"]
            if texto_principal
            else [
                "No se identificó texto principal verificable",
                "Las imágenes no fueron interpretadas visualmente",
            ]
        ),
    }

def extraer_reacciones_intervencion(articulo) -> dict:
    """Recupera el contador propio del artículo, nunca el de una respuesta anidada."""
    patron = re.compile(r"^\s*(\d[\d.,\s]*)\s+reacci[oó]n(?:es)?\s*;", re.I)
    encontrados = []
    for nodo in articulo.select('[aria-label]'):
        # Un artículo puede contener otros artículos: no mezclar sus contadores.
        if nodo.find_parent(attrs={"role": "article"}) is not articulo:
            continue
        etiqueta = nodo.get('aria-label', '')
        coincidencia = patron.match(etiqueta)
        if coincidencia:
            numero = coincidencia.group(1).replace('.', '').replace(',', '').replace(' ', '')
            encontrados.append((int(numero), etiqueta))

    if len(encontrados) == 1:
        return {
            'reacciones': encontrados[0][0],
            'estado': 'OBSERVADO',
            'procedencia': 'ARIA_LABEL_CONTADOR_INTERVENCION_MHTML',
            'etiqueta_contador': encontrados[0][1],
        }
    return {
        'reacciones': None,
        'estado': 'NO_RECUPERADO' if not encontrados else 'AMBIGUO',
        'procedencia': 'ARIA_LABEL_CONTADOR_INTERVENCION_MHTML',
        'etiqueta_contador': None,
    }


def leer_facebook_mhtml(ruta: str | Path) -> dict:
    mensaje = BytesParser(policy=policy.default).parsebytes(Path(ruta).read_bytes())
    
    html = next((parte.get_payload(decode=True).decode('utf-8', errors='replace')
                 for parte in mensaje.walk() if parte.get_content_type() == 'text/html'), None)
    
    if html is None:
        raise ValueError('La captura MHTML no contiene HTML')
    sopa = BeautifulSoup(html, 'html.parser')
    
    titulo = sopa.title.get_text(' ', strip=True) if sopa.title else None


    comentarios = []

    selector = (
        '[role="article"][aria-label^="Comentario de "], '
        '[role="article"][aria-label^="Respuesta de "]'
    )

    for articulo in sopa.select(selector):
        etiqueta = articulo.get('aria-label', '').strip()

        es_respuesta = etiqueta.startswith('Respuesta de ')
        tipo = 'RESPUESTA' if es_respuesta else 'COMENTARIO'

        referencia = None
        autor = None

        if es_respuesta:
            coincidencia = re.match(
                r'^Respuesta de (.+?) '
                r'(al comentario de |a la respuesta de )'
                r'(.+?) hace ',
                etiqueta,
                flags=re.I,
            )

            if coincidencia:
                autor = coincidencia.group(1)
                referencia = {
                    'tipo': (
                        'COMENTARIO'
                        if coincidencia.group(2).lower().startswith('al comentario')
                        else 'RESPUESTA'
                    ),
                    'autor': coincidencia.group(3),
                    'vinculo_verificado': False,
                }
        else:
            coincidencia = re.match(
                r'^Comentario de (.+?) hace ',
                etiqueta,
                flags=re.I,
            )
            if coincidencia:
                autor = coincidencia.group(1)

        fechas = [
            fecha_es(nodo.get('aria-label', ''))
            for nodo in articulo.select('[aria-label]')
        ]
        fecha = next((f for f in fechas if f), None)

        textos = [
            nodo.get_text(' ', strip=True)
            for nodo in articulo.select('div[dir="auto"]')
        ]
        texto = ' '.join(t for t in textos if t) or None

        multimedia = extraer_multimedia_comentario(articulo)

        comentarios.append({
            'tipo_intervencion': tipo,
            'autor': autor,
            'fecha': fecha,
            'texto': texto,
            'multimedia': multimedia,
            'editado_visible': (
                'Editado' in articulo.get_text(' ', strip=True)
            ),
            'id_estable': None,
            'referencia_respuesta': referencia,
            'etiqueta_origen': etiqueta,
            'metricas_interaccion': extraer_reacciones_intervencion(articulo),
        })

    texto_pagina = sopa.get_text(' ', strip=True)
    
    encabezado_publicacion = texto_pagina.split("Todos los comentarios")[0]

    fecha_publicacion = fecha_es(encabezado_publicacion)

    informacion_temporal = {
        "fecha": fecha_publicacion,
        "origen": "ABSOLUTA_VISIBLE" if fecha_publicacion else None,
    }

    if not fecha_publicacion:
        informacion_temporal = fecha_relativa_facebook(
            encabezado_publicacion[:1500],
            mensaje,
        )
        fecha_publicacion = informacion_temporal["fecha"]

    return {'plataforma': 'FACEBOOK', 'url_origen': extraer_url_origen(mensaje),
            'contenido_publicacion': extraer_contenido_publicacion(sopa),
            'formato': 'MHTML',
             'titulo': titulo,
            'metricas': extraer_metricas_publicacion(sopa),
            'fecha_publicacion': fecha_publicacion, 
            'procedencia_fecha': informacion_temporal,
            'comentarios_visibles': comentarios,
            'cobertura': 'PARCIAL_NO_VERIFICADA',
            'advertencias': ['No se infiere exhaustividad de comentarios',
                             'Sin ID estable de comentarios verificado',
                             'Fechas de comentarios independientes de la publicación']}

def extraer_metricas_publicacion(sopa: BeautifulSoup) -> dict:
    controles = {
        "reacciones": "Me gusta",
        "comentarios": "Dejar un comentario",
        "compartidos": "Share",
    }

    metricas = {}

    for nombre, etiqueta in controles.items():
        boton = sopa.find(
            attrs={"role": "button", "aria-label": etiqueta}
        )

        if boton is None:
            metricas[nombre] = None
            continue

        numeros = [
            nodo.get_text(" ", strip=True)
            for nodo in boton.find_all("span")
            if re.fullmatch(
                r"\d+",
                nodo.get_text(" ", strip=True)
            )
        ]

        metricas[nombre] = (
            int(numeros[0]) if len(numeros) == 1 else None
        )

    return metricas