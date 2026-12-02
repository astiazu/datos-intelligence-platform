# app\services\coordinador_recuperacion_digital.py

"""Coordinación transversal de inventarios digitales.

Conserva el recuperador YouTube B6.23.13.3 y no modifica cortes ni informes.
La adquisición multifuente se amplía mediante adaptadores explícitos y auditables.
"""
from __future__ import annotations

import csv
import hashlib
import json
import tempfile
from copy import deepcopy
from pathlib import Path

from app.services.cache_adquisicion_digital import (
    leer,
    historial,
    guardar,
    leer_registros_metricas_por_clave,
    resolver_identidades_metricas,
    ConflictoActualizacionCache,
)
from app.services.web.recuperacion_facebook_publico import recuperar_facebook_publico
from app.services.web.extractor_facebook_publico import ExtractorFacebookPublico
from app.services.conciliacion_metricas_facebook import (
    conciliar_facebook,
    persistir_lecturas_html_facebook,
)
from app.services.web.verificacion_marco_busqueda import contiene, evaluar_acreditacion_contextual, marco_operativo
from app.services.web.extractor_youtube_publico import ExtractorYoutubePublico, ErrorYoutubePublico
from app.services.web.extractor_metricas_sociales import ExtractorMetricasSociales


# B6.23.13.3: una sola decisión de admisión en el servicio de Marco.
# El descubrimiento y el coordinador usan evaluar_admision con el mismo contrato.
import re
import unicodedata
from urllib.parse import urlsplit


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "").casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in s if not unicodedata.combining(c))))


def evaluar_marco_operativo(fila: dict, marco: dict, consulta: str) -> dict:
    """Acreditación contextual con trazabilidad; no certifica identidad ni métricas.

    El contenido enriquecido se incorpora por _fila_ampliada antes de esta llamada.
    La consulta de descubrimiento no es evidencia de pertinencia.
    """
    decision = evaluar_acreditacion_contextual([{
        "id": str(fila.get("url") or "documento_sin_url"),
        "url": fila.get("url") or "",
        "titulo": fila.get("titulo") or "",
        "descripcion": fila.get("descripcion") or "",
        "contenido": fila.get("contenido") or "",
    }], marco)
    return {
        "estado": decision["estado"],
        "identidad": "NO_VERIFICADA",
        "facetas": decision["relacion"] or "NO_DETERMINADA",
        "fundamento": decision["motivo"],
        "motivo_emm": decision["motivo"],
        "relacion_emm": decision["relacion"],
        "entidad_emm": decision["entidad"],
        "territorio_emm": decision["territorio"],
        "evidencias_emm": decision["evidencias"],
        "dimensiones_emm": decision["dimensiones"],
        "metricas_atribuibles": False,
    }


def decidir_admision(evaluacion: dict) -> dict:
    admitido = evaluacion.get("estado") == "ADMITIDO_CONTEXTUAL"
    return {
        "admitido_preliminarmente": admitido,
        "habilitado_para_metricas_atribuibles": False,
        "estado": evaluacion.get("estado", "SIN_EVALUACION"),
        "motivo": evaluacion.get("motivo_emm", "SIN_EVALUACION"),
        "fundamento_original": evaluacion.get("fundamento", ""),
    }


def marco_desde_consulta(consulta: str) -> dict:
    """Usa la misma interpretación canónica del input que el descubrimiento."""
    marco = marco_operativo(consulta)
    if not marco["entidades"]:
        raise ValueError("Consulta sin objeto investigable")
    return marco



def ruta_inventario(
    consulta: str,
    *,
    periodo: dict | None = None,
) -> Path:
    base = (
        Path(__file__).resolve().parents[2]
        / "storage"
        / "busqueda_digital"
        / "exportaciones"
    )

    identidad = consulta.strip().casefold()

    if periodo is not None:
        from datetime import date

        desde = date.fromisoformat(str(periodo["desde"]))
        hasta = date.fromisoformat(str(periodo["hasta"]))

        if desde > hasta:
            raise ValueError("Período de inventario inválido")

        identidad += (
            f"|desde={desde.isoformat()}"
            f"|hasta={hasta.isoformat()}"
        )

    identificador = hashlib.sha256(
        identidad.encode("utf-8")
    ).hexdigest()[:16]

    return base / f"inventario_{identificador}.csv"



def recuperar_youtube_inventario(consulta: str, *, actualizar: bool = False,
                                  ruta: Path | None = None, extractor=None) -> dict:
    """Consulta solo videos no guardados; conserva intacto el CSV de entrada.

    `ruta` y `extractor` son inyecciones para pruebas sin red.
    """
    archivo = ruta if ruta is not None else ruta_inventario(consulta)
    if not archivo.is_file():
        raise FileNotFoundError("Inventario persistido no encontrado; no se ejecutó búsqueda nueva")
    with archivo.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))

    enlaces = []
    por_video: dict[str, list[str]] = {}
    no_video = []
    for fila in filas:
        url = (fila.get("url") or "").strip()
        if not url:
            continue
        # Clasificar por host/identificador, no por pertinencia textual preliminar.
        from urllib.parse import urlparse
        host = (urlparse(url).hostname or "").lower()
        if host not in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be"}:
            continue
        enlaces.append(url)
        video_id = ExtractorYoutubePublico.identificar_video(url)
        if video_id:
            por_video.setdefault(video_id, []).append(url)
        else:
            no_video.append({"url": url, "estado": "NO_ES_VIDEO_IDENTIFICABLE"})

    registros = {}
    pendientes = []
    for video_id, urls in por_video.items():
        previo = None
        if not actualizar:
            # El endpoint existente guarda por URL original, no por ID de video.
            for url in urls + [f"https://www.youtube.com/watch?v={video_id}"]:
                previo = leer("metricas", url)
                if previo and previo.get("contenido", {}).get("plataforma") == "YOUTUBE":
                    break
                previo = None
        if previo:
            registros[video_id] = {"estado": "GUARDADOS", "metricas": previo["contenido"],
                                   "guardado_en": previo.get("guardado_en"), "urls": urls}
        else:
            pendientes.append(video_id)

    error = None
    if pendientes:
        try:
            servicio = extractor if extractor is not None else ExtractorYoutubePublico()
            # La implementación existente soporta lotes de hasta 50 IDs.
            for inicio in range(0, len(pendientes), 50):
                lote = pendientes[inicio:inicio + 50]
                encontrados = {v["id"]: v for v in servicio.obtener_videos(lote)}
                for video_id in lote:
                    urls = por_video[video_id]
                    video = encontrados.get(video_id)
                    if video is None:
                        registros[video_id] = {"estado": "NO_DISPONIBLE_EN_API", "urls": urls}
                        continue
                    metricas = {
                        "plataforma": "YOUTUBE", "autor": video.get("canal"),
                        "publicado_en": video.get("publicado_en"),
                        "me_gusta": video.get("me_gusta"), "me_gusta_aproximado": False,
                        "comentarios": video.get("comentarios_informados"),
                        "visualizaciones": video.get("visualizaciones"),
                        "recuperado_en": video.get("recuperado_en"), "fuente": video.get("fuente"),
                        "video_id": video_id, "canal_id": video.get("canal_id"),
                        "titulo": video.get("titulo"), "descripcion": video.get("descripcion"),
                    }
                    # Guardar solo datos efectivamente obtenidos; no sobrescribir
                    # registros previos con errores ni duplicar por cada URL variante.
                    clave = f"https://www.youtube.com/watch?v={video_id}"
                    registro = guardar("metricas", clave, metricas)
                    registros[video_id] = {"estado": "NUEVOS", "metricas": metricas,
                                           "guardado_en": registro["guardado_en"], "urls": urls}
        except (ErrorYoutubePublico, ValueError, OSError) as exc:
            error = type(exc).__name__
            for video_id in pendientes:
                if video_id not in registros:
                    registros[video_id] = {"estado": "PENDIENTE_ERROR_TECNICO", "urls": por_video[video_id]}

    estados = [r["estado"] for r in registros.values()]
    return {
        "consulta": consulta.strip(), "inventario_total": len(filas),
        "enlaces_youtube": len(enlaces), "videos_unicos": len(por_video),
        "enlaces_no_video": no_video, "videos": registros,
        "cobertura": {"guardados": estados.count("GUARDADOS"),
                      "nuevos": estados.count("NUEVOS"),
                      "no_disponibles": estados.count("NO_DISPONIBLE_EN_API"),
                      "pendientes_error": estados.count("PENDIENTE_ERROR_TECNICO")},
        "error_tecnico": error,
        "advertencia": "Métricas técnicas; identidad, faceta, pertinencia y atribución al Marco NO verificadas.",
    }


# Contrato transversal: los adaptadores no deciden identidad ni escriben cortes.
# Un adaptador recibe (fila_inventario, actualizar=bool) y devuelve un dict
# con estado, datos y procedencia. No debe devolver datos fabricados.
from collections import Counter
from typing import Callable, Mapping
from urllib.parse import urlparse


_DOMINIOS = {
    "YOUTUBE": ("youtube.com", "youtu.be"),
    "FACEBOOK": ("facebook.com", "fb.watch"),
    "INSTAGRAM": ("instagram.com",),
    "X": ("x.com", "twitter.com"),
}


def plataforma_de_url(url: str) -> str:
    """Identificación técnica; nunca inferencia de pertinencia."""
    host = (urlparse(url).hostname or "").lower()
    for nombre, dominios in _DOMINIOS.items():
        if any(host == d or host.endswith("." + d) for d in dominios):
            return nombre
    return "WEB"


def leer_inventario(
    consulta: str,
    *,
    ruta: Path | None = None,
    periodo: dict | None = None,
) -> list[dict]:
    archivo = (
        ruta if ruta is not None
        else ruta_inventario(consulta, periodo=periodo)
    )
    if not archivo.is_file():
        raise FileNotFoundError("Inventario persistido no encontrado; no se ejecutó búsqueda nueva")
    with archivo.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# B6.23.13.3 - Cribado contextual transversal.
# No certifica identidades ni atribuye métricas.

import re
import unicodedata


