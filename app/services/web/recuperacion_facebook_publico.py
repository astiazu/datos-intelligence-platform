# app\services\web\recuperacion_facebook_publico.py

"""Recuperación Facebook pública compartida por API y coordinador."""

import re
from datetime import datetime, timezone

from app.adquisicion_social.buscador_facebook import leer_publicacion
from app.services.cache_adquisicion_digital import leer, guardar
from app.services.web.extractor_facebook_publico import ExtractorFacebookPublico


class ErrorRecuperacionFacebook(ValueError):
    pass


def _numero_candidato(datos_dom: dict, nombre: str):
    candidato = (
        (datos_dom.get("metricas_candidatas") or {}).get(nombre) or {}
    )
    literal = str(candidato.get("valor_literal") or "").strip()
    literal = literal.lower().replace("\u00a0", " ")

    match = re.fullmatch(
        r"(\d[\d.,]*)\s*(mil|millones|k|m)?",
        literal,
    )
    if not match:
        return None, False

    cifra, unidad = match.groups()
    if unidad:
        valor = (
            float(cifra.replace(".", "").replace(",", "."))
            if "," in cifra
            else float(cifra)
        )
        factor = 1_000_000 if unidad in ("millones", "m") else 1_000
        return round(valor * factor), True

    return int(cifra.replace(".", "").replace(",", "")), False


