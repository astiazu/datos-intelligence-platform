"""Pruebas aisladas del complemento YouTube: sin red ni persistencia."""
from app.services import integracion_youtube_indice as modulo
import pytest


@pytest.fixture(autouse=True)
def simular_gliner(monkeypatch):
    from app.services import puente_gliner_youtube

    def evaluacion_simulada(marco, documentos):
        return {
            "estado": "SIMULADO_TEST",
            "total_solicitado": len(documentos),
            "resultados": [],
        }

    monkeypatch.setattr(
        puente_gliner_youtube,
        "evaluar_lote_gliner",
        evaluacion_simulada,
    )

CONSULTA = 'Persona Ejemplo ; actividad cultural ; Cordoba, Argentina'
PERIODO = {'desde': '2026-01-01', 'hasta': '2026-12-31'}
VIDEO_NUEVO = 'AbCdEf12345'
VIDEO_INDICE = 'XyZ98765432'


class DescubridorFalso:
    def buscar_contextual(self, consulta, **kwargs):
        assert consulta == CONSULTA
        assert kwargs['periodo'] == PERIODO
        return [
            {'url': f'https://www.youtube.com/watch?v={VIDEO_INDICE}'},
            {'url': f'https://youtu.be/{VIDEO_NUEVO}', 'consulta_origen': 'consulta de prueba'},
            {'url': f'https://www.youtube.com/watch?v={VIDEO_NUEVO}'},
        ], {'estado': 'COMPLETA', 'consultas_ejecutadas': 1}


class ExtractorFalso:
    def __init__(self, fecha='2026-06-10', error_comentarios=False,
                 titulo='Actividad cultural de Persona Ejemplo en Cordoba'):
        self.fecha = fecha
        self.titulo = titulo
        self.error_comentarios = error_comentarios
        self.ids_consultados = []

    def obtener_videos(self, ids):
        self.ids_consultados.extend(ids)
        return [{'id': i, 'titulo': self.titulo,
                 'descripcion': 'Registro documental', 'canal': 'Canal de prueba',
                 'canal_id': 'canal123', 'publicado_en': self.fecha,
                 'visualizaciones': 120, 'me_gusta': 8, 'comentarios_informados': 1,
                 'recuperado_en': '2026-11-10T12:00:00Z', 'fuente': 'YOUTUBE_DATA_API_V3'}
                for i in ids]

    def obtener_comentarios(self, video_id):
        if self.error_comentarios:
            from app.services.web.extractor_youtube_publico import ErrorYoutubePublico
            raise ErrorYoutubePublico('fallo simulado')
        return {'comentarios': [{'id': 'comentario1', 'nivel': 'COMENTARIO',
                                 'autor': 'Usuario prueba', 'texto': 'Comentario público',
                                 'publicado_en': '2026-06-11', 'me_gusta': 2}],
                'respuestas': [], 'hilos_recuperados': 1, 'cobertura_completa': True}


def test_deduplicacion_y_comentarios():
    extractor = ExtractorFalso()
    resultado = modulo.complementar_youtube(
        CONSULTA, PERIODO, [], [f'https://youtu.be/{VIDEO_INDICE}'],
        descubridor=DescubridorFalso(), extractor=extractor)
    assert extractor.ids_consultados == [VIDEO_NUEVO]
    assert len(resultado['evidencias']) == 1
    evidencia = resultado['evidencias'][0]
    assert evidencia['identificador_tecnico'] == VIDEO_NUEVO
    assert evidencia['admision_informe_flash']['admitido_preliminarmente'] is True
    assert evidencia['datos']['visualizaciones'] == 120
    assert evidencia['comentarios_texto_recuperado'] == 1
    assert evidencia['datos']['interacciones_recuperadas'][0]['identificador'] == 'comentario1'


def test_fuera_de_periodo_no_se_admite():
    resultado = modulo.complementar_youtube(
        CONSULTA, PERIODO, [], [], descubridor=DescubridorFalso(),
        extractor=ExtractorFalso(fecha='2025-12-31'))
    assert resultado['evidencias']
    assert all(e['evaluacion_documental_v3']['clasificacion'] == 'CANDIDATO_DOCUMENTAL'
               for e in resultado['evidencias'])
    assert all(e['estado_temporal'] == 'FUERA_PERIODO' for e in resultado['evidencias'])
    assert all(not e['admision_informe_flash']['admitido_preliminarmente']
               for e in resultado['evidencias'])


def test_falla_descubrimiento_conserva_evidencia(monkeypatch):
    class DescubridorFallido:
        def buscar_contextual(self, *args, **kwargs):
            raise OSError('sin conexión')
    class ExtractorFallido:
        def obtener_videos(self, ids):
            raise OSError('sin conexión')
    anterior = {'identificador_tecnico': VIDEO_NUEVO,
                'url': f'https://www.youtube.com/watch?v={VIDEO_NUEVO}',
                'datos': {'visualizaciones': 90},
                'admision_informe_flash': {'admitido_preliminarmente': True}}
    resultado = modulo.complementar_youtube(
        CONSULTA, PERIODO, [anterior], [],
        descubridor=DescubridorFallido(), extractor=ExtractorFallido())
    assert len(resultado['evidencias']) == 1
    assert resultado['evidencias'][0]['datos']['visualizaciones'] == 90
    assert resultado['evidencias'][0]['admision_informe_flash']['admitido_preliminarmente'] is True
    assert resultado['diagnostico']['estado'] == 'ERROR_DESCUBRIMIENTO'

def test_youtube_complementario_no_acreditado():
    resultado = modulo.complementar_youtube(
        CONSULTA,
        PERIODO,
        [],
        [],
        descubridor=DescubridorFalso(),
        extractor=ExtractorFalso(titulo='Actividad deportiva de otra persona'),
    )

    assert resultado['evidencias']

    for evidencia in resultado['evidencias']:
        assert evidencia['origen_evidencia'] == 'DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO'
        assert evidencia['admision_informe_flash']['admitido_preliminarmente'] is False
        assert evidencia['estado_acreditacion_flash'] == 'NO_ACREDITADO_O_PENDIENTE'
        assert evidencia['documento_acreditacion'] is None
        assert evidencia['evaluacion_documental_v3']['clasificacion'] == 'REVISION'