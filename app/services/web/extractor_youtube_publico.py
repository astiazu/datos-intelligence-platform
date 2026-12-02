# app\services\web\extractor_publico_youtube.py
"""Adquisición pública de YouTube para B6.22; sin persistencia ni análisis IA."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import httpx
from app.core.config import settings

class ErrorYoutubePublico(RuntimeError):
    """Error de API sin exponer credenciales."""


class ExtractorYoutubePublico:
    BASE = "https://www.googleapis.com/youtube/v3"

    def __init__(self, api_key: str | None = None, timeout: float = 30.0):
        self.api_key = api_key or settings.youtube_api_key or os.getenv("YOUTUBE_API_KEY")
        if not self.api_key:
            raise ValueError("YOUTUBE_API_KEY no configurada")
        self.timeout = timeout

    @staticmethod
    def identificar_video(url: str) -> str | None:
        """Acepta watch, shorts, live, embed y youtu.be; devuelve ID o None."""
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        segments = [s for s in parsed.path.split("/") if s]
        candidate = None
        if host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
            if parsed.path == "/watch":
                candidate = parse_qs(parsed.query).get("v", [None])[0]
            elif len(segments) >= 2 and segments[0] in {"shorts", "live", "embed"}:
                candidate = segments[1]
        elif host in {"youtu.be", "www.youtu.be"} and segments:
            candidate = segments[0]
        if candidate and len(candidate) == 11 and all(c.isalnum() or c in "_-" for c in candidate):
            return candidate
        return None

    def _get(self, endpoint: str, **params: object) -> dict:
        # La clave se envía en los parámetros HTTPS, nunca se incluye en errores.
        params["key"] = self.api_key
        try:
            response = httpx.get(f"{self.BASE}/{endpoint}", params=params, timeout=self.timeout)
        except httpx.RequestError as exc:
            raise ErrorYoutubePublico(f"Fallo de conexión con YouTube: {type(exc).__name__}") from None
        if response.status_code != 200:
            try:
                error = response.json().get("error", {})
                reason = (error.get("errors") or [{}])[0].get("reason", "desconocido")
            except (ValueError, TypeError, AttributeError, IndexError):
                reason = "desconocido"
            raise ErrorYoutubePublico(f"YouTube HTTP {response.status_code}; motivo: {reason}")
        try:
            return response.json()
        except ValueError:
            raise ErrorYoutubePublico("YouTube devolvió una respuesta no JSON") from None

    @staticmethod
    def _numero(obj: dict, key: str) -> int | None:
        value = obj.get(key)
        return int(value) if value is not None else None

    def obtener_videos(self, ids: list[str]) -> list[dict]:
        """Obtiene métricas reales en lotes de 50, sin inventar valores faltantes."""
        unique = list(dict.fromkeys(i for i in ids if i and len(i) == 11))
        output = []
        for start in range(0, len(unique), 50):
            data = self._get("videos", part="snippet,statistics,contentDetails", id=",".join(unique[start:start+50]))
            timestamp = datetime.now(timezone.utc).isoformat()
            for item in data.get("items", []):
                snippet = item.get("snippet", {})
                stats = item.get("statistics", {})
                video_id = item["id"]
                output.append({
                    "plataforma": "YOUTUBE", "fuente": "YOUTUBE_DATA_API_V3",
                    "id": video_id, "url": f"https://www.youtube.com/watch?v={video_id}",
                    "titulo": snippet.get("title"), "descripcion": snippet.get("description"),
                    "canal": snippet.get("channelTitle"), "canal_id": snippet.get("channelId"),
                    "publicado_en": snippet.get("publishedAt"),
                    "duracion_iso8601": item.get("contentDetails", {}).get("duration"),
                    "visualizaciones": self._numero(stats, "viewCount"),
                    "me_gusta": self._numero(stats, "likeCount"),
                    "comentarios_informados": self._numero(stats, "commentCount"),
                    "recuperado_en": timestamp,
                })
        by_id = {v["id"]: v for v in output}
        return [by_id[i] for i in unique if i in by_id]

    @staticmethod
    def _intervencion(item: dict, video_id: str, nivel: str, parent_id: str | None, timestamp: str) -> dict:
        sn = item.get("snippet", {})
        return {
            "id": item.get("id"), "video_id": video_id, "nivel": nivel,
            "parent_id": parent_id, "autor": sn.get("authorDisplayName"),
            "autor_canal_id": (sn.get("authorChannelId") or {}).get("value"),
            "texto": sn.get("textDisplay"), "publicado_en": sn.get("publishedAt"),
            "actualizado_en": sn.get("updatedAt"),
            "me_gusta": sn.get("likeCount"), "recuperado_en": timestamp,
            "fuente": "YOUTUBE_DATA_API_V3",
        }

    def obtener_comentarios(self, video_id: str, max_hilos: int = 100, max_respuestas: int = 500) -> dict:
        """Recupera hasta los límites indicados; informa explícitamente si queda incompleto.

        No se recuperan respuestas si max_respuestas=0. Los límites son de seguridad
        y cuota, no se interpretan como cobertura completa.
        """
        if not (0 <= max_hilos <= 10000 and 0 <= max_respuestas <= 100000):
            raise ValueError("Límites fuera del rango permitido")
        if not self.identificar_video(f"https://www.youtube.com/watch?v={video_id}"):
            raise ValueError("Identificador de video inválido")
        comentarios: list[dict] = []
        respuestas: list[dict] = []
        hilos_recuperados = 0
        respuestas_informadas = 0
        token: str | None = None
        hay_mas_hilos = False
        respuestas_incompletas = False
        timestamp = datetime.now(timezone.utc).isoformat()
        while hilos_recuperados < max_hilos:
            remaining = max_hilos - hilos_recuperados
            data = self._get("commentThreads", part="snippet", videoId=video_id,
                             maxResults=min(100, remaining), order="time",
                             textFormat="plainText", **({"pageToken": token} if token else {}))
            items = data.get("items", [])
            for thread in items:
                sn = thread.get("snippet", {})
                principal = sn.get("topLevelComment")
                if not principal:
                    continue
                comentarios.append(self._intervencion(principal, video_id, "COMENTARIO", None, timestamp))
                hilos_recuperados += 1
                total = sn.get("totalReplyCount", 0)
                respuestas_informadas += total
                parent = principal.get("id")
                if total and len(respuestas) < max_respuestas:
                    reply_token: str | None = None
                    while len(respuestas) < max_respuestas:
                        reply_data = self._get("comments", part="snippet", parentId=parent,
                                               maxResults=min(100, max_respuestas - len(respuestas)),
                                               textFormat="plainText",
                                               **({"pageToken": reply_token} if reply_token else {}))
                        for reply in reply_data.get("items", []):
                            respuestas.append(self._intervencion(reply, video_id, "RESPUESTA", parent, timestamp))
                        reply_token = reply_data.get("nextPageToken")
                        if not reply_token:
                            break
                    if reply_token:
                        respuestas_incompletas = True
                elif total:
                    respuestas_incompletas = True
            token = data.get("nextPageToken")
            hay_mas_hilos = bool(token)
            if not token or not items:
                break
        return {
            "video_id": video_id, "comentarios": comentarios, "respuestas": respuestas,
            "hilos_recuperados": hilos_recuperados,
            "respuestas_recuperadas": len(respuestas),
            "respuestas_informadas_en_hilos": respuestas_informadas,
            "hay_mas_hilos": hay_mas_hilos,
            "respuestas_incompletas": respuestas_incompletas or len(respuestas) < respuestas_informadas,
            "cobertura_completa": not hay_mas_hilos and not respuestas_incompletas and len(respuestas) >= respuestas_informadas,
            "recuperado_en": timestamp, "fuente": "YOUTUBE_DATA_API_V3",
        }
