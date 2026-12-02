"""Puente seguro entre DATOS (.venv) y GLiNER (.venv_gliner)."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess


def evaluar_lote_gliner(marco: dict, documentos: list[dict], *, timeout: int = 240) -> dict:
    raiz = Path(__file__).resolve().parents[2]
    interprete = raiz / '.venv_gliner' / 'Scripts' / 'python.exe'
    worker = raiz / 'app' / 'laboratorio' / 'gliner_youtube_worker.py'
    if not interprete.is_file() or not worker.is_file():
        return {'estado': 'NO_CONFIGURADO', 'resultados': [], 'total_solicitado': len(documentos)}
    if not documentos:
        return {'estado': 'SIN_DOCUMENTOS', 'resultados': [], 'total_solicitado': 0}
    payload = json.dumps({'marco': marco, 'documentos': documentos}, ensure_ascii=False)
    try:
        proceso = subprocess.run(
            [str(interprete), '-X', 'utf8', str(worker)], input=payload,
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=timeout, cwd=str(raiz), check=False)
    except subprocess.TimeoutExpired:
        return {'estado': 'TIMEOUT', 'resultados': [], 'total_solicitado': len(documentos)}
    except OSError as exc:
        return {'estado': 'ERROR_PROCESO', 'error_tipo': type(exc).__name__,
                'resultados': [], 'total_solicitado': len(documentos)}
    if proceso.returncode != 0:
        return {'estado': 'ERROR_PROCESO', 'codigo_salida': proceso.returncode,
                'resultados': [], 'total_solicitado': len(documentos)}
    try:
        salida = json.loads(proceso.stdout)
        resultados = salida['resultados']
        if not isinstance(resultados, list) or len(resultados) != len(documentos):
            raise ValueError('Cantidad de resultados inválida')
        ids = [str(r.get('id')) for r in resultados]
        if len(set(ids)) != len(ids) or set(ids) != {str(d['id']) for d in documentos}:
            raise ValueError('Identificadores de resultados inválidos')
    except (ValueError, KeyError, TypeError):
        return {'estado': 'RESPUESTA_INVALIDA', 'resultados': [],
                'total_solicitado': len(documentos)}
    return {'estado': 'OK', 'resultados': resultados,
            'total_solicitado': len(documentos)}
