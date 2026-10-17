from uuid import uuid4
from unittest.mock import patch
from app.services.historico_metricas_observacion_digital_service import HistoricoMetricasObservacionDigitalService


def snapshot(sha, fecha, reacciones, comentarios, respuestas, identidad="FACEBOOK:123"):
    return {
        "captura_id": sha,
        "identidad_publicacion": identidad,
        "recibida_en": fecha,
        "metricas_interaccion": {
            "fecha_captura": fecha,
            "metricas": {"reacciones": {"estado": "NO_RECUPERADO", "valor": None}},
            "interacciones_por_nivel": {
                "COMENTARIO": {"con_contador": 2, "sin_contador": 1, "reacciones_observadas": comentarios},
                "RESPUESTA": {"con_contador": 1, "sin_contador": 2, "reacciones_observadas": respuestas},
            },
        },
    }


def test_historico_social_orden_y_diferencias():
    a = snapshot("a", "2026-10-14T10:00:00+00:00", None, 573, 110)
    b = snapshot("b", "2026-10-15T10:00:00+00:00", None, 591, 117)
    with patch("app.services.capturas_sociales_service.listar", return_value=[b, a]):
        serie = HistoricoMetricasObservacionDigitalService().obtener_capturas_sociales(uuid4())
    assert [x["captura_id"] for x in serie] == ["a", "b"]
    assert serie[0]["cambios"] is None
    assert serie[1]["comparacion_con_captura"] == "a"
    assert serie[1]["cambios"]["reacciones_comentarios"]["diferencia"] == 18
    assert serie[1]["cambios"]["reacciones_respuestas"]["diferencia"] == 7
    assert serie[1]["cambios"]["reacciones_publicacion"]["diferencia"] is None


def test_no_comparar_publicaciones_distintas():
    a = snapshot("a", "2026-10-14T10:00:00+00:00", None, 10, 3)
    b = snapshot("b", "2026-10-15T10:00:00+00:00", None, 15, 4, "FACEBOOK:999")
    with patch("app.services.capturas_sociales_service.listar", return_value=[a, b]):
        serie = HistoricoMetricasObservacionDigitalService().obtener_capturas_sociales(uuid4())
    assert all(x["cambios"] is None for x in serie)


def test_sin_contadores_no_equivale_a_cero():
    a = snapshot("a", "2026-10-14T10:00:00+00:00", None, 10, 3)
    a["metricas_interaccion"]["interacciones_por_nivel"]["COMENTARIO"]["con_contador"] = 0
    with patch("app.services.capturas_sociales_service.listar", return_value=[a]):
        serie = HistoricoMetricasObservacionDigitalService().obtener_capturas_sociales(uuid4())
    assert serie[0]["metricas"]["reacciones_comentarios"] is None
