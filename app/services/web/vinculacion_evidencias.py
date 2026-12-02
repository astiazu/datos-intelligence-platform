"""B6.23.13.3: vínculos técnicos cuenta-publicación; no decide identidad ni admisión."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from urllib.parse import unquote, urlsplit
import re

_HOSTS = {
    "INSTAGRAM": {"instagram.com", "www.instagram.com"},
    "YOUTUBE": {"youtube.com", "www.youtube.com", "m.youtube.com"},
    "X": {"x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"},
}


@dataclass(frozen=True)
class VinculoCuentaPublicacion:
    url_perfil: str
    url_publicacion: str
    plataforma: str
    identificador_cuenta: str
    tipo_relacion: str
    fuente_identificador_autor: str
    estado: str = "VINCULO_TECNICO"
    identidad_verificada: bool = False
    metricas_atribuibles: bool = False

    def como_dict(self) -> dict:
        return asdict(self)


def _cuenta(perfil: dict) -> tuple[str, str] | None:
    """Extrae identificador únicamente de URL canónica de perfil válida."""
    url = str(perfil.get("url_perfil") or perfil.get("url") or "").strip()
    p = urlsplit(url)
    host = (p.hostname or "").casefold()
    if p.scheme != "https" or p.username or p.password or p.port not in (None, 443):
        return None
    segmentos = [unquote(s) for s in p.path.strip("/").split("/") if s]
    if host in _HOSTS["INSTAGRAM"] and len(segmentos) == 1:
        usuario = segmentos[0].casefold()
        if re.fullmatch(r"[a-z0-9._]{1,30}", usuario) and usuario not in {
            "p", "reel", "reels", "stories", "explore", "accounts", "direct", "about"
        }:
            return "INSTAGRAM", usuario
    if host in _HOSTS["X"] and len(segmentos) == 1:
        usuario = segmentos[0].casefold()
        if re.fullmatch(r"[a-z0-9_]{1,15}", usuario) and usuario not in {
            "home", "search", "explore", "settings", "intent", "share", "i"
        }:
            return "X", usuario
    if host in _HOSTS["YOUTUBE"] and len(segmentos) == 2 and segmentos[0] == "channel":
        if re.fullmatch(r"UC[a-zA-Z0-9_-]{22}", segmentos[1]):
            return "YOUTUBE", segmentos[1]
    return None


def _es_publicacion(url: str, plataforma: str) -> bool:
    p = urlsplit(url)
    if p.scheme != "https" or (p.hostname or "").casefold() not in _HOSTS[plataforma]:
        return False
    path = p.path
    if plataforma == "INSTAGRAM":
        return bool(re.fullmatch(r"/(?:p|reel)/[A-Za-z0-9_-]+/?", path))
    if plataforma == "X":
        return bool(re.fullmatch(r"/[A-Za-z0-9_]{1,15}/status/\d+/?", path))
    if plataforma == "YOUTUBE":
        return path == "/watch" or bool(re.fullmatch(r"/shorts/[A-Za-z0-9_-]+/?", path))
    return False


def vincular_cuentas_publicaciones(perfiles: list[dict], publicaciones: list[dict]) -> list[dict]:
    """Vincula solo autor identificable con procedencia técnica explícita.

    Contrato de publicación: `url`, `autor_identificador`, `autor_plataforma`,
    `autor_procedencia`. La procedencia debe ser una de las fuentes técnicas
    admitidas; un snippet, título o mención no acredita autoría.
    """
    fuentes = frozenset({"API_PLATAFORMA", "METADATOS_AUTOR_PUBLICACION", "DOM_AUTOR_PUBLICACION"})
    indice: dict[tuple[str, str], list[str]] = {}
    for perfil in perfiles:
        cuenta = _cuenta(perfil)
        if cuenta:
            url = str(perfil.get("url_perfil") or perfil.get("url"))
            indice.setdefault(cuenta, [])
            if url not in indice[cuenta]:
                indice[cuenta].append(url)

    relaciones: list[dict] = []
    vistos: set[tuple[str, str]] = set()
    for publicacion in publicaciones:
        url = str(publicacion.get("url") or "").strip()
        plataforma = str(publicacion.get("autor_plataforma") or "").upper()
        identificador = str(publicacion.get("autor_identificador") or "").strip()
        procedencia = str(publicacion.get("autor_procedencia") or "").upper()
        if plataforma not in _HOSTS or procedencia not in fuentes or not identificador:
            continue
        if plataforma in {"INSTAGRAM", "X"}:
            identificador = identificador.removeprefix("@").casefold()
        if not _es_publicacion(url, plataforma):
            continue
        for perfil_url in indice.get((plataforma, identificador), []):
            clave = (perfil_url, url)
            if clave in vistos:
                continue
            vistos.add(clave)
            relaciones.append(VinculoCuentaPublicacion(
                url_perfil=perfil_url, url_publicacion=url,
                plataforma=plataforma, identificador_cuenta=identificador,
                tipo_relacion="AUTORIA_TECNICA", fuente_identificador_autor=procedencia,
            ).como_dict())
    return relaciones
