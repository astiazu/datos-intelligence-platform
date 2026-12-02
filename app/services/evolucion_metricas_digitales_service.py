
"""Evolución longitudinal de métricas digitales.

Solo lectura. No modifica snapshots ni ejecuta recuperaciones.
Separa observaciones acreditadas, técnicas y heredadas.
"""

from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse

from app.services.cache_adquisicion_digital import (
    historial_metricas,
    leer_registros_metricas_por_clave,
    resolver_identidades_metricas,
)

INDICADORES = (
    "me_gusta",
    "comentarios",
    "compartidos",
    "visualizaciones",
)


def _fecha(valor):
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            return None
        return fecha.astimezone(timezone.utc)
    except ValueError:
        return None


def _identidad(url):
    from app.services.web.extractor_facebook_publico import (
        ExtractorFacebookPublico,
    )
    from app.services.web.extractor_metricas_sociales import (
        ExtractorMetricasSociales,
    )
    from app.services.web.extractor_youtube_publico import (
        ExtractorYoutubePublico,
    )

    host = (urlparse(url).hostname or "").lower()

    if host in {"facebook.com", "www.facebook.com", "m.facebook.com"}:
        identificador = ExtractorFacebookPublico.identificar_publicacion(url)
        if identificador:
            return "FACEBOOK", f"facebook-dom-b6236-v1|{identificador}"

    if host in {"instagram.com", "www.instagram.com"}:
        identificador = ExtractorMetricasSociales.identificar_publicacion(url)
        if identificador:
            return "INSTAGRAM", url

    if host in {
        "youtube.com", "www.youtube.com", "m.youtube.com",
        "music.youtube.com", "youtu.be", "www.youtu.be",
    }:
        identificador = ExtractorYoutubePublico.identificar_video(url)
        if identificador:
            return (
                "YOUTUBE",
                f"https://www.youtube.com/watch?v={identificador}",
            )

    raise ValueError("URL de publicación no reconocida")


def _herencias(contenido, plataforma):
    campo = (
        "campos_heredados"
        if plataforma == "INSTAGRAM"
        else "metricas_heredadas"
        if plataforma == "FACEBOOK"
        else None
    )
    valor = contenido.get(campo) if campo else None
    return valor if isinstance(valor, dict) else {}


def _valor_valido(valor):
    return (
        isinstance(valor, int)
        and not isinstance(valor, bool)
        and valor >= 0
    )


def _resumen(serie):
    """Resume solo observaciones admitidas en la serie recibida."""
    if not serie:
        return {
            "mediciones": 0,
            "inicial": None,
            "final": None,
            "variacion_absoluta": None,
            "variacion_porcentual": None,
        }

    inicial = serie[0]["valor"]
    final = serie[-1]["valor"]

    return {
        "mediciones": len(serie),
        "inicial": inicial,
        "final": final,
        "variacion_absoluta": final - inicial,
        "variacion_porcentual": (
            round((final - inicial) / inicial * 100, 2)
            if inicial > 0
            else None
        ),
    }


