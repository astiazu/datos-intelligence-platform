from app.services.comparacion_metricas_observacion_digital import comparar_metricas, CAMPOS


def test_compatibilidad_cortes():
    assert tuple(comparar_metricas({}, {})) == CAMPOS

def test_contadores_sociales_por_nivel():
    cambios = comparar_metricas(
        {"reacciones_comentarios": 573, "reacciones_respuestas": 110},
        {"reacciones_comentarios": 591, "reacciones_respuestas": 117},
        campos=("reacciones_comentarios", "reacciones_respuestas"),
    )
    assert cambios["reacciones_comentarios"].diferencia == 18
    assert cambios["reacciones_respuestas"].diferencia == 7

def test_ausente_no_es_cero():
    cambio = comparar_metricas({"reacciones_respuestas": None}, {"reacciones_respuestas": 3}, campos=("reacciones_respuestas",))
    assert cambio["reacciones_respuestas"].diferencia is None
