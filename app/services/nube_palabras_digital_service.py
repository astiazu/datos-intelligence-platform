"""Corpus de nube de palabras: lectura pura, sin acreditación ni adquisición."""
from __future__ import annotations

from collections import Counter, defaultdict
from html import unescape
import hashlib
import re
import unicodedata
from typing import Any

_STOP = frozenset('''a al algo algunas algunos ante antes aquel aquella aquellos aquellas aqui asi aun aunque bajo cada casi como con contra cual cuales cuando de del desde donde dos durante e el ella ellas ellos en entre era eran es esa esas ese esos esta estaba estaban estamos estan estar estas este esto estos fue fueron ha han hasta hay la las le les lo los mas me mi mis muy ni no nos nosotros o otra otras otro otros para pero por porque que quien quienes se sea ser si sin sobre son su sus tambien te tiene tienen todo todos tras tu tus un una unas uno unos usted ustedes ya yo'''.split())
_TOKEN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_HTML = re.compile(r"<[^>]*>")


def _texto(valor: Any) -> str:
    return valor.strip() if isinstance(valor, str) else ''


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize('NFKD', texto.casefold())
    return ''.join(c for c in texto if not unicodedata.combining(c))


def _limpiar_comentario_facebook(comentario: dict, texto: str) -> str:
    """Limpia metadatos DOM verificables sin alterar el comentario original."""
    etiqueta = _texto(comentario.get("etiqueta"))
    if not etiqueta.startswith("Comentario de "):
        return texto


    coincidencia = re.fullmatch(
        r"Comentario de (.+?) hace "
        r"(?:(\d+)|un|una) "
        r"(minutos?|horas?|d[ií]as?|semanas?|meses?|años?)",
        etiqueta,
        re.IGNORECASE,
    )
    if not coincidencia:
        return texto

    autor = coincidencia.group(1).strip()
    cantidad = coincidencia.group(2) or "1"
    unidad = _normalizar(coincidencia.group(3))

    abreviaturas = {
        "minuto": "min", "minutos": "min",
        "hora": "h", "horas": "h",
        "dia": "d", "dias": "d",
        "semana": "sem", "semanas": "sem",
        "mes": "mes", "meses": "mes",
        "año": "a", "años": "a",
    }
    abreviatura = abreviaturas.get(unidad)
    if not abreviatura:
        return texto

    limpio = texto

    # El autor se identifica mediante la etiqueta DOM.
    if limpio.startswith("Fan destacado "):
        resto = limpio[len("Fan destacado "):]
        if resto.startswith(autor + " "):
            limpio = resto

    if limpio.startswith(autor + " "):
        limpio = limpio[len(autor):].lstrip()

    # Las reacciones son opcionales.
    reacciones = comentario.get("reacciones")
    valor = ""
    if isinstance(reacciones, dict):
        valor = _texto(reacciones.get("valor"))

    # Eliminar solo el sufijo temporal acreditado por la etiqueta.
    patron = (
        r"\s+" + re.escape(cantidad)
        + r"\s+" + re.escape(abreviatura)
    )

    if valor.isdecimal():
        patron += r"\s+" + re.escape(valor)

    patron += r"$"

    limpio = re.sub(
        patron,
        "",
        limpio,
        flags=re.IGNORECASE,
    )

    return limpio.strip()


def _es_marca_temporal_aislada(texto: str) -> bool:
    """Detecta textos que solo contienen una antigüedad de interfaz."""
    return bool(re.fullmatch(
        r"\s*\d+\s*"
        r"(?:min|h|d|sem|mes|a)\s*",
        _normalizar(texto),
        flags=re.IGNORECASE,
    ))


def _tokens(texto: str):
    limpio = _HTML.sub(' ', _URL.sub(' ', unescape(texto)))
    for palabra in _TOKEN.findall(limpio):
        token = _normalizar(palabra)
        if len(token) >= 3 and token not in _STOP:
            yield token