def evolucion_publicacion(url: str) -> dict:
    plataforma, clave = _identidad(url)

    if plataforma == "INSTAGRAM":

        from app.services.web.extractor_metricas_sociales import (
            ExtractorMetricasSociales,
        )

        identidad = (
            ExtractorMetricasSociales
            .identificar_publicacion(url)
        )

        registros = leer_registros_metricas_por_clave()

        resolucion = resolver_identidades_metricas(
            registros,
            {url: identidad},
            "INSTAGRAM",
        )

        observaciones = resolucion["grupos"].get(
            identidad,
            [],
        )

        snapshots = [
            item["registro"]
            for item in observaciones
        ]

    else:
        snapshots = historial_metricas(clave)

    snapshots = sorted(
        snapshots,
        key=lambda r: (
            _fecha(r.get("guardado_en"))
            or datetime.min.replace(tzinfo=timezone.utc)
        ),
    )

    series = {campo: [] for campo in INDICADORES}
    series_tecnicas = {campo: [] for campo in INDICADORES}
    auditoria = []

    # El último valor de cada indicador permite identificar
    # cambios y repeticiones, sin confundirlos con herencia.
    anteriores = {
        "ACREDITADA": {},
        "HISTORICA_ASOCIADA": {},
        "PENDIENTE_ATRIBUCION": {},
    }

    for registro in snapshots:
        contenido = registro.get("contenido")
        if not isinstance(contenido, dict):
            continue

        if contenido.get("plataforma") != plataforma:
            continue

        fecha = (
            _fecha(contenido.get("recuperado_en"))
            or _fecha(registro.get("guardado_en"))
        )
        guardado_en = registro.get("guardado_en")
        heredados = _herencias(contenido, plataforma)

        if plataforma == "INSTAGRAM":

            from app.services.web.extractor_metricas_sociales import (
                ExtractorMetricasSociales,
            )

            identidad_solicitada = (
                ExtractorMetricasSociales
                .identificar_publicacion(url)
            )

            identidad_almacenada = contenido.get(
                "identificador_tecnico"
            )

            if (
                identidad_almacenada
                and identidad_almacenada != identidad_solicitada
            ):
                auditoria.append({
                    "estado": "IDENTIDAD_NO_COINCIDENTE",
                    "identidad_solicitada": identidad_solicitada,
                    "identidad_almacenada": identidad_almacenada,
                    "guardado_en": guardado_en,
                })
                continue

            acreditada = (
                identidad_almacenada == identidad_solicitada
                and contenido.get("identidad_verificada") is True
                and contenido.get("metricas_atribuibles") is True
            )

            historica = (
                "identidad_verificada" not in contenido
                and "metricas_atribuibles" not in contenido
                and contenido.get("fuente") == "OPEN_GRAPH"
            )

            nivel = (
                "ACREDITADA"
                if acreditada
                else "HISTORICA_ASOCIADA"
                if historica
                else "PENDIENTE_ATRIBUCION"
            )

        else:

            acreditada = (
                contenido.get("identidad_verificada") is True
                and contenido.get("metricas_atribuibles") is True
                if plataforma == "FACEBOOK"
                else True
            )

            nivel = (
                "ACREDITADA"
                if acreditada
                else "PENDIENTE_ATRIBUCION"
            )

        for indicador in INDICADORES:
            campo_origen = indicador

            if (
                plataforma == "FACEBOOK"
                and indicador == "me_gusta"
                and _valor_valido(contenido.get("reacciones"))
            ):
                campo_origen = "reacciones"

            valor = contenido.get(campo_origen)

            if plataforma == "INSTAGRAM":

                procedencias = contenido.get(
                    "procedencia_metrica"
                ) or {}

                procedencia = (
                    procedencias.get(indicador, {})
                    if isinstance(procedencias, dict)
                    else {}
                )

                if (
                    isinstance(procedencia, dict)
                    and procedencia.get("atribuible") is False
                ):
                    nivel_indicador = "PENDIENTE_ATRIBUCION"
                else:
                    nivel_indicador = nivel

            else:
                nivel_indicador = nivel

            acreditada_indicador = (
                nivel_indicador == "ACREDITADA"
            )

            if not _valor_valido(valor):
                continue

            if campo_origen in heredados or indicador in heredados:
                auditoria.append({
                    "indicador": indicador,
                    "valor": valor,
                    "estado": "HEREDADO",
                    "guardado_en": guardado_en,
                    "origen": heredados.get(
                        campo_origen,
                        heredados.get(indicador),
                    ),
                })
                continue

            if fecha is None:
                auditoria.append({
                    "indicador": indicador,
                    "valor": valor,
                    "estado": "SIN_FECHA_VERIFICABLE",
                    "guardado_en": guardado_en,
                })
                continue

            previo = anteriores[nivel_indicador].get(indicador)

            if previo is None:
                cambio = "PRIMERA_OBSERVACION"
            elif valor == previo:
                cambio = "SIN_CAMBIO"
            else:
                cambio = "VARIACION_OBSERVADA"

            evidencia = None
            if plataforma == "FACEBOOK":
                evidencias = contenido.get("evidencia_contadores") or {}
                if isinstance(evidencias, dict):
                    evidencia = evidencias.get(campo_origen)

            observacion = {
                "fecha": fecha.isoformat(),
                "valor": valor,
                "campo_origen": campo_origen,
                "aproximado": bool(
                    contenido.get(f"{campo_origen}_aproximado", False)
                ),
                "fuente": contenido.get("fuente"),
                "guardado_en": guardado_en,
                "nivel": nivel_indicador,
                "cambio": cambio,
                "evidencia": evidencia,
            }

            destino = (
                series[indicador]
                if acreditada_indicador
                else series_tecnicas[indicador]
            )
            destino.append(observacion)
            anteriores[nivel_indicador][indicador] = valor

            if not acreditada_indicador:
                auditoria.append({
                    "indicador": indicador,
                    "valor": valor,
                    "estado": "ATRIBUCION_NO_ACREDITADA",
                    "guardado_en": guardado_en,
                })

    # Ordenar por fecha efectiva, no solamente por escritura.
    for coleccion in (series, series_tecnicas):
        for indicador in INDICADORES:
            coleccion[indicador].sort(
                key=lambda p: (p["fecha"], p["guardado_en"] or "")
            )

            # Recalcular cambios en el orden cronológico efectivo.
            anterior = None
            for indice, punto in enumerate(coleccion[indicador]):
                if indice == 0:
                    punto["cambio"] = "PRIMERA_OBSERVACION"
                elif punto["valor"] == anterior:
                    punto["cambio"] = "SIN_CAMBIO"
                else:
                    punto["cambio"] = "VARIACION_OBSERVADA"
                anterior = punto["valor"]

    return {
        "url": url,
        "plataforma": plataforma,
        "clave_cache": clave,
        "total_snapshots": len(snapshots),
        "series": series,
        "series_tecnicas": series_tecnicas,
        "resumen": {
            campo: _resumen(series[campo])
            for campo in INDICADORES
        },
        "resumen_tecnico": {
            campo: _resumen(series_tecnicas[campo])
            for campo in INDICADORES
        },
        "auditoria": auditoria,
    }