def recuperar_facebook_publico(
    fila: dict,
    *,
    actualizar: bool = False,
) -> dict:
    url = str(fila.get("url") or "").strip()
    facebook_id = ExtractorFacebookPublico.identificar_publicacion(url)

    if not facebook_id:
        return {
            "estado": "URL_NO_ADMITIDA_PARA_METRICAS",
            "datos": None,
            "procedencia": "VALIDACION_URL",
        }

    clave_cache = f"facebook-dom-b6236-v1|{facebook_id}"
    previo = leer("metricas", clave_cache)

    if previo and not actualizar:
        return {
            "estado": "GUARDADOS",
            "datos": previo.get("contenido"),
            "guardado_en": previo.get("guardado_en"),
            "procedencia": "CACHE_METRICAS",
        }

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                context = browser.new_context(
                    locale="es-AR",
                    viewport={"width": 1360, "height": 900},
                )
                try:
                    page = context.new_page()
                    datos_dom = leer_publicacion(
                        page,
                        url,
                        scrolls=2,
                        respuestas=0,
                        ampliar=False,
                    )
                    url_final = page.url
                finally:
                    context.close()
            finally:
                browser.close()

        if datos_dom.get("estado") != "LECTURA_PARCIAL_DOM":
            raise ErrorRecuperacionFacebook("LECTURA_DOM_NO_DISPONIBLE")

        if ExtractorFacebookPublico.identificar_publicacion(url_final) != facebook_id:
            raise ErrorRecuperacionFacebook("IDENTIDAD_PUBLICACION_NO_COINCIDE")

        # if not datos_dom.get("publicacion_contenedor_detectado"):
        #     raise ErrorRecuperacionFacebook("CONTENEDOR_PUBLICACION_NO_DETECTADO")

        reacciones, aprox_reacciones = _numero_candidato(
            datos_dom, "reacciones"
        )
        comentarios, aprox_comentarios = _numero_candidato(
            datos_dom, "comentarios"
        )
        compartidos, aprox_compartidos = _numero_candidato(
            datos_dom, "compartidos"
        )
        visualizaciones, aprox_visualizaciones = _numero_candidato(
            datos_dom, "visualizaciones"
        )
        # Admitir una lectura de vistas en /watch/ o /videos/
        # sin exigir el contenedor article utilizado por los Reels.
        formato_final = datos_dom.get("formato") or "PUBLICACION"
        tiene_contenedor = bool(
            datos_dom.get("publicacion_contenedor_detectado")
        )

        candidato_vistas = (
            datos_dom.get("metricas_candidatas") or {}
        ).get("visualizaciones")

        vistas_con_evidencia = (
            visualizaciones is not None
            and isinstance(candidato_vistas, dict)
            and candidato_vistas.get("estado") in (
                "CANDIDATO_VISTAS_REEL_DOM",
                "CANDIDATO_VISTAS_VIDEO_PRINCIPAL_DOM",
            )
            and candidato_vistas.get("etiqueta_original", "").lower()
                in (
                    "visualizaciones",
                    "vistas",
                    "views",
                    "plays",
                    "reproducciones",
                )
            and formato_final in ("VIDEO_WATCH", "VIDEO", "REEL")
        )

        if not tiene_contenedor and not vistas_con_evidencia:
            raise ErrorRecuperacionFacebook(
                "CONTENEDOR_PUBLICACION_NO_DETECTADO"
            )

        # Los contadores generales solo se admiten desde el
        # contenedor de publicación. Las vistas tienen su propia evidencia.
        if not tiene_contenedor:
            reacciones = None
            comentarios = None
            compartidos = None

        if all(
            valor is None
            for valor in (reacciones, comentarios, compartidos, visualizaciones)
        ):
            raise ErrorRecuperacionFacebook(
                "CONTADORES_ATRIBUIBLES_NO_DETECTADOS"
            )

        datos = {
            "plataforma": "FACEBOOK",
            "identidad_publicacion": facebook_id,
            "formato": datos_dom.get("formato") or "PUBLICACION",
            "url_solicitada": url,
            "url_final": url_final,
            "autor": None,
            "publicado_en": datos_dom.get("fecha_candidata"),
            "visualizaciones": visualizaciones,
            "visualizaciones_aproximado": (
                aprox_visualizaciones
                if visualizaciones is not None
                else None
            ),
            "estado_visualizaciones": datos_dom.get(
                "estado_visualizaciones", "NO_CONSULTADO"
            ),
            "tipo_contador_visualizaciones": (
                "VISTAS_O_REPRODUCCIONES_ETIQUETA_PUBLICA"
                if visualizaciones is not None
                else None
            ),            
            "me_gusta": reacciones,
            "me_gusta_aproximado": aprox_reacciones,
            "comentarios": comentarios,
            "comentarios_aproximado": aprox_comentarios,
            "compartidos": compartidos,
            "compartidos_aproximado": aprox_compartidos,
            "evidencia_contadores": {
                campo: {
                    "valor_literal": candidato.get("valor_literal"),
                    "etiqueta_control": candidato.get("etiqueta_control"),
                    "etiqueta_original": candidato.get("etiqueta_original"),
                    "texto": candidato.get("texto"),
                    "estado_extraccion": candidato.get("estado"),
                }
                for campo in (
                    "reacciones",
                    "comentarios",
                    "compartidos",
                    "visualizaciones",
                )
                if isinstance(
                    candidato := (
                        datos_dom.get("metricas_candidatas") or {}
                    ).get(campo),
                    dict,
                )
            },
            "comentarios_visibles": datos_dom.get(
                "comentarios_principales_visibles", 0
            ),
            "respuestas_visibles": datos_dom.get("respuestas_visibles", 0),
            # Evidencia conversacional independiente de los contadores.
            # Solo artículos del segmento de la publicación; no Reel sin asociación.
            "conversacion_publica": {
                "estado": (
                    "VISIBLE_PARCIAL_ASOCIACION_CONTENEDOR"
                    if datos_dom.get("publicacion_contenedor_detectado")
                    and datos_dom.get("formato") not in ("REEL", "VIDEO", "VIDEO_WATCH")
                    else "SIN_ASOCIACION_DOCUMENTAL_VERIFICADA"
                ),
                "comentarios": (
                    [
                        {
                            "indice": c.get("indice"),
                            "etiqueta": c.get("etiqueta"),
                            "texto": c.get("texto"),
                            "es_respuesta": bool(c.get("es_respuesta")),
                            "reacciones": c.get("reacciones"),
                        }
                        for c in (datos_dom.get("comentarios") or [])
                        if isinstance(c, dict) and c.get("texto")
                    ]
                    if datos_dom.get("publicacion_contenedor_detectado")
                    and datos_dom.get("formato") not in ("REEL", "VIDEO", "VIDEO_WATCH")
                    else []
                ),
                "asociacion_padre_hijo": "NO_VERIFICADA",
                "cobertura": "VISIBLE_NO_EQUIVALE_TOTAL_ANUNCIADO",
                "fuente": "FACEBOOK_DOM_PUBLICO",
            },
            "recuperado_en": datetime.now(timezone.utc).isoformat(),
            "fuente": "FACEBOOK_DOM_PUBLICO",
            "estado_cobertura": (
                "CONTADORES_REEL_DOM_CANDIDATOS"
                if datos_dom.get("formato") == "REEL"
                else "CONTADORES_DOM_CANDIDATOS"
            ),
            "ambiguedades_extraccion": datos_dom.get(
                "ambiguedades_reel", []
            ),
            "identidad_verificada": False,
            "metricas_atribuibles": False,
        }

        # Completar únicamente campos ausentes desde la última
        # lectura histórica de la misma identidad técnica.
        # No sustituir valores obtenidos en la lectura actual.
        anterior = (
            previo.get("contenido") or {}
            if previo else {}
        )

        conversacion_anterior = anterior.get("conversacion_publica") or {}
        conversacion_actual = datos.get("conversacion_publica") or {}
        if (
            not conversacion_actual.get("comentarios")
            and conversacion_anterior.get("comentarios")
        ):
            datos["conversacion_publica"] = dict(conversacion_anterior)
            datos["conversacion_publica"]["conservada_de_lectura_anterior"] = True
            datos["conversacion_publica"]["guardado_en_anterior"] = (
                previo.get("guardado_en") if previo else None
            )

        campos_metricas = (
            "visualizaciones",
            "me_gusta",
            "comentarios",
            "compartidos",
        )

        for campo in campos_metricas:
            if datos.get(campo) is None and anterior.get(campo) is not None:
                datos[campo] = anterior[campo]

                campo_aprox = f"{campo}_aproximado"
                datos[campo_aprox] = anterior.get(campo_aprox)

                herencia_anterior = (
                    anterior.get("metricas_heredadas") or {}
                ).get(campo)

                procedencia_anterior = (
                    anterior.get("procedencia_metrica") or {}
                ).get(campo) or {}

                if isinstance(herencia_anterior, dict):
                    procedencia_heredada = dict(herencia_anterior)
                else:
                    procedencia_heredada = {
                        "guardado_en": previo.get("guardado_en"),
                        "procedencia": (
                            "LECTURA_HISTORICA_MISMA_IDENTIDAD"
                        ),
                        "recuperado_en": (
                            procedencia_anterior.get("capturado_en")
                            or anterior.get("recuperado_en")
                        ),
                        "fuente": (
                            procedencia_anterior.get("fuente")
                            or anterior.get("fuente")
                        ),
                    }

                datos.setdefault(
                    "metricas_heredadas", {}
                )[campo] = procedencia_heredada

                if procedencia_anterior:
                    datos.setdefault(
                        "procedencia_metrica", {}
                    )[campo] = dict(procedencia_anterior)

                evidencia_anterior = (
                    anterior.get("evidencia_contadores") or {}
                )

                clave_evidencia = (
                    "reacciones" if campo == "me_gusta" else campo
                )

                if clave_evidencia in evidencia_anterior:
                    datos["evidencia_contadores"][
                        clave_evidencia
                    ] = evidencia_anterior[clave_evidencia]

        if datos.get("visualizaciones") is not None:
            if visualizaciones is not None:
                datos["estado_visualizaciones"] = (
                    "CANDIDATO_DOM_CON_IDENTIDAD_TECNICA"
                )
                datos["url_origen_visualizaciones"] = url_final
            elif anterior.get("visualizaciones") is not None:
                datos["estado_visualizaciones"] = (
                    "CONSERVADAS_DE_LECTURA_ANTERIOR"
                )
                datos["url_origen_visualizaciones"] = anterior.get(
                    "url_origen_visualizaciones"
                )

        registro = guardar("metricas", clave_cache, datos)

        return {
            "estado": "NUEVOS",
            "datos": datos,
            "guardado_en": registro.get("guardado_en"),
            "procedencia": "FACEBOOK_DOM_PUBLICO",
        }


    except Exception as exc:
        if isinstance(exc, ErrorRecuperacionFacebook):
            codigo = str(exc)
            print(
                f"[FACEBOOK] Recuperación sin métricas acreditadas: "
                f"{codigo} | URL: {url}"
            )
        else:
            import traceback
            traceback.print_exc()
            codigo = "ERROR_TECNICO_ADQUISICION"


        if previo:
            return {
                "estado": "GUARDADOS_CON_ERROR_ACTUALIZACION",
                "datos": previo.get("contenido"),
                "guardado_en": previo.get("guardado_en"),
                "procedencia": "CACHE_METRICAS",
                "error_tipo": codigo,
            }

        return {
            "estado": "PENDIENTE_ERROR_TECNICO",
            "datos": None,
            "procedencia": "FACEBOOK_DOM_PUBLICO",
            "error_tipo": codigo,
        }
