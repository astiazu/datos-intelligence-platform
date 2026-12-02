"""Contrato V1 del Informe Final de Búsqueda Digital. Sin E/S ni red."""
from __future__ import annotations
from collections import Counter
from datetime import datetime, timezone
from typing import Any

VERSION = "INFORME_FINAL_BUSQUEDA_DIGITAL_V1"


def _url(value: Any) -> str:
    return str(value or "").strip().rstrip("/").casefold()


def _lista(value: Any) -> list:
    return value if isinstance(value, list) else []


def construir_informe_final(
    *, consulta: str, marco: dict, evidencias: list[dict],
    decisiones_vigentes: dict[str, dict],
    auditoria: list[dict] | None = None,
    generado_en: str | None = None,
) -> dict:
    """Construye proyecciones ejecutiva/técnica desde EMM ya revalidado.

    `decisiones_vigentes` debe provenir de _emm_leer_vigentes y NO del CSV.
    Nunca evalúa por sí mismo la identidad, autoría ni métricas atribuibles.
    """
    if not consulta.strip() or not isinstance(marco, dict):
        raise ValueError("Consulta y marco válidos son obligatorios")
    if not isinstance(evidencias, list) or not isinstance(decisiones_vigentes, dict):
        raise TypeError("Evidencias y decisiones_vigentes tienen tipos inválidos")
    decisiones = {}
    for key, value in decisiones_vigentes.items():
        if not isinstance(value, dict) or value.get("estado") != "ADMITIDO_CONTEXTUAL":
            raise ValueError("decisiones_vigentes contiene una decisión no admitida")
        k = _url(value.get("url") or key)
        if not k or k != _url(key) or k in decisiones:
            raise ValueError("URL EMM inválida, duplicada o inconsistente")
        decisiones[k] = value

    por_url: dict[str, dict] = {}
    for e in evidencias:
        if not isinstance(e, dict):
            continue
        k = _url(e.get("url"))
        if not k:
            continue
        if k in por_url:
            # No se suman snapshots duplicados como publicaciones distintas.
            continue
        por_url[k] = e

    confirmadas = []
    for k, decision in decisiones.items():
        e = por_url.get(k)
        if e is None:
            continue  # La acreditación puede existir sin recuperación en este corte.
        confirmadas.append({
            "id_evidencia": k,
            "url": e.get("url"),
            "plataforma": e.get("plataforma") or e.get("fuente") or "NO_DETERMINADA",
            "titulo": e.get("titulo"),
            "descripcion": e.get("descripcion"),
            "publicado_en": e.get("publicado_en"),
            "capturado_en": e.get("capturado_en") or e.get("fecha_captura"),
            "relacion_emm": decision.get("relacion"),
            "territorio_emm": decision.get("territorio"),
            "motivo_emm": decision.get("motivo"),
            "referencias_documentales": _lista(decision.get("evidencias")),
            "procedencia_documental": (decision.get("documento_acreditacion") or {}).get("procedencia") if isinstance(decision.get("documento_acreditacion"), dict) else None,
            "identidad_verificada": bool(e.get("identidad_verificada", False)),
            "metricas_atribuibles": bool(e.get("metricas_atribuibles", False)),
            "metricas_observadas": e.get("metricas_disponibles") if isinstance(e.get("metricas_disponibles"), dict) else {},
            "cobertura_metricas": e.get("cobertura_metricas"),
            "observaciones_historicas": _lista(e.get("observaciones_historicas")),
        })
    plataformas = dict(sorted(Counter(str(e["plataforma"]) for e in confirmadas).items()))
    pendientes = [
        {"url": e.get("url"), "estado": e.get("estado_emm") or e.get("estado") or "SIN_DECISION_VIGENTE"}
        for k, e in por_url.items() if k not in decisiones
    ]
    return {
        "version_contrato": VERSION,
        "generado_en": generado_en or datetime.now(timezone.utc).isoformat(),
        "consulta": consulta.strip(),
        "marco": marco,
        "cuerpo_ejecutivo": {
            "resumen": {
                "evidencias_confirmadas_en_corte": len(confirmadas),
                "acreditaciones_vigentes_totales": len(decisiones),
                "distribucion_por_plataforma": plataformas,
                "cobertura": "Publicaciones recuperadas; no representa opinión pública",
            },
            "hallazgos": [
                {"id_evidencia": e["id_evidencia"], "titulo": e["titulo"],
                 "plataforma": e["plataforma"], "relacion_emm": e["relacion_emm"],
                 "territorio_emm": e["territorio_emm"]}
                for e in confirmadas
            ],
            "conclusiones": [],  # Requieren análisis sustentado, no inferencia automática.
        },
        "anexo_tecnico": {
            "metodologia": {"admision": "EMM_DOCUMENTAL_VIGENTE", "unidad": "URL normalizada", "version": VERSION},
            "evidencias_acreditadas": confirmadas,
            "sin_acreditacion_vigente_en_corte": pendientes,
            "auditoria": _lista(auditoria),
            "limitaciones": [
                "Las métricas observadas no implican autoría ni atribución.",
                "Ausencia de métrica significa N/D, nunca cero.",
                "Los registros sin recuperación en este corte no se cuentan como publicaciones recuperadas.",
                "Las observaciones históricas solo aparecen si la fuente las aporta explícitamente.",
            ],
        },
    }
