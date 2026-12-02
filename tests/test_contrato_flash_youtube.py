"""Contrato del índice externo + complemento YouTube, sin red ni escritura histórica."""
from copy import deepcopy

from app.api.routes import busqueda_digital as ruta
from app.services import coordinador_recuperacion_digital as modulo_coordinador
from app.services import integracion_youtube_indice as modulo_youtube


def test_indice_inmutable_y_complemento_persistido(monkeypatch, tmp_path):
    inventario_id = 'a' * 24
    consulta = 'Persona Ejemplo ; actividad cultural ; Cordoba, Argentina'
    periodo = {'desde': '2026-01-01', 'hasta': '2026-12-31'}
    preparado = {
        'inventario_id': inventario_id,
        'marco': {'consulta': consulta, 'periodo': periodo},
        'unidades': [{'unidad_id': str(i)} for i in range(28)],
        'incidencias': [],
    }
    originales = [
        {'url': f'https://ejemplo.org/publicacion/{i}', 'unidad_id': str(i),
         'estado_recuperacion': 'NUEVOS', 'documento_evaluado': {'titulo': f'Publicacion {i}'}}
        for i in range(28)
    ]
    class CoordinadorFalso:
        def ejecutar(self, consulta_recibida, **kwargs):
            assert consulta_recibida == consulta
            assert kwargs['periodo'] == periodo
            assert kwargs['persistir_evidencias_externas'] is False
            return {'evidencias_indice_flash': deepcopy(originales),
                    'evidencias': deepcopy(originales),
                    'evidencias_informe_flash': [], 'informe_flash': {}}
    monkeypatch.setattr(modulo_coordinador, 'CoordinadorRecuperacionDigital', CoordinadorFalso)
    monkeypatch.setattr(ruta, '_conservar_metricas_historicas_indice', lambda *args: None)
    monkeypatch.setattr(ruta, '_construir_informe_final_desde_coordinacion', lambda *args: {})
    monkeypatch.setattr(ruta, 'marco_operativo', lambda _: {})
    archivos = []
    def archivar(respuesta):
        archivos.append(deepcopy(respuesta))
        return {'ejecucion_id': f'ejecucion-{len(archivos)}', 'guardado_en': f'corte-{len(archivos)}'}
    monkeypatch.setattr(ruta, '_archivar_ejecucion_indice_externo', archivar)
    llamadas = []
    video_id = 'AbCdEf12345'
    def complementar(consulta_recibida, periodo_recibido, anteriores, urls_indice):
        llamadas.append(deepcopy(anteriores))
        assert consulta_recibida == consulta
        assert periodo_recibido == periodo
        assert len(urls_indice) == 28
        assert all(url.startswith('https://ejemplo.org/') for url in urls_indice)
        if anteriores:
            return {'evidencias': deepcopy(anteriores), 'diagnostico': {'estado': 'ERROR_DESCUBRIMIENTO'}}
        return {'evidencias': [{
            'url': f'https://www.youtube.com/watch?v={video_id}',
            'identificador_tecnico': video_id, 'plataforma': 'YOUTUBE',
            'admision_informe_flash': {'admitido_preliminarmente': True},
            'datos': {'visualizaciones': 120, 'interacciones_recuperadas': [
                {'identificador': 'comentario-1', 'texto': 'Comentario de prueba'}]},
        }], 'diagnostico': {'estado': 'COMPLETA'}}
    monkeypatch.setattr(modulo_youtube, 'complementar_youtube', complementar)
    exportacion = {'csv_coordinador': str(tmp_path / 'original.csv'),
                   'json_auditoria': str(tmp_path / 'original.json')}
    primera = ruta._ejecutar_indice_preparado(
        preparado, exportacion, actualizar=True, youtube_previas=[])
    assert primera['informe_flash_indice']['total_indice'] == 28
    assert len(primera['informe_flash_indice']['evidencias']) == 28
    assert len(primera['informe_flash_indice']['evidencias_youtube_complementarias']) == 1
    assert len(primera['coordinacion']['evidencias_indice_flash']) == 28
    assert len(primera['coordinacion']['evidencias_informe_flash']) == 1
    assert len(archivos) == 1

    segunda = ruta._ejecutar_indice_preparado(
        preparado, exportacion, actualizar=True,
        youtube_previas=primera['informe_flash_indice']['evidencias_youtube_complementarias'])
    assert len(segunda['informe_flash_indice']['evidencias']) == 28
    assert len(segunda['informe_flash_indice']['evidencias_youtube_complementarias']) == 1
    assert segunda['informe_flash_indice']['diagnostico_youtube_complementario']['estado'] == 'ERROR_DESCUBRIMIENTO'
    assert segunda['coordinacion']['evidencias_informe_flash'][0]['datos']['visualizaciones'] == 120
    assert len(archivos) == 2
    assert len(llamadas) == 2
    assert llamadas[0] == []
    assert len(llamadas[1]) == 1
    assert archivos[0]['informe_flash_indice']['evidencias_youtube_complementarias'][0]['datos']['visualizaciones'] == 120
