
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from app.services.web.extractor_youtube_publico import (
    ExtractorYoutubePublico,
    ErrorYoutubePublico,
)
from app.services.web.planificador_consultas import planificar_consultas


class DescubridorYoutube:
    def __init__(self):
        self.service = None

    def esta_configurado(self) -> bool:
        try:
            self.service = ExtractorYoutubePublico()
            return True
        except ValueError:
            return False

    def buscar(self, query: str, limite: int = 20):
        resultados, _ = self.buscar_contextual(
            query, limite=limite, max_consultas=1,
            por_consulta=min(50, limite),
        )
        return resultados

    def buscar_contextual(
        self,
        consulta_input,
        limite=40,
        max_consultas=4,
        por_consulta=20,
        periodo: dict[str, str | None] | None = None,
    ):
        """Descubre con límites de publicación nativos cuando se proporcionan.

        `desde` y `hasta` son fechas ISO inclusivas para DATOS. El límite
        superior se convierte al día siguiente porque publishedBefore es
        exclusivo. Los resultados limitados no acreditan exhaustividad.
        """
        texto = (
            consulta_input
            if isinstance(consulta_input, str)
            else consulta_input.texto
        )
        consultas = planificar_consultas(texto)[:max_consultas]

        diagnostico = {
            "consultas_planificadas": len(consultas),
            "consultas_ejecutadas": 0,
            "consultas_fallidas": 0,
            "resultados_brutos": 0,
            "resultados_unicos": 0,
            "estado": "SIN_EJECUTAR",
            "periodo": periodo,
        }

        if not self.esta_configurado():
            diagnostico["estado"] = "NO_CONFIGURADO"
            return [], diagnostico

        parametros_fecha = {}
        if periodo is not None:
            desde = (
                date.fromisoformat(periodo["desde"])
                if periodo.get("desde") else None
            )
            hasta = (
                date.fromisoformat(periodo["hasta"])
                if periodo.get("hasta") else None
            )

            if desde and hasta and desde > hasta:
                raise ValueError("Intervalo temporal inválido")

            if desde:
                inicio = datetime.combine(
                    desde, time.min, tzinfo=timezone.utc
                )
                parametros_fecha["publishedAfter"] = (
                    inicio.isoformat().replace("+00:00", "Z")
                )
            if hasta:
                fin = datetime.combine(
                    hasta + timedelta(days=1),
                    time.min, tzinfo=timezone.utc
                )
                parametros_fecha["publishedBefore"] = (
                    fin.isoformat().replace("+00:00", "Z")
                )

        diagnostico["diagnostico_temporal"] = {
            "capacidad": "FILTRO_NATIVO_YOUTUBE_DATA_API",
            "periodo_solicitado": {
                "desde": (periodo or {}).get("desde"),
                "hasta": (periodo or {}).get("hasta"),
            },
            "filtro_temporal_aplicado": bool(parametros_fecha),
            "rango_enviado_al_proveedor": dict(parametros_fecha),
            "cobertura_temporal": (
                "FILTRO_NATIVO_APLICADO_NO_EXHAUSTIVO"
                if parametros_fecha
                else "SIN_FILTRO_TEMPORAL"
            ),
            "limitacion": (
                "El filtro restringe resultados por fecha de publicación, "
                "pero los límites de consultas y resultados no acreditan "
                "exhaustividad del período."
            ),
        }

        encontrados: dict[str, dict[str, Any]] = {}

        for consulta in consultas:
            if len(encontrados) >= limite:
                break

            try:
                respuesta = self.service._get(
                    "search",
                    part="snippet",
                    q=consulta.texto,
                    type="video",
                    maxResults=min(
                        50, por_consulta,
                        limite - len(encontrados),
                    ),
                    **parametros_fecha,
                )
                diagnostico["consultas_ejecutadas"] += 1

                for item in respuesta.get("items", []):
                    diagnostico["resultados_brutos"] += 1
                    video_id = (item.get("id") or {}).get("videoId")
                    if not video_id or video_id in encontrados:
                        continue

                    snippet = item.get("snippet") or {}
                    encontrados[video_id] = {
                        "url": (
                            "https://www.youtube.com/watch?v="
                            + video_id
                        ),
                        "titulo": snippet.get("title") or "",
                        "descripcion": snippet.get("description") or "",
                        "publicado_en": snippet.get("publishedAt"),
                        "fuente_fecha_publicacion": (
                            "YOUTUBE_DATA_API_V3_SEARCH"
                        ),
                        "metodo_descubrimiento": "DIRECTO",
                        "fuente_hallazgo": "YOUTUBE_DATA_API_V3",
                        "consulta_origen": consulta.texto,
                        "eje_origen": consulta.eje,
                        "pregunta_origen": consulta.pregunta,
                    }

            except ErrorYoutubePublico as exc:
                diagnostico["consultas_fallidas"] += 1
                print(
                    "[YOUTUBE DESCUBRIMIENTO] "
                    f"error={type(exc).__name__} "
                    f"detalle={str(exc)[:120]}",
                    flush=True,
                )
                if "quotaExceeded" in str(exc):
                    diagnostico["estado"] = "CUOTA_AGOTADA"
                    break

        diagnostico["resultados_unicos"] = len(encontrados)

        if diagnostico["estado"] != "CUOTA_AGOTADA":
            diagnostico["estado"] = (
                "PARCIAL"
                if diagnostico["consultas_fallidas"]
                else "COMPLETA"
            )

        return list(encontrados.values()), diagnostico
