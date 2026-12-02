"""Historial append-only de evaluaciones de Búsqueda Digital (sin IA)."""
from __future__ import annotations
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

BASE = Path(__file__).resolve().parents[2] / "storage" / "busqueda_digital" / "evaluaciones"

def registrar_evaluaciones(consulta: str, marco: dict, evaluaciones: list[dict]) -> dict:
    """Escribe un evento por evaluación, sin sobrescribir eventos anteriores."""
    if not evaluaciones:
        return {"registradas": 0}
    BASE.mkdir(parents=True, exist_ok=True)
    clave = hashlib.sha256(consulta.strip().casefold().encode("utf-8")).hexdigest()[:16]
    ruta = BASE / f"evaluaciones_{clave}.jsonl"
    ejecucion = uuid4().hex
    marco_hash = hashlib.sha256(json.dumps(marco, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    ahora = datetime.now(timezone.utc).isoformat()
    # Una escritura por ejecución, protegida contra entrelazado entre hilos locales.
    payload = "".join(json.dumps({
        "version": 1, "evaluacion_id": uuid4().hex, "ejecucion_id": ejecucion,
        "registrado_en": ahora, "consulta": consulta, "marco_hash": marco_hash,
        **evaluacion,
    }, ensure_ascii=False, default=str) + "\n" for evaluacion in evaluaciones)
    fd = os.open(ruta, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
    try:
        os.write(fd, payload.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    return {"registradas": len(evaluaciones), "ejecucion_id": ejecucion}
