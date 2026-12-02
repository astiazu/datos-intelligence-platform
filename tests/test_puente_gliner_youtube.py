"""Pruebas sin cargar modelo ni consumir YouTube API."""
from pathlib import Path
from unittest.mock import patch
import importlib.util

RUTA = Path(__file__).resolve().parents[1] / 'app/services/puente_gliner_youtube.py'
spec = importlib.util.spec_from_file_location('puente_gliner_youtube', RUTA)
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


def test_entorno_ausente_no_revoca():
    with patch.object(Path, 'is_file', return_value=False):
        salida = modulo.evaluar_lote_gliner({}, [{'id': 'abc', 'titulo': 'Título'}])
    assert salida['estado'] == 'NO_CONFIGURADO'
    assert salida['resultados'] == []


def test_respuesta_identificadores_invalidos_no_admitida():
    from subprocess import CompletedProcess
    with patch.object(Path, 'is_file', return_value=True), patch.object(
        modulo.subprocess, 'run', return_value=CompletedProcess([], 0, '{"resultados":[{"id":"otro"}]}', '')
    ):
        salida = modulo.evaluar_lote_gliner({}, [{'id': 'abc', 'titulo': 'Título'}])
    assert salida['estado'] == 'RESPUESTA_INVALIDA'
    assert salida['resultados'] == []


def test_lote_unico():
    from subprocess import CompletedProcess
    with patch.object(Path, 'is_file', return_value=True), patch.object(
        modulo.subprocess, 'run', return_value=CompletedProcess([], 0, '{"resultados":[{"id":"abc","estado":"EXTRAIDO"}]}', '')
    ) as ejecutar:
        salida = modulo.evaluar_lote_gliner({}, [{'id': 'abc', 'titulo': 'Título'}])
    assert salida['estado'] == 'OK'
    ejecutar.assert_called_once()