def _entidad(marco: dict) -> str:
    original = marco.get('marco_original')

    if isinstance(original, dict):
        valor = (
            original.get('entidad')
            or original.get('entidades')
            or marco.get('entidad')
            or marco.get('entidades')
        )
    else:
        valor = marco.get('entidad') or marco.get('entidades')
    if isinstance(valor, str):
        return valor.strip()
    if isinstance(valor, list):
        nombres = []
        for item in valor:
            if isinstance(item, str) and item.strip():
                nombres.append(item.strip())
            elif isinstance(item, dict):
                nombre = item.get('nombre') or item.get('valor') or item.get('entidad')
                if _texto(nombre):
                    nombres.append(nombre.strip())
        return ' · '.join(dict.fromkeys(nombres))
    if isinstance(valor, dict):
        return _texto(valor.get('nombre') or valor.get('valor'))
    return ''


def _limpiar_documento_publicacion(
    titulo: str,
    descripcion: str,
    contenido: str,
    plataforma: str,
) -> str:
    """Prepara texto documental para la nube sin mutar la evidencia."""
    plataforma = plataforma.upper().strip()

    if plataforma == "FACEBOOK" and titulo.casefold().strip() == "facebook":
        titulo = ""

    if plataforma == "INSTAGRAM":
        # Encabezado de cuenta incorporado por el buscador.
        descripcion = re.sub(
            r'^.{1,160}?\s+on Instagram:\s*',
            '',
            descripcion,
            count=1,
            flags=re.IGNORECASE,
        )
 
    if plataforma == "FACEBOOK":
        metrica = (
            r"\d[\d.,]*(?:\s+mil)?\s+"
            r"(?:reproducciones|visualizaciones|reacciones|comentarios)"
        )

        # Reconocer separadores de métricas en encabezados DOM.
        separador = r"\s*(?:\u00b7|\?)\s*"

        encabezado = (
            rf"(?:{metrica}{separador})*"
            rf"{metrica}\s*\|\s*"
        )

        descripcion = re.sub(
            encabezado,
            "",
            descripcion,
            flags=re.IGNORECASE,
        )

    segmentos = []
    vistos = set()

    for segmento in (titulo, descripcion, contenido):
        segmento = segmento.strip()
        if not segmento:
            continue

        clave = _normalizar(segmento)
        if clave in vistos:
            continue

        vistos.add(clave)
        segmentos.append(segmento)

    return '\n'.join(segmentos)


