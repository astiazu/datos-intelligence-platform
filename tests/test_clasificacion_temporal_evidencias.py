from datetime import datetime, timezone, timedelta
# Prueba aislada de la función real, sin inicializar FastAPI ni conectar BD.
import ast
from pathlib import Path
ruta = Path(__file__).resolve().parents[1] / "app/api/routes/ejecuciones_observacion_digital.py"
arbol = ast.parse(ruta.read_text(encoding="utf-8"))
funcion = next(n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == "clasificar_temporalidad_evidencia")
namespace = {"datetime": datetime, "timezone": timezone}
exec(compile(ast.Module(body=[funcion], type_ignores=[]), str(ruta), "exec"), namespace)
clasificar_temporalidad_evidencia = namespace["clasificar_temporalidad_evidencia"]

DESDE = datetime(2026, 9, 1, tzinfo=timezone.utc)
HASTA = datetime(2026, 10, 10, tzinfo=timezone.utc)

def test_sin_fecha():
    assert clasificar_temporalidad_evidencia(None, DESDE, HASTA) == ("TEMPORALIDAD_NO_DETERMINADA", False)

def test_antecedente_2021_no_contamina_curva():
    assert clasificar_temporalidad_evidencia(datetime(2021, 6, 1, tzinfo=timezone.utc), DESDE, HASTA) == ("FUERA_PERIODO", False)

def test_dentro_periodo():
    assert clasificar_temporalidad_evidencia(datetime(2026, 9, 15, tzinfo=timezone.utc), DESDE, HASTA) == ("FECHA_IDENTIFICADA", True)

def test_limites_inclusivos():
    assert clasificar_temporalidad_evidencia(DESDE, DESDE, HASTA)[1]
    assert clasificar_temporalidad_evidencia(HASTA, DESDE, HASTA)[1]

def test_fuera_por_fecha_posterior():
    assert clasificar_temporalidad_evidencia(datetime(2026, 10, 11, tzinfo=timezone.utc), DESDE, HASTA) == ("FUERA_PERIODO", False)

def test_fecha_naive_utc_convencion_existente():
    assert clasificar_temporalidad_evidencia(datetime(2026, 9, 15), DESDE, HASTA)[1]

def test_zona_horaria_equivalente():
    fecha = datetime(2026, 8, 31, 21, tzinfo=timezone(timedelta(hours=-3)))
    assert clasificar_temporalidad_evidencia(fecha, DESDE, HASTA)[1]
