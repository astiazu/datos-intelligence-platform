from app.services.comparacion_metricas_observacion_digital import comparar_metricas


def test_no_observado_no_es_cero():
    resultado = comparar_metricas({"reacciones": 10}, {})
    assert resultado["reacciones"].diferencia is None
    assert resultado["reacciones"].estado == "SIN_COMPARACION"


def test_cero_observado_es_valido():
    resultado = comparar_metricas({"comentarios_informados": 0}, {"comentarios_informados": 3})
    assert resultado["comentarios_informados"].diferencia == 3


def test_disminucion_no_equivale_a_eliminacion():
    resultado = comparar_metricas({"vistas": 100}, {"vistas": 80})
    assert resultado["vistas"].diferencia == -20
    assert resultado["vistas"].estado == "CAMBIO_OBSERVADO"


def test_rechaza_metricas_negativas():
    try:
        comparar_metricas({}, {"reacciones": -1})
    except ValueError:
        pass
    else:
        raise AssertionError("Debió rechazar el valor negativo")