def construir_nube_palabras(informe: dict, *, limite: int = 100) -> dict:
    """Construye términos desde las fichas del Flash externo, sin mutarlas."""
    if not isinstance(informe, dict):
        raise ValueError('Informe Flash inválido')
    marco = informe.get('marco') or {}
    if not isinstance(marco, dict):
        raise ValueError('Marco inválido')
    entidad = _entidad(marco)
    if not entidad:
        raise ValueError('No se pudo determinar la entidad del Marco')

    indice = informe.get('evidencias') or []
    complementos = informe.get('evidencias_youtube_complementarias') or []
    if not isinstance(indice, list) or not isinstance(complementos, list):
        raise ValueError('Colecciones de evidencias inválidas')

    urls_indice = {_texto(e.get('url')).rstrip('/').casefold() for e in indice if isinstance(e, dict) and _texto(e.get('url'))}
    complementos_validos = [e for e in complementos if isinstance(e, dict)
                           and e.get('origen_evidencia') == 'DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO'
                           and e.get('clasificacion_documental') == 'CANDIDATO_DOCUMENTAL'
                           and e.get('estado_temporal') == 'DENTRO_PERIODO'
                           and _texto(e.get('url')).rstrip('/').casefold() not in urls_indice]
    fichas = [e for e in indice if isinstance(e, dict)] + complementos_validos
    frecuencias = {'publicaciones': Counter(), 'comentarios': Counter()}
    documentos = {'publicaciones': Counter(), 'comentarios': Counter()}
    referencias = {'publicaciones': defaultdict(set), 'comentarios': defaultdict(set)}
    unidades_vistas = {'publicaciones': set(), 'comentarios': set()}
    cobertura = {'publicaciones_analizadas': 0, 'publicaciones_sin_texto': 0,
                 'comentarios_analizados': 0, 'comentarios_sin_texto': 0,
                 'fichas_consideradas': len(fichas)}
    entidad_tokens = set(_tokens(entidad))

    def agregar(tipo: str, identidad: str, texto: str, url: str):
        if identidad in unidades_vistas[tipo]:
            return False
        unidades_vistas[tipo].add(identidad)
        palabras = [p for p in _tokens(texto) if p not in entidad_tokens]
        frecuencias[tipo].update(palabras)
        documentos[tipo].update(set(palabras))
        for palabra in set(palabras):
            if url:
                referencias[tipo][palabra].add(url)
        return True

    for posicion, ficha in enumerate(fichas):
        url = _texto(ficha.get('url'))
        unidad = _texto(ficha.get('unidad_id'))
        clave_publicacion = unidad or url.rstrip('/').casefold() or f'posicion:{posicion}'
        doc = ficha.get('documento_evaluado') if isinstance(ficha.get('documento_evaluado'), dict) else {}
        datos = ficha.get('datos') if isinstance(ficha.get('datos'), dict) else {}
        # Preferir documento consolidado. Campos alternativos solo si faltan.
        titulo = _texto(doc.get('titulo')) or _texto(ficha.get('titulo_inventario')) or _texto(datos.get('titulo'))
        descripcion = _texto(doc.get('descripcion')) or _texto(ficha.get('descripcion_inventario')) or _texto(datos.get('descripcion'))
        contenido = _texto(doc.get('contenido')) or _texto(datos.get('contenido'))
        texto_publicacion = _limpiar_documento_publicacion(
            titulo=titulo,
            descripcion=descripcion,
            contenido=contenido,
            plataforma=_texto(ficha.get('plataforma')),
        )
        if texto_publicacion:
            if agregar('publicaciones', clave_publicacion, texto_publicacion, url):
                cobertura['publicaciones_analizadas'] += 1
        else:
            cobertura['publicaciones_sin_texto'] += 1

        colecciones = [ficha.get('interacciones_recuperadas'), datos.get('interacciones_recuperadas')]
        conversacion = ficha.get('conversacion_publica') or datos.get('conversacion_publica')
        if isinstance(conversacion, dict):
            colecciones.append(conversacion.get('comentarios'))
        for coleccion in colecciones:
            if not isinstance(coleccion, list):
                continue
            for comentario in coleccion:
                if not isinstance(comentario, dict):
                    continue
                texto_original = _texto(
                    comentario.get('texto') or comentario.get('contenido')
                )

                texto = texto_original

                if str(ficha.get('plataforma') or '').upper() == 'FACEBOOK':
                    texto = _limpiar_comentario_facebook(comentario, texto_original)

                if _es_marca_temporal_aislada(texto):
                    texto = ""

                identificador = _texto(
                    comentario.get('identificador')
                    or comentario.get('id_estable')
                    or comentario.get('id')
                )
                # Fallback conservador: mismo texto/autor/fecha en la misma publicación.
                huella = '|'.join((_normalizar(texto), _normalizar(_texto(comentario.get('autor'))),
                                   _texto(comentario.get('fecha') or comentario.get('fecha_hora_original'))))
                clave = f'{clave_publicacion}:id:{identificador}' if identificador else f'{clave_publicacion}:hash:{hashlib.sha256(huella.encode()).hexdigest()}'
                if clave in unidades_vistas['comentarios']:
                    continue
                if not texto:
                    unidades_vistas['comentarios'].add(clave)
                    cobertura['comentarios_sin_texto'] += 1
                    continue
                if agregar('comentarios', clave, texto, url):
                    cobertura['comentarios_analizados'] += 1

    todos = frecuencias['publicaciones'] + frecuencias['comentarios']
    documentos_total = documentos['publicaciones'] + documentos['comentarios']
    terminos = []
    for termino, frecuencia in sorted(todos.items(), key=lambda x: (-documentos_total[x[0]], -x[1], x[0]))[:limite]:
        terminos.append({
            'termino': termino, 'frecuencia': frecuencia, 'frecuencia_documental': documentos_total[termino],
            'publicaciones': {'frecuencia': frecuencias['publicaciones'][termino], 'documentos': documentos['publicaciones'][termino],
                              'urls': sorted(referencias['publicaciones'][termino])},
            'comentarios': {'frecuencia': frecuencias['comentarios'][termino], 'documentos': documentos['comentarios'][termino],
                            'urls': sorted(referencias['comentarios'][termino])},
        })
    return {'entidad': entidad, 'terminos': terminos, 'cobertura': cobertura,
            'criterio_tamano': 'frecuencia_documental', 'total_terminos_distintos': len(todos)}