def _normalizar_contexto(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def evaluar_contexto_inventario(
    consulta: str,
    fila: dict,
    datos: dict | None = None,
) -> dict:
    """
    Evalúa coincidencias textuales entre el objeto buscado
    y los datos de una evidencia.

    No confirma identidad, faceta ni pertinencia al Marco.
    """

    datos = datos or {}

    texto = _normalizar_contexto(
        " ".join(
            str(valor or "")
            for valor in (
                fila.get("titulo"),
                fila.get("descripcion"),
                datos.get("titulo"),
                datos.get("descripcion"),
                datos.get("autor"),
            )
        )
    )

    # Diagnóstico textual únicamente; no constituye admisión documental.
    # Interpretar las tres dimensiones del Marco, sin dividir por comas globales.
    from app.services.web.contrato_marco_busqueda import interpretar_contrato_marco
    contrato = interpretar_contrato_marco(consulta)
    contextos_marco = contrato["contextos"]
    palabras_texto = set(texto.split())
    candidatos = []
    for nombre in contrato["entidades"]:
        palabras = [p for p in _normalizar_contexto(nombre).split() if len(p) >= 3]
        coincidencias_tokens = sum(p in palabras_texto for p in palabras)
        candidatos.append((contiene(texto, nombre), coincidencias_tokens, palabras))
    coincidencia_nominal, _, palabras_objeto = max(
        candidatos, key=lambda candidato: candidato[:2], default=(False, 0, [])
    )

    coincidencias = [
        palabra
        for palabra in palabras_objeto
        if palabra in palabras_texto
    ]

    ejes_contextuales = []

    for parte in contextos_marco:
        tokens = [
            palabra
            for palabra in _normalizar_contexto(parte).split()
            if len(palabra) >= 5
        ]

        encontrados = [
            palabra
            for palabra in tokens
            if palabra in palabras_texto
        ]

        if encontrados:
            ejes_contextuales.append({
                "eje_consulta": parte,
                "terminos_coincidentes": encontrados,
            })

    if not texto.strip():
        estado = "SIN_TEXTO"
        fundamento = (
            "No hay texto recuperado para evaluar relación"
        )

    elif coincidencia_nominal:
        estado = "COINCIDENCIA_NOMINAL"
        fundamento = (
            "Coinciden los términos del objeto; "
            "puede tratarse de un homónimo"
        )

    elif coincidencias:
        estado = "COINCIDENCIA_PARCIAL"
        fundamento = (
            "Coincidencia nominal incompleta; "
            "no permite identificar el objeto"
        )

    else:
        estado = "SIN_COINCIDENCIA_NOMINAL"
        fundamento = (
            "El texto disponible no acredita relación "
            "nominal con el objeto"
        )

    return {
        "estado": estado,
        "fundamento": fundamento,
        "terminos_objeto": palabras_objeto,
        "terminos_coincidentes": coincidencias,
        "ejes_contextuales": ejes_contextuales,
        "identidad_verificada": False,
        "advertencia": (
            "Cribado textual, no confirmación de identidad, "
            "faceta ni pertinencia al Marco"
        ),
    }


def recuperar_instagram_publico(fila: dict, *, actualizar: bool = False) -> dict:
    """Recuperación técnica Instagram mediante extractor existente, sin atribuir identidad.

    Solo publicaciones HTTPS públicas; errores nunca invalidan caché previa.
    """
    import httpx
    # from app.services.web.extractor_metricas_sociales import ExtractorMetricasSociales

    url = str(fila.get("url") or "").strip()
    parsed = urlparse(url)
    identidad_instagram = (
        ExtractorMetricasSociales
        .identificar_publicacion(url)
    )

    if not identidad_instagram:
        return {
            "estado": "URL_NO_ADMITIDA_PARA_METRICAS",
            "datos": None,
            "procedencia": "VALIDACION_URL",
        }
    previo = leer("metricas", url)
    # Proteger la identidad del antecedente recuperado.
    # No modificar ni eliminar el registro almacenado.

    previo_original = previo

    control_cache_previa = {
        "identidad_solicitada": identidad_instagram,
        "identidad_almacenada": None,
        "plataforma_almacenada": None,
        "estado": "SIN_CACHE_PREVIA",
        "compatible": False,
    }

    if previo is not None:

        contenido_previo = (
            previo.get("contenido")
            if isinstance(previo, dict)
            else None
        )

        if not isinstance(contenido_previo, dict):

            control_cache_previa["estado"] = (
                "CACHE_PREVIA_INVALIDA"
            )

            previo = None

        else:

            identidad_previa = contenido_previo.get(
                "identificador_tecnico"
            )

            plataforma_previa = contenido_previo.get(
                "plataforma"
            )

            control_cache_previa[
                "identidad_almacenada"
            ] = identidad_previa

            control_cache_previa[
                "plataforma_almacenada"
            ] = plataforma_previa

            if plataforma_previa != "INSTAGRAM":

                control_cache_previa["estado"] = (
                    "PLATAFORMA_NO_COINCIDENTE"
                )

                previo = None

            elif (
                identidad_previa
                and identidad_previa != identidad_instagram
            ):

                control_cache_previa["estado"] = (
                    "IDENTIDAD_NO_COINCIDENTE"
                )

                previo = None

            elif not identidad_previa:

                control_cache_previa["estado"] = (
                    "ASOCIACION_HISTORICA_POR_URL"
                )

                control_cache_previa["compatible"] = True

            else:

                control_cache_previa["estado"] = (
                    "IDENTIDAD_ASOCIADA"
                )

                control_cache_previa["compatible"] = True    

    # Una asociacion historica por URL no constituye
    # una acreditacion tecnica de la publicacion.

    if (
        previo is not None
        and control_cache_previa["estado"]
        == "ASOCIACION_HISTORICA_POR_URL"
    ):
        previo = deepcopy(previo)

        contenido_previo = previo["contenido"]

        contenido_previo["identidad_verificada"] = False
        contenido_previo["metricas_atribuibles"] = False

        for nombre in (
            "procedencia_metrica",
            "campos_heredados",
            "metricas_heredadas",
        ):
            registros = contenido_previo.get(nombre)

            if not isinstance(registros, dict):
                continue

            for indicador in ("me_gusta", "comentarios"):

                registro = registros.get(indicador)

                if isinstance(registro, dict):
                    registro["atribuible"] = False
                    
    if previo and not actualizar:
        return {
            "estado": "GUARDADOS",
            "datos": previo.get("contenido"),
            "guardado_en": previo.get("guardado_en"),
            "procedencia": "CACHE_METRICAS",
            "control_cache_previa": control_cache_previa,
        }
    try:
        with httpx.Client(timeout=20, follow_redirects=False, headers={"User-Agent": "Mozilla/5.0"}) as cliente:
            respuesta = cliente.get(url)
            respuesta.raise_for_status()
        if "text/html" not in respuesta.headers.get("content-type", "").lower():
            raise ValueError("RESPUESTA_NO_HTML")
        datos = ExtractorMetricasSociales().extraer(url=url, html=respuesta.text)
        contenido = {
            "plataforma": datos.plataforma,
            "identificador_tecnico": ExtractorMetricasSociales.identificar_publicacion(url),
            "descripcion": datos.descripcion,
            "imagen_url": datos.imagen_url,
            "autor": datos.autor,
            "autor_identificador": datos.autor_identificador,
            "autor_plataforma": "INSTAGRAM" if datos.autor_identificador else None,
            "autor_procedencia": datos.autor_procedencia,
            "publicado_en": datos.publicado_en.date().isoformat() if datos.publicado_en else None,
            "me_gusta": datos.me_gusta, "me_gusta_aproximado": datos.me_gusta_aproximado,
            "comentarios": datos.comentarios, "recuperado_en": datos.recuperado_en.isoformat() if datos.recuperado_en else None,
            "fuente": datos.fuente,
            "identidad_verificada": datos.identidad_verificada,
            "metricas_atribuibles": datos.metricas_atribuibles,
            "verificacion_identidad_tecnica": (
                datos.verificacion_identidad_tecnica
            ),            
        }
        # Verificar la lectura nueva antes de incorporar
        # informacion historica.
        lectura_original = deepcopy(contenido)
        campos_documentales = (
            "descripcion",
            "imagen_url",
            "autor",
            "autor_identificador",
            "autor_plataforma",
            "autor_procedencia",
            "publicado_en",
        )

        indicadores = ("me_gusta", "comentarios")

        anterior = (
            previo.get("contenido")
            if isinstance(previo, dict)
            else None
        )

        if not any(
            contenido.get(campo) is not None
            for campo in campos_documentales + indicadores
        ):
            if previo:
                return {
                    "estado": "GUARDADOS_CON_LECTURA_SIN_DATOS",
                    "datos": anterior,
                    "guardado_en": previo.get("guardado_en"),
                    "procedencia": "CACHE_METRICAS",
                    "control_cache_previa": control_cache_previa,
                    "control_persistencia": {
                        "persistido": False,
                        "motivo": "LECTURA_SIN_DATOS",
                    },
                }

            return {
                "estado": "HTML_SIN_METADATOS",
                "datos": contenido,
                "procedencia": "INSTAGRAM_HTML_PUBLICO",
                "control_cache_previa": control_cache_previa,
                "control_persistencia": {
                    "persistido": False,
                    "motivo": "LECTURA_SIN_DATOS",
                },
            }
            if previo:
                return {
                    "estado": "GUARDADOS_CON_LECTURA_SIN_DATOS",
                    "datos": anterior,
                    "guardado_en": previo.get("guardado_en"),
                    "procedencia": "CACHE_METRICAS",
                }

            return {
                "estado": "HTML_SIN_METADATOS",
                "datos": contenido,
                "procedencia": "INSTAGRAM_HTML_PUBLICO",
            }

        # Reutilizar el normalizador y conciliador general.
        normalizar = (
            CoordinadorRecuperacionDigital
            .preparar_lecturas_metricas
        )

        lecturas_anteriores = normalizar(
            anterior,
            indicadores=indicadores,
        )

        lecturas_recientes = normalizar(
            contenido,
            indicadores=indicadores,
        )

        conciliacion = (
            CoordinadorRecuperacionDigital
            .conciliar_lecturas_metricas(
                lecturas_anteriores,
                lecturas_recientes,
                indicadores=indicadores,
            )
        )

        heredados = {}
        procedencias = {}

        for campo in indicadores:

            vigente = conciliacion[
                "lecturas_vigentes"
            ].get(campo)

            decision = conciliacion[
                "decisiones"
            ].get(campo)

            es_anterior = (
                vigente is not None
                and decision != "LECTURA_RECIENTE"
            )

            # Si ninguna lectura esta acreditada,
            # conservar el conocimiento tecnico disponible
            # sin promoverlo a metrica atribuible.
            if vigente is None:
                vigente = lecturas_anteriores.get(campo)

                if vigente is not None:
                    es_anterior = True
                else:
                    vigente = lecturas_recientes.get(campo)

                if vigente is not None:
                    vigente = dict(vigente)
                    vigente["atribuible"] = False

            if vigente is None:
                contenido[campo] = None
                continue

            contenido[campo] = vigente["valor"]

            contenido[f"{campo}_aproximado"] = (
                vigente.get("aproximado")
            )

            procedencias[campo] = {
                "capturado_en": vigente.get("recuperado_en"),
                "fuente": vigente.get("fuente"),
                "atribuible": vigente.get("atribuible") is True,
            }

            if es_anterior:
                heredados[campo] = {
                    **(vigente.get("herencia_original") or {}),
                    "procedencia": "CACHE_METRICAS_ANTERIOR",
                    "recuperado_en": vigente.get("recuperado_en"),
                    "fuente": vigente.get("fuente"),
                    "atribuible": vigente.get("atribuible") is True,
                }

        contenido["procedencia_metrica"] = procedencias

        contenido["conciliacion_metricas"] = conciliacion

        # Preservar informacion documental anterior.
        # Una lectura no verificada no debe sustituirla.
        if isinstance(anterior, dict):

            herencias_anteriores = (
                anterior.get("campos_heredados") or {}
            )

            for campo in campos_documentales:

                if (
                    anterior.get(campo) is not None
                    and (
                        contenido.get(campo) is None
                        or not datos.identidad_verificada
                    )
                ):
                    contenido[campo] = anterior[campo]

                    heredados[campo] = (
                        herencias_anteriores.get(campo)
                        or {
                            "procedencia": "CACHE_METRICAS_ANTERIOR",
                            "guardado_en": previo.get("guardado_en"),
                            "recuperado_en": anterior.get(
                                "recuperado_en"
                            ),
                            "fuente": anterior.get("fuente"),
                        }
                    )

        if heredados:
            contenido["campos_heredados"] = heredados

        # Recuperación documental complementaria de Instagram.
        # Un fallo DOM nunca invalida los metadatos Open Graph.
        try:
            from app.services.web.recuperacion_instagram_dom import (
                recuperar_instagram_dom,
            )

            documental = recuperar_instagram_dom(url)

            comentarios_dom = documental.get("comentarios") or []

            contenido["interacciones_recuperadas"] = [
                {
                    "plataforma": "INSTAGRAM",
                    "tipo": "COMENTARIO",
                    "identificador": comentario.get("identificador"),
                    "autor": comentario.get("autor"),
                    "texto": comentario.get("texto"),
                    "fecha_hora_original": comentario.get(
                        "fecha_hora_original"
                    ),
                    "url": comentario.get("url"),
                    "procedencia": "INSTAGRAM_DOM_PUBLICO",
                }
                for comentario in comentarios_dom
                if comentario.get("identificador")
                and comentario.get("autor")
                and comentario.get("texto")
            ]

            # Consolidar evidencia documental por ID técnico.
            # Una lectura parcial nunca elimina comentarios ya recuperados.
            anteriores_dom = (
                anterior.get("interacciones_recuperadas") or []
                if isinstance(anterior, dict)
                else []
            )

            consolidados = {}

            for comentario in anteriores_dom:
                if not isinstance(comentario, dict):
                    continue

                identificador = comentario.get("identificador")
                if identificador:
                    consolidados[str(identificador)] = dict(comentario)

            for comentario in contenido["interacciones_recuperadas"]:
                identificador = str(comentario["identificador"])

                previo_comentario = consolidados.get(
                    identificador, {}
                )

                consolidados[identificador] = {
                    **previo_comentario,
                    **{
                        campo: valor
                        for campo, valor in comentario.items()
                        if valor is not None
                    },
                }

            contenido["interacciones_recuperadas"] = list(
                consolidados.values()
            )

            contenido["comentarios_texto_recuperado"] = len(
                contenido["interacciones_recuperadas"]
            )

            contenido["cobertura_documental"] = documental.get(
                "cobertura"
            )

            contenido["recuperacion_dom_en"] = documental.get(
                "recuperado_en"
            )

        except Exception as exc:
            contenido["estado_recuperacion_dom"] = (
                "PENDIENTE_ERROR_TECNICO"
            )
            contenido["error_recuperacion_dom"] = type(exc).__name__

            # Preservar comentarios previamente recuperados.
            anterior_dom = (
                previo.get("contenido")
                if isinstance(previo, dict)
                else None
            )

            if isinstance(anterior_dom, dict):
                for campo in (
                    "interacciones_recuperadas",
                    "comentarios_texto_recuperado",
                    "cobertura_documental",
                    "recuperacion_dom_en",
                ):
                    if anterior_dom.get(campo) is not None:
                        contenido[campo] = anterior_dom[campo]                        

        # Una clave incompatible no debe ser sobrescrita.
        # La nueva lectura queda disponible sin modificar
        # el antecedente almacenado.

        if (
            previo_original is not None
            and not control_cache_previa["compatible"]
        ):
            return {
                "estado": "NUEVOS_SIN_PERSISTENCIA",
                "datos": contenido,
                "procedencia": "INSTAGRAM_HTML_PUBLICO",
                "campos_heredados": heredados,
                "control_cache_previa": control_cache_previa,
                "control_persistencia": {
                    "persistido": False,
                    "motivo": "CACHE_PREVIA_INCOMPATIBLE",
                },
            }

        try:
            registro = guardar(
                "metricas",
                url,
                contenido,
                antecedente_esperado=previo_original,
            )

        except ConflictoActualizacionCache as exc:

            return {
                "estado": "NUEVOS_SIN_PERSISTENCIA",
                "datos": lectura_original,
                "procedencia": "INSTAGRAM_HTML_PUBLICO",
                "campos_heredados": {},
                "error_tipo": type(exc).__name__,
                "control_cache_previa": control_cache_previa,
                "control_persistencia": {
                    "persistido": False,
                    "motivo": "ANTECEDENTE_MODIFICADO_CONCURRENTEMENTE",
                },
            }

        return {
            "estado": "NUEVOS",
            "datos": contenido,
            "guardado_en": registro.get("guardado_en"),
            "procedencia": "INSTAGRAM_HTML_PUBLICO",
            "campos_heredados": heredados,
            "control_cache_previa": control_cache_previa,
            "control_persistencia": {
                "persistido": True,
                "motivo": "ESCRITURA_AUTORIZADA",
            },
        }
    except (httpx.HTTPError, ValueError, OSError) as exc:

        control_persistencia = {
            "persistido": False,
            "motivo": "ERROR_RECUPERACION_O_ESCRITURA",
        }

        if previo:
            return {
                "estado": "GUARDADOS_CON_ERROR_ACTUALIZACION",
                "datos": previo.get("contenido"),
                "guardado_en": previo.get("guardado_en"),
                "procedencia": "CACHE_METRICAS",
                "error_tipo": type(exc).__name__,
                "control_cache_previa": control_cache_previa,
                "control_persistencia": control_persistencia,
            }

        return {
            "estado": "PENDIENTE_ERROR_TECNICO",
            "datos": None,
            "procedencia": "INSTAGRAM_HTML_PUBLICO",
            "error_tipo": type(exc).__name__,
            "control_cache_previa": control_cache_previa,
            "control_persistencia": control_persistencia,
        }


def recuperar_perfil_instagram_publico(fila: dict, *, actualizar: bool = False) -> dict:
    """Recupera metadatos de perfil sin certificar identidad ni atribuir seguidores."""
    from app.services.web.extractor_metricas_sociales import (
        identificar_perfil_instagram, extraer_perfil_instagram,
    )
    import httpx
    url = str(fila.get("url") or "").strip()
    usuario = identificar_perfil_instagram(url)
    if usuario is None:
        return {"estado": "URL_NO_ES_PERFIL", "datos": None, "procedencia": "VALIDACION_URL"}
    clave = f"https://www.instagram.com/{usuario}/"
    previo = leer("perfiles_instagram", clave)
    if previo and not actualizar:
        return {"estado": "GUARDADOS", "datos": previo.get("contenido"),
                "guardado_en": previo.get("guardado_en"), "procedencia": "CACHE_PERFIL"}
    try:
        with httpx.Client(timeout=20, follow_redirects=False,
                          headers={"User-Agent": "Mozilla/5.0"}) as cliente:
            respuesta = cliente.get(clave)
            respuesta.raise_for_status()
        if respuesta.status_code != 200 or "text/html" not in respuesta.headers.get("content-type", "").lower():
            raise ValueError("RESPUESTA_NO_HTML")
        if len(respuesta.content) > 2_000_000:
            raise ValueError("HTML_DEMASIADO_GRANDE")
        perfil = extraer_perfil_instagram(clave, respuesta.text)
        datos = {"plataforma": "INSTAGRAM", "tipo": "PERFIL", "usuario": perfil.usuario,
                 "url_perfil": perfil.url, "nombre": perfil.nombre, "biografia": perfil.biografia,
                 "seguidores": perfil.seguidores, "seguidores_aproximados": perfil.seguidores_aproximados,
                 "literal_seguidores": perfil.literal_seguidores,
                 "recuperado_en": perfil.recuperado_en.isoformat(), "fuente": perfil.fuente,
                 "identidad_verificada": False, "metricas_atribuibles": False}
        # No cachear respuestas sin información: un bloqueo HTML no es evidencia.
        if not any((datos["nombre"], datos["biografia"], datos["seguidores"] is not None)):
            return {"estado": "PERFIL_SIN_METADATOS", "datos": datos, "procedencia": "INSTAGRAM_HTML_PUBLICO"}
        registro = guardar("perfiles_instagram", clave, datos)
        return {"estado": "NUEVOS", "datos": datos, "guardado_en": registro.get("guardado_en"),
                "procedencia": "INSTAGRAM_HTML_PUBLICO"}
    except (httpx.HTTPError, ValueError, OSError) as exc:
        if previo:
            return {"estado": "GUARDADOS_CON_ERROR_ACTUALIZACION", "datos": previo.get("contenido"),
                    "guardado_en": previo.get("guardado_en"), "procedencia": "CACHE_PERFIL",
                    "error_tipo": type(exc).__name__}
        return {"estado": "PENDIENTE_ERROR_TECNICO", "datos": None,
                "procedencia": "INSTAGRAM_HTML_PUBLICO", "error_tipo": type(exc).__name__}


# Segunda oportunidad: leer texto público de URL sin alterar el inventario.
# No se inspeccionan redes privadas, endpoints internos ni Facebook pausado.
def _texto_publico_url(url: str, *, cliente=None, solo_metadatos: bool = False) -> dict:
    import ipaddress
    import socket
    from html.parser import HTMLParser
    from urllib.parse import urlparse

    class _TextoHTML(HTMLParser):
        def __init__(self):
            super().__init__()
            self.titulo = []
            self.descripcion = []
            self.urls_identidad = []
            self.open_graph = {}
            self.contenido = []
            self.fechas = []
            self._title = False
            self._article = 0
            self._ignorar = 0

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "title":
                self._title = True
            if tag in {"script", "style", "noscript"}:
                self._ignorar += 1
            if tag in {"article", "main"}:
                self._article += 1
            if tag == "meta":
                clave = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
                valor = (a.get("content") or "").strip()
                if solo_metadatos and clave in {"og:type", "og:title", "og:description"} and valor:
                    valores = self.open_graph.setdefault(clave, [])
                    if valor not in valores:
                        valores.append(valor[:2500])
                if clave in {"og:url", "twitter:url"} and valor:
                    self.urls_identidad.append((clave, valor))
                if clave in {"description", "og:description", "twitter:description", "og:title", "twitter:title"} and valor:
                    self.descripcion.append(valor[:2500])
                if clave in {"article:published_time", "datepublished", "pubdate", "date", "dc.date.issued", "citation_publication_date"} and valor:
                    self.fechas.append((clave, valor))
            if tag == "link" and (a.get("rel") or "").lower() == "canonical" and a.get("href"):
                self.urls_identidad.append(("canonical", a["href"]))
            if tag == "time" and a.get("datetime"):
                self.fechas.append(("time:datetime", a["datetime"]))

        def handle_endtag(self, tag):
            if tag == "title":
                self._title = False
            if tag in {"script", "style", "noscript"}:
                self._ignorar = max(0, self._ignorar - 1)
            if tag in {"article", "main"}:
                self._article = max(0, self._article - 1)

        def handle_data(self, data):
            if self._title:
                self.titulo.append(data)
            if not solo_metadatos and self._article and not self._ignorar and data.strip():
                self.contenido.append(data.strip())

    def _fecha_documental(fechas):
        from datetime import date, datetime
        from re import fullmatch
        for fuente, literal in fechas:
            valor = literal.strip()
            try:
                if fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
                    fecha = date.fromisoformat(valor)
                elif fullmatch(r"\d{4}-\d{2}-\d{2}T.*", valor):
                    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00")).date()
                else:
                    continue
                return fecha.isoformat(), fuente
            except ValueError:
                continue
        return None, None

    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or u.username or u.password or u.port not in (None, 443):
        return {"estado": "URL_NO_SEGURA"}
    if host == "localhost" or host.endswith((".local", ".internal", ".localhost")):
        return {"estado": "URL_NO_SEGURA"}
    try:
        # Bloquear IP privadas, loopback, link-local, etc. y DNS que resuelva a ellas.
        for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
            if not ipaddress.ip_address(info[4][0]).is_global:
                return {"estado": "URL_NO_SEGURA"}
    except (OSError, ValueError):
        return {"estado": "PENDIENTE_DNS"}
    import httpx
    try:
        if cliente is None:
            with httpx.Client(timeout=8, follow_redirects=False,
                              headers={"User-Agent": "Mozilla/5.0"}) as c:
                r = c.get(url)
        else:
            r = cliente.get(url)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", "").lower():
            resultado = {"estado": "NO_HTML_PUBLICO", "codigo_http": r.status_code}
            if solo_metadatos:
                resultado["url_respuesta"] = str(r.url)
                if r.status_code in (429, 503) and r.headers.get("Retry-After"):
                    resultado["retry_after"] = r.headers["Retry-After"]
            return resultado
        if len(r.content) > 2_000_000:
            return {"estado": "HTML_DEMASIADO_GRANDE"}
        parser = _TextoHTML()
        parser.feed(r.text)
        fecha, fuente_fecha = _fecha_documental(parser.fechas)
        return {"estado": "TEXTO_PUBLICO", "titulo": " ".join(parser.titulo)[:2500],
                "descripcion": " ".join(parser.descripcion)[:7000],
                "contenido": " ".join(parser.contenido)[:12000],
                "publicado_en": fecha,
                "fuente_fecha_publicacion": f"HTML_PUBLICO_URL:{fuente_fecha}" if fuente_fecha else None,
                "procedencia": "HTML_PUBLICO_URL",
                "url_respuesta": str(r.url),
                "consultado_en": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
                "urls_identidad_html": [{"tipo": tipo, "url": u} for tipo, u in parser.urls_identidad],
                **({"open_graph_documental": parser.open_graph} if solo_metadatos else {})}
    except httpx.TimeoutException as exc:
        return {"estado": "TIMEOUT" if solo_metadatos else "PENDIENTE_ERROR_TECNICO",
                "error_tipo": type(exc).__name__}
    except httpx.TransportError as exc:
        return {"estado": "ERROR_TRANSPORTE" if solo_metadatos else "PENDIENTE_ERROR_TECNICO",
                "error_tipo": type(exc).__name__}
    except (httpx.HTTPError, ValueError, UnicodeError) as exc:
        return {"estado": "PENDIENTE_ERROR_TECNICO", "error_tipo": type(exc).__name__}



def _fila_ampliada(fila: dict, datos: dict | None) -> dict:
    """Incorpora texto documental sin perder el contenido previo.

    No utiliza autor, contadores, seguidores ni datos de descubrimiento
    como prueba de pertinencia.
    """
    ampliada = dict(fila)

    if not isinstance(datos, dict):
        return ampliada

    for campo in ("titulo", "descripcion", "contenido"):
        anterior = str(ampliada.get(campo) or "").strip()
        nuevo = str(datos.get(campo) or "").strip()

        if not nuevo:
            continue

        if not anterior:
            ampliada[campo] = nuevo
        elif nuevo != anterior and nuevo not in anterior:
            ampliada[campo] = f"{anterior} {nuevo}"

    return ampliada


class CoordinadorRecuperacionDigital:
    """Único orquestador de adquisición desde inventario existente.

    No redescubre, no invoca IA y no persiste en cortes. Se conecta a servicios
    existentes por adaptadores explícitos. Facebook permanece pausado.
    """

 
    def __init__(
        self,
        *,
        adaptadores: Mapping[str, Callable] | None = None,
        recuperador_youtube: Callable | None = None,
    ):

        self.adaptadores = (
            {
                "INSTAGRAM": recuperar_instagram_publico,
                "FACEBOOK": recuperar_facebook_publico,
            }
            if adaptadores is None
            else dict(adaptadores)
        )

        self.recuperador_youtube = (
            recuperador_youtube or recuperar_youtube_inventario
        )

    def preparar_recuperacion_acreditadas(
        self,
        evidencias: list[dict],
    ) -> list[dict]:
        """Prepara referencias acreditadas para adquisición.

        No ejecuta EMM, no modifica las evidencias originales
        y no convierte perfiles en publicaciones.
        """
        from app.services.web.extractor_metricas_sociales import (
            identificar_perfil_instagram,
        )

        filas = []

        estados_admitidos = {
            "ADMITIDO_CONTEXTUAL",
            "ACREDITADO_CONTEXTUAL",
            "PERTINENCIA_INDICE_CONFIRMADA",
        }

        for indice, evidencia in enumerate(evidencias):
            if not isinstance(evidencia, dict):
                raise ValueError(
                    "Evidencia acreditada inválida"
                )

            estado = str(
                evidencia.get("estado_acreditacion_flash") or ""
            ).upper()

            if estado not in estados_admitidos:
                raise ValueError(
                    "El corpus contiene evidencias no acreditadas"
                )

            url = str(evidencia.get("url") or "").strip()

            plataforma = (
                plataforma_de_url(url)
                if url
                else str(
                    evidencia.get("plataforma") or ""
                ).upper()
            )

            if not url:
                tipo = "SIN_URL"
                identidad = None

            elif (
                plataforma == "INSTAGRAM"
                and identificar_perfil_instagram(url)
            ):
                tipo = "PERFIL"
                identidad = url
            elif plataforma == "INSTAGRAM":
                identidad_instagram = (
                    ExtractorMetricasSociales.identificar_publicacion(url)
                )

                tipo = (
                    "PUBLICACION"
                    if identidad_instagram
                    else "RECURSO_DIGITAL"
                )

                identidad = identidad_instagram or url

            elif plataforma == "FACEBOOK":
                tipo = "PUBLICACION"
                identidad = (
                    ExtractorFacebookPublico
                    .identificar_publicacion(url)
                    or url
                )

            elif plataforma == "YOUTUBE":
                tipo = "PUBLICACION"
                identidad = (
                    ExtractorYoutubePublico
                    .identificar_video(url)
                    or url
                )

            else:
                tipo = "RECURSO_DIGITAL"
                identidad = url

            filas.append({
                "indice_corpus": indice,
                "url": url,
                "plataforma": plataforma,
                "tipo_recurso": tipo,
                "identidad_recuperacion": identidad,
                "estado_acreditacion_flash": estado,
                "origen_evidencia": evidencia.get(
                    "origen_evidencia"
                ),
            })

        return filas

    def recuperar_corpus_acreditado(
        self,
        consulta: str,
        evidencias: list[dict],
        *,
        actualizar: bool = True,
    ) -> dict:
        """Adquisición técnica sin reevaluación contextual.

        Conserva el corpus recibido y devuelve lecturas
        independientes para su posterior conciliación.
        """
        filas = self.preparar_recuperacion_acreditadas(
            evidencias
        )

        grupos = {}

        for fila in filas:
            identidad = fila["identidad_recuperacion"]

            if not identidad:
                continue

            clave = (
                fila["plataforma"],
                identidad,
            )

            grupos.setdefault(clave, []).append(fila)
        # Recuperar el patrimonio historico de las
        # publicaciones Instagram del corpus acreditado.

        identidades_instagram = {
            fila["url"]: fila["identidad_recuperacion"]
            for fila in filas
            if fila["plataforma"] == "INSTAGRAM"
            and fila["tipo_recurso"] == "PUBLICACION"
            and fila["identidad_recuperacion"]
        }

        historico_instagram = {}

        if identidades_instagram:

            registros_historicos = (
                leer_registros_metricas_por_clave()
            )

            resolucion_instagram = (
                resolver_identidades_metricas(
                    registros_historicos,
                    identidades_instagram,
                    "INSTAGRAM",
                )
            )

            historico_instagram = (
                resolucion_instagram["grupos"]
            )

        # YouTube: reutilizar el recuperador existente
        # y su procesamiento por lotes.
        filas_youtube = [
            referencias[0]
            for clave, referencias in grupos.items()
            if clave[0] == "YOUTUBE"
        ]

        videos = {}
        error_youtube = None

        if filas_youtube:
            try:
                with tempfile.TemporaryDirectory() as carpeta:
                    ruta = Path(carpeta) / "inventario.csv"

                    with ruta.open(
                        "w",
                        encoding="utf-8-sig",
                        newline="",
                    ) as archivo:
                        escritor = csv.DictWriter(
                            archivo,
                            fieldnames=["url"],
                        )

                        escritor.writeheader()

                        escritor.writerows([
                            {"url": fila["url"]}
                            for fila in filas_youtube
                        ])

                    resultado = self.recuperador_youtube(
                        consulta,
                        actualizar=actualizar,
                        ruta=ruta,
                    )

                    videos = resultado.get("videos") or {}

            except (ValueError, OSError, RuntimeError) as exc:
                error_youtube = type(exc).__name__

        lecturas = []

        for clave, referencias in grupos.items():
            plataforma, identidad = clave

            representante = referencias[0]
            url = representante["url"]

            fila = deepcopy(
                evidencias[representante["indice_corpus"]]
            )

            fila["url"] = url

            try:
                if plataforma == "YOUTUBE":
                    video_id = (
                        ExtractorYoutubePublico
                        .identificar_video(url)
                    )

                    registro = videos.get(video_id, {})

                    metricas = deepcopy(
                        registro.get("metricas")
                    )

                    if isinstance(metricas, dict):
                        identidad_coincidente = (
                            bool(video_id)
                            and metricas.get("video_id")
                            == video_id
                            and metricas.get("plataforma")
                            == "YOUTUBE"
                            and metricas.get("fuente")
                            == "YOUTUBE_DATA_API_V3"
                        )

                        metricas["identidad_verificada"] = (
                            identidad_coincidente
                        )

                        metricas["metricas_atribuibles"] = (
                            identidad_coincidente
                        )

                        metricas["verificacion_identidad_tecnica"] = {
                            "solicitada": video_id,
                            "recuperada": metricas.get(
                                "video_id"
                            ),
                            "metodo": (
                                "COINCIDENCIA_ID_YOUTUBE_API"
                            ),
                            "coincidente": (
                                identidad_coincidente
                            ),
                        }

                    respuesta = {
                        "estado": registro.get("estado") or (
                            "PENDIENTE_ERROR_TECNICO"
                            if error_youtube
                            else "NO_DISPONIBLE_EN_API"
                        ),
                        "datos": metricas,
                        "guardado_en": registro.get(
                            "guardado_en"
                        ),
                        "procedencia": "YOUTUBE_API_O_CACHE",
                        "error_tipo": error_youtube,
                    }

                elif representante["tipo_recurso"] == "PERFIL":
                    respuesta = (
                        recuperar_perfil_instagram_publico(
                            fila,
                            actualizar=actualizar,
                        )
                    )

                elif plataforma in self.adaptadores:
                    respuesta = self.adaptadores[plataforma](
                        fila,
                        actualizar=actualizar,
                    )

                else:
                    documento = _texto_publico_url(url)

                    respuesta = {
                        "estado": documento.get("estado")
                        or "SIN_ESTADO",
                        "datos": None,
                        "documento_recuperado": documento,
                        "procedencia": "HTML_PUBLICO_URL",
                    }

                if (
                    not isinstance(respuesta, dict)
                    or not respuesta.get("estado")
                ):
                    raise ValueError(
                        "Recuperación sin estado verificable"
                    )

            except (ValueError, OSError, RuntimeError) as exc:
                respuesta = {
                    "estado": "PENDIENTE_ERROR_TECNICO",
                    "datos": None,
                    "error_tipo": type(exc).__name__,
                }

            lectura = {
                "plataforma": plataforma,
                "identidad_recuperacion": identidad,
                "tipo_recurso": representante["tipo_recurso"],
                "url_consultada": url,
                "indices_corpus": [
                    referencia["indice_corpus"]
                    for referencia in referencias
                ],
                "respuesta": deepcopy(respuesta),
            }

            if (
                plataforma == "INSTAGRAM"
                and representante["tipo_recurso"]
                == "PUBLICACION"
            ):
                observaciones = deepcopy(
                    historico_instagram.get(
                        identidad, []
                    )
                )

                lectura["observaciones_historicas"] = (
                    observaciones
                )

                datos_actuales = respuesta.get("datos")

                identidad_recuperada = None
                plataforma_recuperada = None

                if isinstance(datos_actuales, dict):
                    identidad_recuperada = (
                        datos_actuales.get(
                            "identificador_tecnico"
                        )
                    )

                    plataforma_recuperada = (
                        datos_actuales.get("plataforma")
                    )

                identidad_coincidente = (
                    isinstance(datos_actuales, dict)
                    and plataforma_recuperada == plataforma
                    and identidad_recuperada == identidad
                )

                if not isinstance(datos_actuales, dict):
                    estado_identidad = "SIN_DATOS_ACTUALES"

                elif plataforma_recuperada != plataforma:
                    estado_identidad = "PLATAFORMA_NO_COINCIDENTE"

                elif not identidad_recuperada:
                    estado_identidad = "SIN_IDENTIFICADOR_TECNICO"

                elif not identidad_coincidente:
                    estado_identidad = "IDENTIDAD_NO_COINCIDENTE"

                else:
                    estado_identidad = "IDENTIDAD_ASOCIADA"

                lectura["control_identidad_respuesta"] = {
                    "solicitada": identidad,
                    "recuperada": identidad_recuperada,
                    "plataforma_solicitada": plataforma,
                    "plataforma_recuperada": plataforma_recuperada,
                    "coincidente": identidad_coincidente,
                    "estado": estado_identidad,
                }

                datos_para_conciliar = (
                    datos_actuales
                    if identidad_coincidente
                    else None
                )

                lectura["conciliacion_historica"] = (
                    self.conciliar_historial_metricas(
                        observaciones,
                        datos_para_conciliar,
                        indicadores=(
                            "me_gusta",
                            "comentarios",
                        ),
                    )
                )

            lecturas.append(lectura)

        return {
            "total_corpus": len(evidencias),
            "identidades_recuperacion": len(grupos),
            "total_lecturas": len(lecturas),
            "registros_sin_url": [
                fila["indice_corpus"]
                for fila in filas
                if not fila["url"]
            ],
            "lecturas": lecturas,
        }

    @staticmethod
    def conciliar_valores_metricas(
        anteriores: dict | None,
        recientes: dict | None,
        *,
        indicadores: tuple[str, ...],
    ) -> dict:
        """Concilia valores sin eliminar lecturas anteriores.

        Recibe exclusivamente métricas previamente
        validadas y atribuidas a la misma identidad.
        """
        from math import isfinite

        anteriores = anteriores or {}
        recientes = recientes or {}

        def valor_valido(valor):
            return (
                isinstance(valor, (int, float))
                and not isinstance(valor, bool)
                and isfinite(valor)
                and valor >= 0
            )

        valores = {}
        decisiones = {}

        for indicador in indicadores:
            anterior = anteriores.get(indicador)
            reciente = recientes.get(indicador)

            if valor_valido(reciente):
                valores[indicador] = deepcopy(reciente)
                decisiones[indicador] = "LECTURA_RECIENTE"

            elif valor_valido(anterior):
                valores[indicador] = deepcopy(anterior)
                decisiones[indicador] = "LECTURA_CONSERVADA"

            else:
                valores[indicador] = None
                decisiones[indicador] = "SIN_LECTURA_VALIDA"

        return {
            "valores": valores,
            "decisiones": decisiones,
        }

    @staticmethod
    def preparar_lecturas_metricas(
        datos: dict | None,
        *,
        indicadores: tuple[str, ...],
        exigir_atribucion: bool = True,
    ) -> dict:
        """Normaliza lecturas sin alterar su procedencia
        ni acreditar automáticamente métricas candidatas.
        """
        datos = datos or {}

        procedencias = datos.get("procedencia_metrica") or {}
        plataforma = str(datos.get("plataforma") or "").upper()

        # Facebook: DOM y HTML representan las reacciones
        # mediante dos nombres distintos del mismo indicador.
        if (
            plataforma == "FACEBOOK"
            and "me_gusta" in indicadores
        ):
            indicadores_restantes = tuple(
                indicador
                for indicador in indicadores
                if indicador not in ("me_gusta", "reacciones")
            )

            normalizador = (
                CoordinadorRecuperacionDigital
                .preparar_lecturas_metricas
            )

            resultado = normalizador(
                datos,
                indicadores=indicadores_restantes,
            )

            lectura_dom = None
            lectura_html = None

            # Normalizar cada representación por separado,
            # conservando sus propios metadatos.
            for campo in ("me_gusta", "reacciones"):
                if datos.get(campo) is None:
                    continue

                copia = deepcopy(datos)

                # Utilizar una clave temporal para evitar
                # volver a ingresar en esta equivalencia.
                temporal = "_contador_reacciones"

                copia[temporal] = copia[campo]

                copia[f"{temporal}_aproximado"] = (
                    copia.get(f"{campo}_aproximado")
                )

                for nombre in (
                    "procedencia_metrica",
                    "campos_heredados",
                    "metricas_heredadas",
                ):
                    registros = copia.get(nombre)

                    if isinstance(registros, dict):
                        registros.pop(temporal, None)

                        if campo in registros:
                            registros[temporal] = deepcopy(
                                registros[campo]
                            )

                lectura = normalizador(
                    copia,
                    indicadores=(temporal,),
                ).get(temporal)

                if lectura is None:
                    continue

                lectura["campo_original"] = campo

                if campo == "me_gusta":
                    lectura_dom = lectura
                else:
                    lectura_html = lectura

            if lectura_dom is None and lectura_html is None:
                return resultado

            conciliacion = (
                CoordinadorRecuperacionDigital
                .conciliar_lecturas_metricas(
                    {"me_gusta": lectura_dom},
                    {"me_gusta": lectura_html},
                    indicadores=("me_gusta",),
                    exigir_atribucion=exigir_atribucion,
                )
            )

            vigente = conciliacion[
                "lecturas_vigentes"
            ].get("me_gusta")

            candidatas = [
                lectura
                for lectura in (lectura_dom, lectura_html)
                if lectura is not None
            ]

            if vigente is None:
                # Conservar una lectura técnica pendiente,
                # sin promoverla a métrica atribuible.
                vigente = deepcopy(candidatas[0])
                vigente["atribuible"] = False

            vigente["lecturas_originales"] = deepcopy(
                candidatas
            )

            vigente["decision_equivalencia"] = (
                conciliacion["decisiones"]["me_gusta"]
            )

            resultado["me_gusta"] = vigente

            return resultado

        heredadas = {}

        for nombre in (
            "campos_heredados",
            "metricas_heredadas",
        ):
            registros = datos.get(nombre)

            if isinstance(registros, dict):
                heredadas.update(registros)

        lecturas = {}

        for indicador in indicadores:
            valor = datos.get(indicador)

            if valor is None:
                continue

            procedencia = procedencias.get(indicador) or {}
            herencia = heredadas.get(indicador)

            es_heredada = indicador in heredadas

            if not isinstance(herencia, dict):
                herencia = {}

            if es_heredada:
                recuperado_en = (
                    procedencia.get("capturado_en")
                    or herencia.get("recuperado_en")
                )

                fuente = (
                    procedencia.get("fuente")
                    or herencia.get("fuente")
                )

            else:
                recuperado_en = (
                    procedencia.get("capturado_en")
                    or datos.get("recuperado_en")
                )

                fuente = (
                    procedencia.get("fuente")
                    or datos.get("fuente")
                )

            atribuible = (
                datos.get("metricas_atribuibles") is True
                and datos.get("identidad_verificada") is True
            )

            # Facebook conserva la acreditación técnica
            # individual de las lecturas HTML canónicas.
            if (
                plataforma == "FACEBOOK"
                and procedencia.get("identidad")
                == "IDENTIDAD_CANONICA_HTML_COINCIDENTE"
                and procedencia.get("capturado_en")
                and procedencia.get("fuente")
            ):
                atribuible = True

            # Una herencia no puede adquirir acreditación
            # por los indicadores de una captura posterior.
            elif es_heredada:
                atribuible = (
                    herencia.get("atribuible") is True
                )
            # Una procedencia individual expresamente
            # no atribuible prevalece sobre la acreditacion
            # general de la captura.
            if (
                plataforma == "INSTAGRAM"
                and procedencia.get("atribuible") is False
            ):
                atribuible = False

            lecturas[indicador] = {
                "valor": deepcopy(valor),
                "recuperado_en": recuperado_en,
                "fuente": fuente,
                "atribuible": atribuible,
                "heredada": es_heredada,
                "aproximado": datos.get(
                    f"{indicador}_aproximado"
                ),
                "procedencia_original": deepcopy(
                    procedencia
                ),
                "herencia_original": deepcopy(
                    herencia
                ),
            }

        return lecturas

    @staticmethod
    def conciliar_lecturas_metricas(
        anteriores: dict | None,
        recientes: dict | None,
        *,
        indicadores: tuple[str, ...],
        exigir_atribucion: bool = True,
    ) -> dict:
        """Selecciona lecturas acreditadas por indicador.

        Las lecturas deben estar previamente asociadas
        a una misma identidad técnica de recuperación.

        No acredita identidades ni modifica las fuentes.
        """
        from datetime import datetime, timezone
        from math import isfinite

        anteriores = anteriores or {}
        recientes = recientes or {}

        def fecha_valida(valor):
            if not isinstance(valor, str) or not valor:
                return None

            try:
                fecha = datetime.fromisoformat(
                    valor.replace("Z", "+00:00")
                )

                if fecha.tzinfo is None:
                    return None

                return fecha.astimezone(timezone.utc)

            except (ValueError, TypeError, OverflowError):
                return None

        def lectura_valida(lectura):
            if not isinstance(lectura, dict):
                return False

            valor = lectura.get("valor")

            return (
                isinstance(valor, (int, float))
                and not isinstance(valor, bool)
                and isfinite(valor)
                and valor >= 0
                and (
                    not exigir_atribucion
                    or lectura.get("atribuible") is True
                )
                and fecha_valida(
                    lectura.get("recuperado_en")
                ) is not None
                and isinstance(lectura.get("fuente"), str)
                and bool(lectura["fuente"].strip())
            )

        vigentes = {}
        decisiones = {}
        pendientes = {}

        for indicador in indicadores:
            anterior = anteriores.get(indicador)
            reciente = recientes.get(indicador)

            anterior_valida = lectura_valida(anterior)
            reciente_valida = lectura_valida(reciente)

            if reciente is not None and not reciente_valida:
                pendientes[indicador] = deepcopy(reciente)

            if reciente_valida:
                fecha_reciente = fecha_valida(
                    reciente["recuperado_en"]
                )

                fecha_anterior = (
                    fecha_valida(anterior["recuperado_en"])
                    if anterior_valida
                    else None
                )

                if (
                    fecha_anterior is None
                    or fecha_reciente > fecha_anterior
                ):
                    vigentes[indicador] = deepcopy(reciente)
                    decisiones[indicador] = "LECTURA_RECIENTE"
                    continue

                if fecha_reciente == fecha_anterior:
                    if reciente["valor"] != anterior["valor"]:
                        pendientes[indicador] = deepcopy(reciente)
                        decisiones[indicador] = (
                            "CONFLICTO_MISMA_FECHA"
                        )
                    else:
                        decisiones[indicador] = (
                            "LECTURA_YA_REGISTRADA"
                        )

                    vigentes[indicador] = deepcopy(anterior)
                    continue

            if anterior_valida:
                vigentes[indicador] = deepcopy(anterior)
                decisiones[indicador] = "LECTURA_CONSERVADA"

            else:
                vigentes[indicador] = None
                decisiones[indicador] = "SIN_LECTURA_VALIDA"

        return {
            "lecturas_vigentes": vigentes,
            "decisiones": decisiones,
            "lecturas_pendientes": pendientes,
        }

    @staticmethod
    def conciliar_historial_metricas(
        observaciones: list[dict],
        datos_actuales: dict | None,
        *,
        indicadores: tuple[str, ...],
    ) -> dict:
        """Consolida observaciones de una misma identidad.

        Reutiliza el normalizador y conciliador general.
        Conserva procedencias, pendientes y conflictos.
        No modifica las observaciones originales.
        """
        from datetime import datetime, timezone

        normalizar = (
            CoordinadorRecuperacionDigital
            .preparar_lecturas_metricas
        )

        conciliar = (
            CoordinadorRecuperacionDigital
            .conciliar_lecturas_metricas
        )

        candidatos = {
            indicador: []
            for indicador in indicadores
        }

        def incorporar(datos, referencia):

            if not isinstance(datos, dict):
                return

            lecturas = normalizar(
                datos,
                indicadores=indicadores,
            )

            for indicador, lectura in lecturas.items():

                candidatos[indicador].append({
                    "lectura": deepcopy(lectura),
                    "referencia": deepcopy(referencia),
                })

        # Incorporar observaciones historicas.
        for item in observaciones:

            registro = item["registro"]

            incorporar(
                registro.get("contenido"),
                {
                    "origen": item.get("origen_cache"),
                    "clave_cache": item.get("clave_cache"),
                    "guardado_en": registro.get("guardado_en"),
                    "metodo_asociacion": item.get(
                        "metodo_asociacion"
                    ),
                },
            )

        # Incorporar la respuesta de la ejecucion actual.
        incorporar(
            datos_actuales,
            {"origen": "RESPUESTA_ACTUAL"},
        )

        vigentes = {}
        series = {}
        pendientes = {}
        conflictos = {}

        for indicador in indicadores:

            por_fecha = {}
            pendientes[indicador] = []
            conflictos[indicador] = []
            series[indicador] = []

            for candidato in candidatos[indicador]:

                lectura = candidato["lectura"]

                # Reutilizar el conciliador para validar
                # individualmente cada observacion.
                validacion = conciliar(
                    {},
                    {indicador: lectura},
                    indicadores=(indicador,),
                )

                valida = validacion[
                    "lecturas_vigentes"
                ].get(indicador)

                if valida is None:
                    pendientes[indicador].append(
                        deepcopy(candidato)
                    )
                    continue

                fecha = datetime.fromisoformat(
                    valida["recuperado_en"].replace(
                        "Z", "+00:00"
                    )
                ).astimezone(timezone.utc)

                por_fecha.setdefault(
                    fecha, []
                ).append(candidato)

            vigente = None

            for fecha in sorted(por_fecha):

                grupo = por_fecha[fecha]

                valores = {
                    item["lectura"]["valor"]
                    for item in grupo
                }

                # No elegir arbitrariamente entre valores
                # contradictorios de una misma fecha.
                if len(valores) > 1:

                    conflictos[indicador].append({
                        "recuperado_en": fecha.isoformat(),
                        "estado": "CONFLICTO_MISMA_FECHA",
                        "lecturas": deepcopy(grupo),
                    })

                    continue

                # Priorizar la lectura exacta sobre una
                # aproximada cuando el valor es identico.
                representante = min(
                    grupo,
                    key=lambda item: (
                        item["lectura"].get(
                            "aproximado"
                        ) is not False,
                        item["lectura"].get("heredada")
                        is True,
                        str(item["lectura"].get("fuente")),
                    ),
                )

                lectura = deepcopy(
                    representante["lectura"]
                )

                lectura["recuperado_en"] = (
                    fecha.isoformat()
                )

                # Una observacion por fecha y valor,
                # conservando todas sus procedencias.
                lectura["referencias_observacion"] = [
                    deepcopy(item["referencia"])
                    for item in grupo
                ]

                series[indicador].append(
                    deepcopy(lectura)
                )

                resultado = conciliar(
                    {indicador: vigente},
                    {indicador: lectura},
                    indicadores=(indicador,),
                )

                vigente = resultado[
                    "lecturas_vigentes"
                ].get(indicador)

            vigentes[indicador] = deepcopy(vigente)

        return {
            "lecturas_vigentes": vigentes,
            "series_historicas": series,
            "lecturas_pendientes": pendientes,
            "conflictos": conflictos,
        }

    def recuperar_documentacion_pendiente(
        self, consulta: str, *, titular: str, vigentes: Mapping[str, dict],
        presupuesto: int = 10, identidad_url: Callable[[str], str],
    ) -> dict:
        """Retoma lecturas HTML publicas de un inventario DATOS guardado."""
        from datetime import datetime, timedelta, timezone
        from email.utils import parsedate_to_datetime
        from uuid import uuid4
        from urllib.parse import urldefrag, urljoin

        marco_desde_consulta(consulta)
        if not 0 <= presupuesto <= 30:
            raise ValueError("El presupuesto documental debe estar entre 0 y 30")

        archivo = ruta_inventario(consulta)
        candidatos = archivo.with_name(archivo.name.replace("inventario_", "candidatos_", 1))
        if candidatos.is_file():
            filas = leer_inventario(consulta, ruta=candidatos)
        else:
            filas = leer_inventario(consulta)
            auditoria = archivo.with_name(archivo.name.replace("inventario_", "no_admitidos_", 1))
            if auditoria.is_file():
                filas.extend(leer_inventario(consulta, ruta=auditoria))

        def fecha_guardada(valor):
            try:
                fecha = datetime.fromisoformat(str(valor))
                return fecha if fecha.tzinfo else None
            except ValueError:
                return None

        def identidad_facebook(url):
            try:
                partes = urlsplit(url)
                if partes.username or partes.password or partes.port not in (None, 443):
                    return None
                return ExtractorFacebookPublico.identificar_publicacion(url)
            except ValueError:
                return None

        def asociar(url, facebook_id, lectura):
            final = lectura.get("url_respuesta") or ""
            identidad_respuesta = identidad_facebook(final) if facebook_id else None
            if not final or (identidad_respuesta != facebook_id if facebook_id else
                             urldefrag(final).url != url):
                return identidad_respuesta, "RESPUESTA_NO_ASOCIADA"
            referencias = lectura.get("urls_identidad_html") or []
            declaraciones = [ref for ref in referencias
                             if ref.get("tipo") in {"canonical", "og:url", "twitter:url"}]
            if not any(ref["tipo"] in {"canonical", "og:url"} for ref in declaraciones):
                return identidad_respuesta, "SIN_DECLARACION_DOCUMENTAL"
            og = lectura.get("open_graph_documental") or {}
            if len(og.get("og:type", [])) != 1:
                return identidad_respuesta, "TIPO_DOCUMENTAL_NO_CONFIRMADO"
            tipo = og["og:type"][0].casefold()
            if tipo != "article" and tipo != "video" and not tipo.startswith("video."):
                return identidad_respuesta, "TIPO_DOCUMENTAL_NO_CONFIRMADO"
            if len(og.get("og:description", [])) != 1 or len(og.get("og:title", [])) > 1:
                return identidad_respuesta, "METADATOS_DOCUMENTALES_INSUFICIENTES"
            try:
                for ref in declaraciones:
                    declarada = urldefrag(urljoin(final, ref["url"])).url
                    coincide = (identidad_facebook(declarada) == facebook_id if facebook_id
                                else declarada == url)
                    if not coincide:
                        return identidad_respuesta, "DECLARACION_DOCUMENTAL_NO_COINCIDE"
            except ValueError:
                return identidad_respuesta, "DECLARACION_DOCUMENTAL_INVALIDA"
            return identidad_respuesta, "ASOCIACION_HTML_VERIFICADA"

        # Una clave historica EMM conserva su documento y su procedencia.
        # Solo proteger variantes si la identidad de una lectura tecnica ya consta.
        vigentes_facebook = {}
        for decision in vigentes.values():
            url = decision["url"]
            facebook_id = identidad_facebook(url)
            if not facebook_id:
                continue
            cache = (leer("metricas", f"facebook-dom-b6236-v1|{facebook_id}") or {}).get("contenido") or {}
            if (cache.get("fuente") == "FACEBOOK_DOM_PUBLICO"
                    and cache.get("identidad_publicacion") == facebook_id
                    and identidad_facebook(cache.get("url_solicitada") or "") == facebook_id
                    and identidad_facebook(cache.get("url_final") or "") == facebook_id):
                vigentes_facebook[facebook_id] = decision

        def clasificar(lectura, ahora):
            codigo = lectura.get("codigo_http")
            estado = lectura["estado"]
            if codigo in (429, 503) or (isinstance(codigo, int) and codigo >= 500):
                demora = timedelta(hours=1) if codigo == 429 else timedelta(minutes=15)
                literal = str(lectura.get("retry_after") or "")
                try:
                    if literal.isascii() and literal.isdecimal():
                        limite = datetime.max.replace(tzinfo=timezone.utc)
                        segundos = min(int(literal), int((limite - ahora).total_seconds()) - 1)
                        publicada = ahora + timedelta(seconds=max(0, segundos))
                    else:
                        publicada = parsedate_to_datetime(literal)
                        if publicada.tzinfo is None:
                            publicada = publicada.replace(tzinfo=timezone.utc)
                    return f"HTTP_{codigo}", max(ahora + demora, publicada)
                except (TypeError, ValueError, OverflowError):
                    return f"HTTP_{codigo}", ahora + demora
            if estado in {"TIMEOUT", "ERROR_TRANSPORTE", "PENDIENTE_DNS"}:
                return estado, ahora + timedelta(minutes=15)
            if codigo in (401, 403, 404, 410, 402):
                return f"HTTP_{codigo}", None
            if estado == "TEXTO_PUBLICO":
                return ("FRAGMENTO_PUBLICO" if lectura.get("titulo") or lectura.get("descripcion")
                        else "DOCUMENTO_INSUFICIENTE"), None
            return estado, None

        ahora = datetime.now(timezone.utc)
        mecanismo = "HTTP_PUBLICO_OPEN_GRAPH_V1"
        prioridad = {"COINCIDENCIA_NOMINAL": 0, "COINCIDENCIA_PARCIAL": 1}
        alcance = [titular, consulta.strip().casefold(), archivo.name]
        trabajos = {}
        salida = []
        bloqueos = {}
        for fila in filas:
            url = str(fila.get("url") or "").strip()
            plataforma = plataforma_de_url(url)
            evidencia = {"url": url, "plataforma": plataforma}
            salida.append(evidencia)
            decision = vigentes.get(identidad_url(url))
            if decision is None and plataforma == "FACEBOOK":
                decision = vigentes_facebook.get(identidad_facebook(url))
            if decision:
                evidencia["estado_documental"] = "ACREDITACION_VIGENTE"
                evidencia["documento_historico"] = decision["documento_acreditacion"]
                continue
            if plataforma not in {"WEB", "FACEBOOK", "X"} or not url:
                evidencia["estado_documental"] = "VIA_DOCUMENTAL_FUERA_DE_ALCANCE"
                continue
            try:
                solicitada = urldefrag(url).url
                partes = urlsplit(solicitada)
                if (partes.scheme != "https" or not partes.hostname or partes.username
                        or partes.password or partes.port not in (None, 443)):
                    evidencia["estado_documental"] = "URL_NO_SEGURA"
                    continue
                identificador = (
                    identidad_facebook(solicitada) if plataforma == "FACEBOOK" else None
                )
            except ValueError:
                evidencia["estado_documental"] = "URL_NO_SEGURA"
                continue
            proveedor = plataforma if plataforma in {"FACEBOOK", "X"} else partes.hostname
            identidad = identificador or solicitada
            clave = "DATOS:ADQUISICION_HTML:1:" + hashlib.sha256(
                json.dumps([*alcance, plataforma, identidad], ensure_ascii=False).encode()
            ).hexdigest()
            nominal = evaluar_contexto_inventario(consulta, fila)["estado"]
            rango = prioridad.get(nominal, 2)
            if clave in trabajos:
                trabajo = trabajos[clave]
                trabajo["salida"].append(evidencia)
                if rango < trabajo["rango"]:
                    trabajo.update(rango=rango, url=solicitada)
                continue
            previo = leer("evidencias_documentales", clave)
            registro = (previo or {}).get("contenido")
            registro = registro if isinstance(registro, dict) else {}
            proxima = fecha_guardada(registro.get("proximo_intento"))
            anteriores = [
                item.get("contenido") for item in historial("evidencias_documentales", clave)
            ]
            anteriores = [item for item in anteriores if isinstance(item, dict)]
            for intento in [registro, *anteriores]:
                bloqueo = fecha_guardada(intento.get("proximo_intento"))
                if intento.get("estado_documental") in {"HTTP_429", "HTTP_503"} and bloqueo and bloqueo > ahora:
                    bloqueos[proveedor] = max(bloqueo, bloqueos.get(proveedor, ahora))
            if not registro.get("ultimo_documento_valido"):
                for intento in reversed(anteriores):
                    documento = intento.get("ultimo_documento_valido")
                    if isinstance(documento, dict) and documento.get("asociacion_documental") == "ASOCIACION_HTML_VERIFICADA":
                        registro = {**registro, "ultimo_documento_valido": documento}
                        break
            trabajos[clave] = {
                "rango": rango, "url": solicitada, "id": identificador,
                "proveedor": proveedor, "salida": [evidencia], "previo": previo,
                "registro": registro, "proxima": proxima,
            }

        def orden(trabajo):
            registro = trabajo["registro"]
            intento = fecha_guardada(registro.get("intentado_en"))
            cantidad = registro.get("cantidad_intentos")
            cantidad = cantidad if isinstance(cantidad, int) and cantidad > 0 else int(bool(intento))
            return bool(intento), cantidad, trabajo["rango"], intento or ahora

        intentos = 0
        for clave, trabajo in sorted(trabajos.items(), key=lambda item: orden(item[1])):
            registro = trabajo["registro"]
            ultimo = registro.get("ultimo_documento_valido")
            estado = registro.get("estado_documental")
            pospuesto = trabajo["proxima"]
            momento = datetime.now(timezone.utc)
            mismo_fragmento = (
                isinstance(ultimo, dict)
                and ultimo.get("mecanismo") == mecanismo
                and ultimo.get("asociacion_documental") == "ASOCIACION_HTML_VERIFICADA"
            )
            if mismo_fragmento and not pospuesto:
                estado = "DOCUMENTO_REUTILIZADO"
            elif bloqueos.get(trabajo["proveedor"], momento) > momento:
                estado = "PENDIENTE_PROVEEDOR"
            elif pospuesto and pospuesto > momento:
                estado = "PENDIENTE_REINTENTO"
            elif (registro.get("mecanismo") == mecanismo
                    and fecha_guardada(registro.get("intentado_en")) and not pospuesto):
                estado = estado or "INCIDENCIA_HISTORICA_DESCONOCIDA"
            elif intentos >= presupuesto:
                estado = "PENDIENTE_PRESUPUESTO"
            else:
                intentos += 1
                intento_id = uuid4().hex
                fecha = datetime.now(timezone.utc)
                lectura = _texto_publico_url(trabajo["url"], solo_metadatos=True)
                estado, proxima = clasificar(lectura, fecha)
                final = lectura.get("url_respuesta")
                identidad_respuesta, asociacion = None, "NO_EVALUADA"
                if estado == "FRAGMENTO_PUBLICO":
                    identidad_respuesta, asociacion = asociar(trabajo["url"], trabajo["id"], lectura)
                    if asociacion == "ASOCIACION_HTML_VERIFICADA":
                        og = lectura["open_graph_documental"]
                        ultimo = {
                            "titulo": (og.get("og:title") or [""])[0],
                            "descripcion": og["og:description"][0],
                            "url_solicitada": trabajo["url"], "url_final": final,
                            "procedencia": "HTML_PUBLICO_URL",
                            "identidad_tecnica_verificada": identidad_respuesta,
                            "asociacion_documental": asociacion,
                            "suficiencia_estructural": "FRAGMENTO",
                            "mecanismo": mecanismo,
                            "urls_identidad_html": lectura["urls_identidad_html"],
                        }
                    else:
                        estado = "DOCUMENTO_SIN_ASOCIACION_VERIFICADA"
                registro = {
                    "url_solicitada": trabajo["url"], "url_final": final,
                    "identidad_reconocida": trabajo["id"],
                    "identidad_tecnica_respuesta": identidad_respuesta,
                    "asociacion_documental": asociacion,
                    "mecanismo": mecanismo, "fuente": "HTML_PUBLICO_URL",
                    "intentado_en": fecha.isoformat(), "estado_documental": estado,
                    "intento_id": intento_id,
                    "verificacion_url": lectura,
                    "incidencia": None if estado == "FRAGMENTO_PUBLICO" else estado,
                    "ultimo_documento_valido": ultimo,
                    "proximo_intento": proxima.isoformat() if proxima else None,
                }
                if estado in {"HTTP_429", "HTTP_503"} and proxima:
                    bloqueos[trabajo["proveedor"]] = proxima
                try:
                    guardado = guardar("evidencias_documentales", clave, registro,
                                        antecedente_esperado=trabajo["previo"], conservar_conflicto=True)
                    registro = guardado["contenido"]
                except ConflictoActualizacionCache:
                    intento_concurrente = registro
                    registro = (leer("evidencias_documentales", clave) or {}).get("contenido") or {}
                    registro = {**registro, "intento_concurrente": intento_concurrente}
                    estado = "ANTECEDENTE_DOCUMENTAL_ACTUALIZADO"
            for evidencia in trabajo["salida"]:
                evidencia.update(registro, url=evidencia["url"], estado_documental=estado)
                ultimo = registro.get("ultimo_documento_valido")
                if isinstance(ultimo, dict) and ultimo.get("asociacion_documental") == "ASOCIACION_HTML_VERIFICADA":
                    evidencia["documento_evaluado"] = {
                        "url": evidencia["url"], "titulo": ultimo.get("titulo", ""),
                        "descripcion": ultimo.get("descripcion", ""),
                        "procedencias": [ultimo.get("procedencia") or "HTML_PUBLICO_URL"],
                        "estado": "PENDIENTE_EVALUACION",
                    }

        return {"consulta": consulta, "modo": "DOCUMENTAL", "presupuesto": presupuesto,
                "intentos": intentos, "evidencias": salida}

    def ejecutar(
        self,
        consulta: str,
        *,
        actualizar: bool = False,
        ruta: Path | None = None,
        incluir_youtube: bool = True,
        marco: dict | None = None,
        periodo: dict | None = None,
        auditoria_externa: Path | None = None,
        persistir_evidencias_externas: bool = False,
    ) -> dict:
        # El modo externo es optativo: las llamadas históricas permanecen iguales.
        externo = None
        unidades_externas = {}
        if auditoria_externa is not None:
            if ruta is None:
                raise ValueError("La auditoría externa requiere la ruta CSV explícita")
            documento = json.loads(Path(auditoria_externa).read_text(encoding="utf-8-sig"))
            if not isinstance(documento, dict) or documento.get("marco_confirmado") is not True:
                raise ValueError("Auditoría externa sin Marco confirmado")
            if documento.get("marco", {}).get("consulta") != consulta.strip():
                raise ValueError("La consulta no coincide con el Marco externo confirmado")
            unidades = documento.get("unidades")
            if not isinstance(unidades, list) or not isinstance(documento.get("incidencias"), list):
                raise ValueError("Auditoría externa incompleta")
            unidades_externas = {u["unidad_id"]: u for u in unidades}
            if len(unidades_externas) != len(unidades):
                raise ValueError("Identificadores de unidades externas duplicados")
            periodo_externo = documento["marco"]["periodo"]
            if periodo is not None and periodo != periodo_externo:
                raise ValueError("El período solicitado difiere del manifiesto externo")
            periodo = periodo_externo
            externo = documento
        filas = leer_inventario(
            consulta,
            ruta=ruta,
            periodo=periodo,
        )
        if externo is not None:
            ids_csv = [str(f.get("unidad_id") or "") for f in filas]
            if (len(ids_csv) != len(unidades_externas)
                    or len(set(ids_csv)) != len(ids_csv)
                    or set(ids_csv) != set(unidades_externas)):
                raise ValueError("CSV y auditoría externa no corresponden uno a uno")
            for fila in filas:
                unidad = unidades_externas[fila["unidad_id"]]
                if str(fila.get("url") or "") != (unidad.get("url_origen") if unidad.get("url_recuperable") else ""):
                    raise ValueError("URL del CSV no coincide con la auditoría externa")
                # No confiar en títulos, resúmenes o fechas importados como evidencia.
                if not unidad.get("texto_evaluable_importado"):
                    if any(str(fila.get(k) or "").strip() for k in ("titulo", "descripcion", "contenido")):
                        raise ValueError("CSV externo contiene texto no acreditado")
        # Revisar también las evidencias de auditoría: origen no equivale a rechazo.
        # Se conserva su procedencia y cada URL se procesa una sola vez.
        from app.services.web.extractor_metricas_sociales import identificar_perfil_instagram
        if ruta is None:

            archivo_inventario = ruta_inventario(
                consulta, periodo=periodo
            )
            archivo_auditoria = archivo_inventario.with_name(
                archivo_inventario.name.replace(
                    "inventario_", "no_admitidos_", 1
                )
            )

            if archivo_auditoria.is_file():
                with archivo_auditoria.open(encoding="utf-8-sig", newline="") as f:
                    auditadas = list(csv.DictReader(f))
                urls_presentes = {str(f.get("url") or "").rstrip("/").casefold() for f in filas}
                for auditada in auditadas:
                    url_auditada = str(auditada.get("url") or "")
                    parsed_auditada = urlparse(url_auditada)
                    es_publicacion_instagram = (
                        parsed_auditada.scheme == "https"
                        and parsed_auditada.hostname in {"instagram.com", "www.instagram.com"}
                        and re.fullmatch(r"/(?:p|reel)/[^/]+/?", parsed_auditada.path) is not None
                    )
                    if (url_auditada.startswith("https://")
                            and url_auditada.rstrip("/").casefold() not in urls_presentes):
                        filas.append({**auditada, "_origen_auditoria": True})
                        urls_presentes.add(url_auditada.rstrip("/").casefold())
        marco = marco if marco is not None else marco_desde_consulta(consulta)
        resultados = []
        por_plataforma = Counter()

        # Una adquisición por publicación técnica; sin límite artificial de URLs.
        respuestas_facebook: dict[str, dict] = {}
        # El inventario externo ya tiene pertinencia confirmada.
        # EMM se mantiene para el recorrido historico sin auditoria externa.
        if externo is not None:
            preevaluaciones = [None] * len(filas)
            indices_iniciales = set(range(len(filas)))
        else:
            preevaluaciones = [
                evaluar_marco_operativo(f, marco, consulta)
                for f in filas
            ]
            indices_iniciales = {
                i for i, e in enumerate(preevaluaciones)
                if decidir_admision(e)["admitido_preliminarmente"]
            }

        verificaciones_url = {}
        evaluaciones_finales = list(preevaluaciones)
        por_url = Counter()

        # Los videos de YouTube se consultan mediante el recuperador existente,
        # incluso cuando el resumen del CSV no permitió acreditar su pertinencia.
        youtube = None
        youtube_filas = [f for f in filas if plataforma_de_url(f.get("url") or "") == "YOUTUBE"]
        if incluir_youtube and youtube_filas:
            with tempfile.TemporaryDirectory(prefix="datos_flash_") as carpeta:
                ruta_filtrada = Path(carpeta) / "youtube_para_verificar.csv"
                with ruta_filtrada.open("w", encoding="utf-8-sig", newline="") as salida:
                    escritor = csv.DictWriter(salida, fieldnames=list(dict.fromkeys(k for f in youtube_filas for k in f)), extrasaction="ignore")
                    escritor.writeheader()
                    escritor.writerows(youtube_filas)
                youtube = self.recuperador_youtube(consulta, actualizar=actualizar, ruta=ruta_filtrada)

        for indice, fila in enumerate(filas):
            if not fila.get("url"):
                continue
            plataforma = plataforma_de_url(fila["url"])
            datos_verificacion = None
            if plataforma == "YOUTUBE" and youtube is not None:
                video_id = ExtractorYoutubePublico.identificar_video(fila["url"])
                registro = youtube.get("videos", {}).get(video_id, {}) if video_id else {}
                datos_verificacion = registro.get("metricas")
                verificaciones_url[indice] = {"estado": registro.get("estado", "NO_DISPONIBLE"),
                                               "procedencia": "YOUTUBE_API_O_CACHE"}
            elif plataforma == "FACEBOOK":
                # El descarte textual inicial no impide leer metadatos públicos.
                # No ejecutar recuperación de contadores hasta acreditar contexto.
                respuesta = _texto_publico_url(fila["url"])
                verificaciones_url[indice] = respuesta
                datos_verificacion = respuesta if respuesta.get("estado") == "TEXTO_PUBLICO" else None
            elif plataforma == "INSTAGRAM":
                # La publicación y el perfil se leen en su adaptador específico.
                # Evitar una segunda solicitud HTTP genérica a la misma URL.
                verificaciones_url[indice] = {
                    "estado": "LECTURA_POR_ADAPTADOR_INSTAGRAM",
                    "procedencia": "ADAPTADOR_INSTAGRAM_O_CACHE",
                }
            else:
                # Lectura pública de metadatos de URL; no confundirla con comentarios.
                respuesta = _texto_publico_url(fila["url"])
                verificaciones_url[indice] = respuesta
                datos_verificacion = respuesta if respuesta.get("estado") == "TEXTO_PUBLICO" else None
            por_url[verificaciones_url[indice]["estado"]] += 1
            # La recuperacion documental enriquece el inventario externo,
            # pero no vuelve a decidir su pertinencia.
            if datos_verificacion and externo is None:
                evaluacion = evaluar_marco_operativo(
                    _fila_ampliada(fila, datos_verificacion),
                    marco,
                    consulta,
                )
                evaluaciones_finales[indice] = evaluacion

        if externo is not None:
            # Todas las unidades del indice externo validado conservan
            # su pertinencia, incluso sin texto o metricas recuperables.
            indices_candidatos = set(range(len(filas)))
        else:
            indices_candidatos = {
                i for i, e in enumerate(evaluaciones_finales)
                if decidir_admision(e)["admitido_preliminarmente"]
            }

        for indice, fila in enumerate(filas):
            url = (fila.get("url") or "").strip()
            plataforma = plataforma_de_url(url)
            por_plataforma[plataforma] += 1
            evidencia = {
                "indice_inventario": indice, "url": url,
                "plataforma": plataforma,
                "titulo_inventario": fila.get("titulo") or "",
                "descripcion_inventario": fila.get("descripcion") or "",
                "consulta_origen": fila.get("consulta_origen") or "",
                "eje_origen": fila.get("eje_origen") or "",
                "pregunta_origen": fila.get("pregunta_origen") or "",
                "fuente_hallazgo": fila.get("fuente_hallazgo") or "",
                "metodo_descubrimiento": fila.get("metodo_descubrimiento") or "",

                "publicado_en": fila.get("publicado_en") or "",
                "fuente_fecha_publicacion": (
                    fila.get("fuente_fecha_publicacion") or ""
                ),
                "estado_temporal": (
                    fila.get("estado_temporal") or ""
                ),

                "identidad": "NO_VERIFICADA",
                "origen_auditoria": bool(fila.get("_origen_auditoria")),
                "faceta": "NO_DETERMINADA",
                "pertinencia": "PENDIENTE_VERIFICACION",
                "atribucion": "NO_AUTORIZADA",
                "datos": None,
            }
            if externo is not None:
                unidad = unidades_externas[fila["unidad_id"]]
                evidencia["unidad_id"] = fila["unidad_id"]
                evidencia["id_registro_externo"] = unidad.get("id_externo")
                evidencia["importacion_externa"] = {
                    "inventario_id": externo["inventario_id"],
                    "numero_fila": unidad.get("numero_fila"),
                    "url_origen": unidad.get("url_origen"),
                    "url_recuperable": unidad.get("url_recuperable"),
                    "estado": unidad.get("estado"),
                    "original": unidad.get("original"),
                    "procedencia": unidad.get("procedencia"),
                }
                evidencia["fecha_importada_no_verificada"] = fila.get("publicado_en") or ""
                # Nunca usar la fecha de Meta AI como fecha documental acreditada.
                evidencia["publicado_en"] = ""
                evidencia["fuente_fecha_publicacion"] = ""
                evidencia["estado_temporal"] = "FECHA_NO_ACREDITADA"
            if indice in verificaciones_url:
                evidencia["verificacion_url"] = verificaciones_url[indice]
                verificacion_fecha = verificaciones_url[indice]
                if (verificacion_fecha.get("estado") == "TEXTO_PUBLICO"
                        and verificacion_fecha.get("publicado_en")):
                    fecha_doc = verificacion_fecha["publicado_en"]
                    evidencia["fecha_documental_recuperada"] = fecha_doc
                    evidencia["procedencia_fecha_documental"] = verificacion_fecha.get("fuente_fecha_publicacion")
                    # La fecha documental prevalece sobre la importada no verificada.
                    if not evidencia["publicado_en"]:
                        evidencia["publicado_en"] = fecha_doc
                        evidencia["fuente_fecha_publicacion"] = verificacion_fecha.get("fuente_fecha_publicacion")
                        if periodo is not None:
                            desde, hasta = str(periodo["desde"]), str(periodo["hasta"])
                            evidencia["estado_temporal"] = (
                                "DENTRO_PERIODO" if desde <= fecha_doc <= hasta
                                else "FUERA_PERIODO"
                            )
            if not url:
                evidencia["estado_recuperacion"] = "SIN_URL"
            elif plataforma == "YOUTUBE" and youtube is not None:
                # Recuperación técnica independiente de admisión al Informe Flash.
                video_id = ExtractorYoutubePublico.identificar_video(url)
                if video_id:
                    registro = youtube["videos"].get(video_id, {})
                    evidencia["estado_recuperacion"] = registro.get("estado", "PENDIENTE")
                    evidencia["datos"] = registro.get("metricas")
                    evidencia["guardado_en"] = registro.get("guardado_en")
                    evidencia["identificador_tecnico"] = video_id
                    evidencia["procedencia_recuperacion"] = "YOUTUBE_API_O_CACHE"
                else:
                    evidencia["estado_recuperacion"] = "NO_ES_VIDEO_IDENTIFICABLE"
            elif plataforma == "INSTAGRAM" and identificar_perfil_instagram(url):
                # Perfil: recuperar datos aun cuando EMM lo haya dejado en auditoría.
                respuesta = recuperar_perfil_instagram_publico(fila, actualizar=actualizar)
                evidencia["estado_recuperacion"] = respuesta["estado"]
                evidencia["datos"] = respuesta.get("datos")
                evidencia["procedencia_recuperacion"] = respuesta.get("procedencia")
                evidencia["guardado_en"] = respuesta.get("guardado_en")
                evidencia["estado_identidad_perfil"] = "PENDIENTE_VERIFICACION"
                if respuesta.get("error_tipo"):
                    evidencia["error_tipo"] = respuesta["error_tipo"]

            elif plataforma == "FACEBOOK":
                # La identidad técnica une /reel/, /watch/ y /videos/.
                # Si no hay ID, la URL conserva su propio diagnóstico.
                facebook_id = ExtractorFacebookPublico.identificar_publicacion(url)
                clave_facebook = facebook_id or url
                evidencia["identificador_tecnico"] = facebook_id

                if indice not in indices_candidatos and externo is None:
                    evidencia["estado_recuperacion"] = "NO_CONSULTADA_NO_CANDIDATA"
                elif "FACEBOOK" not in self.adaptadores:
                    evidencia["estado_recuperacion"] = "ADAPTADOR_PENDIENTE"
                else:
                    reutilizada = clave_facebook in respuestas_facebook
                    if reutilizada:
                        respuesta = respuestas_facebook[clave_facebook]
                    else:
                        try:
                            respuesta = self.adaptadores["FACEBOOK"](
                                dict(fila), actualizar=actualizar
                            )
                            if not isinstance(respuesta, dict) or not respuesta.get("estado"):
                                raise ValueError("Adaptador Facebook sin estado verificable")
                        except (ValueError, OSError, RuntimeError) as exc:
                            respuesta = {
                                "estado": "PENDIENTE_ERROR_TECNICO",
                                "datos": None,
                                "error_tipo": type(exc).__name__,
                            }
                        respuestas_facebook[clave_facebook] = respuesta

                    evidencia["estado_recuperacion"] = respuesta["estado"]
                    evidencia["datos"] = respuesta.get("datos")
                    evidencia["procedencia_recuperacion"] = respuesta.get("procedencia")
                    evidencia["guardado_en"] = respuesta.get("guardado_en")
                    evidencia["adquisicion_reutilizada"] = reutilizada
                    if respuesta.get("error_tipo"):
                        evidencia["error_tipo"] = respuesta["error_tipo"]

                # Las métricas técnicas no certifican autoría ni pertenencia.
                evidencia["identidad"] = "NO_VERIFICADA"
                evidencia["atribucion"] = "NO_AUTORIZADA"

            elif indice not in indices_candidatos and plataforma != "INSTAGRAM" and externo is None:
                evidencia["estado_recuperacion"] = "NO_CONSULTADA_NO_CANDIDATA"
            elif indice in verificaciones_url and verificaciones_url[indice].get("estado") == "TEXTO_PUBLICO" and plataforma not in self.adaptadores:
                evidencia["estado_recuperacion"] = "METADATOS_PUBLICOS_URL"
                evidencia["datos"] = {k: verificaciones_url[indice][k] for k in ("titulo", "descripcion") if verificaciones_url[indice].get(k)}
                evidencia["procedencia_recuperacion"] = "HTML_PUBLICO_URL"
            elif plataforma in self.adaptadores:
                try:
                    respuesta = self.adaptadores[plataforma](dict(fila), actualizar=actualizar)
                    if not isinstance(respuesta, dict) or not respuesta.get("estado"):
                        raise ValueError("Adaptador sin estado verificable")
                    evidencia["estado_recuperacion"] = respuesta["estado"]
                    evidencia["datos"] = respuesta.get("datos")
                    if plataforma == "INSTAGRAM":
                        # from app.services.web.extractor_metricas_sociales import ExtractorMetricasSociales
                        evidencia["identificador_tecnico"] = ExtractorMetricasSociales.identificar_publicacion(url)
                    evidencia["procedencia_recuperacion"] = respuesta.get("procedencia")
                    evidencia["guardado_en"] = respuesta.get("guardado_en")
                    if plataforma == "INSTAGRAM":
                        datos_instagram = respuesta.get("datos")
                        if isinstance(datos_instagram, dict):
                            evidencia["verificacion_url"] = {
                                "estado": "METADATOS_ADAPTADOR_INSTAGRAM",
                                "procedencia": respuesta.get("procedencia"),
                                "descripcion": datos_instagram.get("descripcion"),
                                "publicado_en": datos_instagram.get("publicado_en"),
                                "campos_heredados": datos_instagram.get("campos_heredados") or {},
                            }
                    if respuesta.get("error_tipo"):
                        evidencia["error_tipo"] = respuesta["error_tipo"]
                except (ValueError, OSError, RuntimeError) as exc:
                    evidencia["estado_recuperacion"] = "PENDIENTE_ERROR_TECNICO"
                    evidencia["error_tipo"] = type(exc).__name__
            else:
                evidencia["estado_recuperacion"] = "ADAPTADOR_PENDIENTE"

            # Conservar y contrastar contadores HTML de la misma URL, sin
            # sustituir valores DOM ni históricos antes de acreditar identidad.
            if externo is not None and plataforma == "FACEBOOK":
                conciliar_facebook(evidencia)
                persistir_lecturas_html_facebook(evidencia)

            # Construir una sola versión documental para cribado y EMM.
            # El CSV externo ya impide usar resúmenes no verificados como texto literal.
            fila_evaluable = dict(fila)
            verificacion = evidencia.get("verificacion_url")
            if (isinstance(verificacion, dict)
                    and verificacion.get("estado") == "TEXTO_PUBLICO"):
                fila_evaluable = _fila_ampliada(fila_evaluable, verificacion)

            datos = evidencia.get("datos")
            if isinstance(datos, dict):
                fila_evaluable = _fila_ampliada(fila_evaluable, datos)

            evidencia["evaluacion_contextual"] = evaluar_contexto_inventario(
                consulta, fila_evaluable
            )

            # El cribado es un diagnóstico de texto, nunca una certificación.
            contexto = evidencia["evaluacion_contextual"]
            evidencia["relacion_evaluada"] = (
                "CANDIDATA_NO_VERIFICADA" if contexto["estado"] == "COINCIDENCIA_NOMINAL"
                else "REVISAR_COINCIDENCIA_PARCIAL" if contexto["estado"] == "COINCIDENCIA_PARCIAL"
                else "SIN_RESPALDO_NOMINAL" if contexto["estado"] == "SIN_COINCIDENCIA_NOMINAL"
                else "SIN_TEXTO_EVALUABLE"
            )
            evidencia["fundamento_relacion"] = contexto["fundamento"]
            # El documento evaluado permanece disponible incluso sin admisión EMM.
            # No es sinónimo de acreditación ni de identidad verificada.
            procedencias_documentales = []
            if any(str(fila.get(c) or "").strip() for c in ("titulo", "descripcion", "contenido")):
                procedencias_documentales.append(
                    "CSV_EXTERNO_LITERAL_VERIFICADO" if externo is not None
                    else "INVENTARIO_DESCUBRIMIENTO"
                )
            if (isinstance(verificacion, dict)
                    and verificacion.get("estado") == "TEXTO_PUBLICO"):
                procedencias_documentales.append("HTML_PUBLICO_URL")
            if isinstance(datos, dict) and any(
                str(datos.get(c) or "").strip() for c in ("titulo", "descripcion", "contenido")
            ):
                procedencias_documentales.append(
                    evidencia.get("procedencia_recuperacion") or "ADAPTADOR_PUBLICO"
                )
            evidencia["documento_evaluado"] = {
                "url": url,
                "titulo": fila_evaluable.get("titulo") or "",
                "descripcion": fila_evaluable.get("descripcion") or "",
                "contenido": fila_evaluable.get("contenido") or "",
                "procedencias": list(dict.fromkeys(procedencias_documentales)),
                "estado": "CON_TEXTO" if any(
                    str(fila_evaluable.get(c) or "").strip()
                    for c in ("titulo", "descripcion", "contenido")
                ) else "SIN_TEXTO_DOCUMENTAL",
            }

            evaluacion_marco = evaluar_marco_operativo(
                fila_evaluable,
                marco,
                consulta,
            )
            evidencia["verificacion_marco"] = evaluacion_marco
            if evaluacion_marco.get("estado") == "ADMITIDO_CONTEXTUAL":
                # Conservar el documento efectivamente evaluado y su procedencia.
                # Nunca usar métricas, autor o consulta de descubrimiento como prueba.
                evidencia["documento_acreditacion"] = {
                    "url": url,
                    "titulo": fila_evaluable.get("titulo") or "",
                    "descripcion": fila_evaluable.get("descripcion") or "",
                    "contenido": fila_evaluable.get("contenido") or "",
                    "procedencia": (
                        "HTML_PUBLICO_URL" if isinstance(verificacion, dict)
                        and verificacion.get("estado") == "TEXTO_PUBLICO"
                        else evidencia.get("procedencia_recuperacion") or "INVENTARIO_DESCUBRIMIENTO"
                    ),
                }
            evidencia["admision_informe_flash"] = decidir_admision(evaluacion_marco)
            if externo is not None:
                # La pertinencia del indice externo ya fue confirmada.
                # EMM conserva su resultado como diagnostico documental,
                # pero no puede revocar la inclusion de esta unidad.
                evidencia["pertinencia_indice_externo"] = "CONFIRMADA"
                evidencia["admision_informe_flash"] = {
                    **evidencia["admision_informe_flash"],
                    "admitido_preliminarmente": True,
                    "fundamento": "PERTINENCIA_CONFIRMADA_INDICE_EXTERNO",
                }            
            if externo is not None:
                # La ausencia de fecha acreditada no habilita el Flash temporal.
                if not evidencia.get("fecha_documental_recuperada"):
                    datos_fecha = evidencia.get("datos") or {}
                    fecha_api = datos_fecha.get("publicado_en") if isinstance(datos_fecha, dict) else None
                    if isinstance(fecha_api, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha_api[:10]):
                        evidencia["publicado_en"] = fecha_api[:10]
                        evidencia["fuente_fecha_publicacion"] = evidencia.get("procedencia_recuperacion") or "ADAPTADOR_PUBLICO"
                        evidencia["estado_temporal"] = ("DENTRO_PERIODO" if periodo["desde"] <= fecha_api[:10] <= periodo["hasta"] else "FUERA_PERIODO")
                if persistir_evidencias_externas:
                    from app.services.cache_adquisicion_digital import guardar_evidencia_documental
                    guardar_evidencia_documental(evidencia["unidad_id"], {
                        "inventario_id": externo["inventario_id"],
                        "unidad_id": evidencia["unidad_id"],
                        "importacion_original": evidencia["importacion_externa"],
                        "recuperacion": {k: evidencia.get(k) for k in ("estado_recuperacion", "verificacion_url", "datos", "procedencia_recuperacion", "fecha_documental_recuperada", "publicado_en", "estado_temporal")},
                        "evaluacion_emm": evaluacion_marco,
                        "documento_evaluado": evidencia.get("documento_evaluado"),
                        "documento_acreditacion": evidencia.get("documento_acreditacion"),
                    })
            resultados.append(evidencia)

        # Vinculación técnica sin certificar identidad ni atribuir métricas.
        from app.services.web.vinculacion_evidencias import (
            vincular_cuentas_publicaciones,
        )

        perfiles_vinculables = [
            {"url_perfil": e["url"]}
            for e in resultados
            if e["plataforma"] == "INSTAGRAM"
            and e.get("estado_identidad_perfil")
        ]

        publicaciones_vinculables = []

        for e in resultados:
            datos = e.get("datos")

            if e["plataforma"] != "INSTAGRAM":
                continue

            if not isinstance(datos, dict):
                continue

            autor_identificador = datos.get("autor_identificador")
            autor_plataforma = datos.get("autor_plataforma")
            autor_procedencia = datos.get("autor_procedencia")

            # Compatibilidad con registros históricos Open Graph.
            # No modifica la evidencia ni certifica identidad.
            if (
                not autor_identificador
                and not autor_procedencia
                and str(datos.get("fuente") or "").upper() == "OPEN_GRAPH"
                and str(datos.get("plataforma") or "").upper() == "INSTAGRAM"
            ):

                autor_historico = str(datos.get("autor") or "").strip()

                if re.fullmatch(r"[A-Za-z0-9._]{1,30}", autor_historico):
                    autor_identificador = autor_historico
                    autor_plataforma = "INSTAGRAM"
                    autor_procedencia = "METADATOS_AUTOR_PUBLICACION"

            publicaciones_vinculables.append({
                "url": e["url"],
                "autor_identificador": autor_identificador,
                "autor_plataforma": autor_plataforma,
                "autor_procedencia": autor_procedencia,
            })


        # Completar perfiles vinculables desde autoría técnica
        # de publicaciones, no desde menciones ni consultas.
        # No acredita identidad ni pertinencia al Marco.
        perfiles_conocidos = {
            str(p.get("url_perfil") or "").rstrip("/").casefold()
            for p in perfiles_vinculables
        }

        for publicacion in publicaciones_vinculables:
            if (
                publicacion.get("autor_plataforma") != "INSTAGRAM"
                or publicacion.get("autor_procedencia") not in {
                    "API_PLATAFORMA",
                    "METADATOS_AUTOR_PUBLICACION",
                    "DOM_AUTOR_PUBLICACION",
                }
            ):
                continue

            identificador = str(
                publicacion.get("autor_identificador") or ""
            ).removeprefix("@").casefold()

            if not re.fullmatch(r"[a-z0-9._]{1,30}", identificador):
                continue

            url_perfil = f"https://www.instagram.com/{identificador}/"
            clave = url_perfil.rstrip("/").casefold()

            if clave not in perfiles_conocidos:
                perfiles_vinculables.append({
                    "url_perfil": url_perfil,
                })
                perfiles_conocidos.add(clave)

        vinculos_tecnicos = vincular_cuentas_publicaciones(
            perfiles_vinculables,
            publicaciones_vinculables,
        )


        # Diagnóstico EMM acumulativo: NO cambia admisión de publicaciones,
        # identidad verificada, métricas ni CSV.
        from app.services.web.verificacion_marco_busqueda import evaluar_cuenta_acumulativa

        acreditaciones_cuentas = []
        publicaciones_contextuales = []
        for evidencia in resultados:
            if evidencia.get("plataforma") != "INSTAGRAM" or evidencia.get("estado_identidad_perfil"):
                continue

            datos = (
                evidencia.get("datos")
                if isinstance(evidencia.get("datos"), dict)
                else {}
            )

            ampliada = {
                "titulo": evidencia.get("titulo_inventario") or "",
                "descripcion": evidencia.get("descripcion_inventario") or "",
                "contenido": "",
            }

            # Reutilizar la misma evidencia documental que se evaluó
            # individualmente, sin introducir datos de otra publicación.
            verificacion = evidencia.get("verificacion_url")
            if (
                isinstance(verificacion, dict)
                and verificacion.get("estado") == "TEXTO_PUBLICO"
            ):
                ampliada = _fila_ampliada(ampliada, verificacion)

            ampliada = _fila_ampliada(ampliada, datos)

            publicaciones_contextuales.append({
                "url": evidencia.get("url"),
                "titulo": ampliada.get("titulo") or "",
                "descripcion": " ".join(filter(None, (
                    ampliada.get("descripcion"),
                    ampliada.get("contenido"),
                ))),
            })


        # Evaluar todos los perfiles técnicamente vinculables,
        # incluidos los derivados de autoría de publicaciones.
        # La autoría técnica no acredita identidad ni admisión.
        evidencias_perfil = {
            str(e.get("url") or "").rstrip("/").casefold(): e
            for e in resultados
            if e.get("plataforma") == "INSTAGRAM"
            and e.get("estado_identidad_perfil")
        }

        perfiles_evaluados = set()

        for perfil_vinculable in perfiles_vinculables:
            url_perfil = str(
                perfil_vinculable.get("url_perfil") or ""
            ).strip()

            clave = url_perfil.rstrip("/").casefold()

            if not clave or clave in perfiles_evaluados:
                continue

            perfiles_evaluados.add(clave)

            evidencia_perfil = evidencias_perfil.get(clave)

            datos_perfil = (
                evidencia_perfil.get("datos")
                if evidencia_perfil is not None
                and isinstance(evidencia_perfil.get("datos"), dict)
                else {}
            )

            perfil = {
                "url_perfil": url_perfil,
                "nombre": datos_perfil.get("nombre") or "",
                "biografia": datos_perfil.get("biografia") or "",
            }

            diagnostico = evaluar_cuenta_acumulativa(
                perfil,
                publicaciones_contextuales,
                vinculos_tecnicos,
                marco,
            )

            # Conservar el diagnóstico en la evidencia original
            # cuando el perfil estaba presente en el inventario.
            if evidencia_perfil is not None:
                evidencia_perfil[
                    "acreditacion_contextual_cuenta"
                ] = diagnostico

            # Trazabilidad consultable por URL, sin modificar admisión ni métricas.
            diagnostico["url_perfil"] = url_perfil
            diagnostico["procedencia_evaluacion"] = "EMM_CUENTA_ACUMULATIVA"
            acreditaciones_cuentas.append(diagnostico)


        estados = Counter(
            r["estado_recuperacion"]
            for r in resultados
        )

        contextos = Counter(
            r["evaluacion_contextual"]["estado"]
            for r in resultados
        )

        # Inventario íntegro para auditoría; el Flash solo recibe admisiones contextuales.
        candidatas_flash = [
            e for e in resultados
            if e.get("admision_informe_flash", {}).get(
                "admitido_preliminarmente"
            )
            and (
                periodo is None
                or e.get("estado_temporal") == "DENTRO_PERIODO"
            )
        ]
        # El inventario conserva todas las URLs; el Flash cuenta cada publicación
        # Facebook una sola vez, incluso cuando hay rutas equivalentes.
        claves_flash_facebook = set()
        candidatas_unicas = []
        for evidencia in candidatas_flash:
            identidad = evidencia.get("identificador_tecnico") if evidencia["plataforma"] == "FACEBOOK" else None
            if identidad and identidad in claves_flash_facebook:
                evidencia["duplicado_tecnico_flash"] = True
                continue
            if identidad:
                claves_flash_facebook.add(identidad)
            candidatas_unicas.append(evidencia)
        candidatas_flash = candidatas_unicas
        excluidas_flash = [
            e for e in resultados
            if e not in candidatas_flash and not e.get("duplicado_tecnico_flash")
        ]
        for evidencia in candidatas_flash:
            datos = evidencia.get("datos") if isinstance(evidencia.get("datos"), dict) else {}
            evidencia["metricas_disponibles"] = {
                k: datos[k] for k in ("visualizaciones", "me_gusta", "comentarios", "compartidos", "reproducciones")
                if isinstance(datos.get(k), (int, float)) and not isinstance(datos[k], bool)
            }
            intervenciones = datos.get("interacciones_recuperadas")
            evidencia["interacciones_recuperadas"] = intervenciones if isinstance(intervenciones, list) else []
            evidencia["comentarios_informados"] = datos.get("comentarios")
            evidencia["comentarios_texto_recuperado"] = len(evidencia["interacciones_recuperadas"])
            evidencia["estado_flash"] = (
                "CANDIDATA_CON_DATOS_TECNICOS_NO_CERTIFICADA" if datos
                else "CANDIDATA_PENDIENTE_RECUPERACION"
            )
        for evidencia in resultados:
            if evidencia.get("duplicado_tecnico_flash"):
                evidencia["estado_flash"] = "DUPLICADO_TECNICO"
        for evidencia in excluidas_flash:
            evidencia["estado_flash"] = "NO_ADMITIDA"

        # Vista de inventario del Flash: no depende de la admisión EMM.
        # No deduplicar unidades externas: el índice conserva cada registro.
        # La vista contextual acreditada permanece independiente.
        evidencias_indice_flash = []
        for evidencia in resultados:
            evidencia["incluida_en_indice_flash"] = True
            # Exponer comentarios públicos ya recuperados en TODAS las fichas
            # del índice, sin alterar adquisición, métricas ni admisión EMM.
            datos_ficha = evidencia.get("datos")
            if isinstance(datos_ficha, dict):
                # Exponer comentarios documentales de Instagram en el índice Flash.
                # La cantidad recuperada no reemplaza el total de la plataforma.
                if evidencia.get("plataforma") == "INSTAGRAM":
                    comentarios_instagram = datos_ficha.get(
                        "interacciones_recuperadas"
                    )

                    if not isinstance(comentarios_instagram, list):
                        comentarios_instagram = []

                    if isinstance(comentarios_instagram, list):
                        evidencia["interacciones_recuperadas"] = [
                            dict(comentario)
                            for comentario in comentarios_instagram
                            if isinstance(comentario, dict)
                            and comentario.get("identificador")
                            and str(comentario.get("texto") or "").strip()
                        ]

                        evidencia["comentarios_texto_recuperado"] = len(
                            evidencia["interacciones_recuperadas"]
                        )

                    evidencia["comentarios_informados"] = datos_ficha.get(
                        "comentarios"
                    )

                    evidencia["cobertura_documental"] = datos_ficha.get(
                        "cobertura_documental"
                    )                
                conversacion = datos_ficha.get("conversacion_publica")
                if evidencia.get("plataforma") == "FACEBOOK" and isinstance(conversacion, dict):
                    comentarios_publicos = conversacion.get("comentarios")
                    if isinstance(comentarios_publicos, list):
                        textos = [
                            dict(c) for c in comentarios_publicos
                            if isinstance(c, dict) and str(c.get("texto") or "").strip()
                        ]
                        evidencia["conversacion_publica"] = {
                            **conversacion,
                            "comentarios": textos,
                            "url_publicacion": evidencia.get("url"),
                            "identificador_tecnico": evidencia.get("identificador_tecnico"),
                        }
                        # Mantener interacciones históricas cuando ya existan.
                        anteriores = evidencia.get("interacciones_recuperadas")
                        if not isinstance(anteriores, list) or not anteriores:
                            anteriores = datos_ficha.get("interacciones_recuperadas")
                        evidencia["interacciones_recuperadas"] = (
                            anteriores if isinstance(anteriores, list) and anteriores else textos
                        )
                        evidencia["comentarios_texto_recuperado"] = len(textos)
                        evidencia["comentarios_informados"] = datos_ficha.get("comentarios")
            # Separar pertinencia del indice y acreditacion documental.
            # La admision preliminar no equivale a acreditacion EMM.
            if evidencia.get("pertinencia_indice_externo") == "CONFIRMADA":
                evidencia["estado_acreditacion_flash"] = (
                    "ACREDITADO_CONTEXTUAL"
                    if evidencia.get("verificacion_marco", {}).get("estado")
                    == "ADMITIDO_CONTEXTUAL"
                    else "PERTINENCIA_INDICE_CONFIRMADA"
                )
            else:
                evidencia["estado_acreditacion_flash"] = (
                    "ACREDITADO_CONTEXTUAL"
                    if evidencia.get("admision_informe_flash", {}).get(
                        "admitido_preliminarmente"
                    )
                    else "NO_ACREDITADO_O_PENDIENTE"
                )
            evidencia["fuentes_evidencia_flash"] = [
                {"tipo": "INDICE", "procedencia": evidencia.get("fuente_hallazgo") or "INVENTARIO",
                 "url": evidencia.get("url") or None, "verificado": False}
            ]
            if isinstance(evidencia.get("verificacion_url"), dict):
                v = evidencia["verificacion_url"]
                evidencia["fuentes_evidencia_flash"].append({
                    "tipo": "RECUPERACION_URL", "procedencia": v.get("procedencia") or v.get("estado"),
                    "url": evidencia.get("url") or None, "verificado": v.get("estado") == "TEXTO_PUBLICO",
                })
            if isinstance(evidencia.get("datos"), dict) and evidencia["datos"]:
                evidencia["fuentes_evidencia_flash"].append({
                    "tipo": "RECUPERACION_PLATAFORMA", "procedencia": evidencia.get("procedencia_recuperacion"),
                    "url": evidencia.get("url") or None,
                    "verificado": bool(evidencia["datos"].get("identidad_verificada")),
                })
            evidencias_indice_flash.append(evidencia)

        return {
            "contrato": "COORDINADOR_DIGITAL_UNICO_V1",
            "inventario_externo": ({"inventario_id": externo["inventario_id"],
                "unidades": len(unidades_externas), "incidencias": externo["incidencias"],
                "archivos": externo.get("archivos"),
                "persistencia_documental": persistir_evidencias_externas} if externo else None),
            "consulta": consulta.strip(),
            "periodo": periodo,
            "inventario_total": len(filas),
            "marco_operativo": {"origen": marco.get("origen", "EXPLICITO"), "version": marco.get("version"), "entidades": marco.get("entidades", []), "contextos": marco.get("contextos", []), "territorios": marco.get("territorios", []), "identidad": marco.get("identidad"), "facetas": marco.get("facetas")},
            "por_plataforma": dict(por_plataforma),
            "por_estado": dict(estados),
            "por_contexto": dict(contextos),
            "perfiles_instagram": [e for e in resultados if e["plataforma"] == "INSTAGRAM" and e.get("estado_identidad_perfil")],
            "identidades_verificadas": 0,
            "metricas_atribuibles": False,
            "youtube": {"cobertura": youtube["cobertura"],
                        "videos_unicos": youtube["videos_unicos"],
                        "enlaces_no_video": len(youtube["enlaces_no_video"]),
                        "error_tecnico": youtube["error_tecnico"]} if youtube else None,
            "evidencias": resultados,
            "evidencias_indice_flash": evidencias_indice_flash,
            "conteo_indice_flash": len(evidencias_indice_flash),
            "vinculos_tecnicos": vinculos_tecnicos,
            "acreditaciones_contextuales_cuentas": acreditaciones_cuentas,
            "evidencias_informe_flash": candidatas_flash ,
            "evidencias_no_admitidas_flash": excluidas_flash ,
            "conteo_informe_flash": len(candidatas_flash) ,
            "admision_csv_inicial": len(indices_iniciales),
            "admisiones_adicionales_por_url": sum(
                e["admision_informe_flash"]["admitido_preliminarmente"]
                and e["indice_inventario"] not in indices_iniciales
                for e in resultados
            ),
            "cobertura_acreditacion_documental": {
                "urls_verificadas": len(verificaciones_url),
                "fechas_documentales_recuperadas": sum(bool(e.get("fecha_documental_recuperada")) for e in resultados),
                "admitidas_sin_fecha": sum(
                    e["admision_informe_flash"]["admitido_preliminarmente"] and not e.get("publicado_en")
                    for e in resultados
                ),
                "no_consultadas_para_metricas": sum(
                    e.get("estado_recuperacion") == "NO_CONSULTADA_NO_CANDIDATA" for e in resultados
                ),
            },
            "verificaciones_url_por_estado": dict(por_url),
            "conteo_no_admitidas_flash": len(excluidas_flash) ,
            "auditoria_promovida_flash": sum(
                e["origen_auditoria"] and e in candidatas_flash
                for e in resultados
            ),
            "auditoria_con_contexto_posterior": sum(
                e["origen_auditoria"] and e["admision_informe_flash"]["admitido_preliminarmente"]
                for e in resultados
            ),
            "informe_flash": {
                "estado": (
                    "INDICE_EXTERNO_PERTINENCIA_CONFIRMADA"
                    if externo is not None
                    else "CANDIDATAS_CONTEXTUALES_PENDIENTES_CERTIFICACION"
                ),
                "total_inventario": len(filas),
                "total_candidatas": len(candidatas_flash),
                "total_no_admitidas": len(excluidas_flash) ,
                "publicaciones_con_metricas": sum(bool(e.get("metricas_disponibles")) for e in candidatas_flash),
                "candidatas_con_datos": sum(isinstance(e.get("datos"), dict) and bool(e["datos"]) for e in candidatas_flash),
                "candidatas_pendientes": sum(not isinstance(e.get("datos"), dict) or not e["datos"] for e in candidatas_flash),
                "evidencias": candidatas_flash,
                "metricas_atribuibles": False,
                "nota": "Contadores técnicos por evidencia; no se suman como impacto atribuible sin identidad acreditada."
            },
            "advertencia": (
                "El Flash recibe candidatas contextuales con métricas técnicas disponibles, no identidad certificada. "
                "Los comentarios informados no equivalen a textos recuperados. No se modificaron cortes."
            ),
        }


def coordinar_inventario_digital(consulta: str, *, actualizar: bool = False,
                                 ruta: Path | None = None,
                                 adaptadores: Mapping[str, Callable] | None = None,
                                 marco: dict | None = None,
                                 periodo: dict | None = None,
                                 auditoria_externa: Path | None = None,
                                 persistir_evidencias_externas: bool = False) -> dict:
    """Punto de entrada único para coordinación histórica o dirigida."""
    return CoordinadorRecuperacionDigital(adaptadores=adaptadores).ejecutar(
        consulta, actualizar=actualizar, ruta=ruta, marco=marco,
        periodo=periodo, auditoria_externa=auditoria_externa,
        persistir_evidencias_externas=persistir_evidencias_externas,
    )
