from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from app.services.transacciones_reinspeccion_documental_service import (
    TransaccionesReinspeccionDocumentalService,
)


def preparar(respuestas):
    db = Mock()
    db.scalar.side_effect = respuestas
    contexto = Mock()
    contexto.__enter__ = Mock(return_value=db)
    contexto.__exit__ = Mock(return_value=False)
    fabrica = Mock(return_value=contexto)
    servicio = TransaccionesReinspeccionDocumentalService(session_factory=fabrica)
    servicio.intentos = Mock()
    return servicio, db


ejecucion_id, publicacion_id, intento_id = uuid4(), uuid4(), uuid4()
url = 'https://ejemplo.test/documento'
ejecucion = SimpleNamespace(id=ejecucion_id, estado='EN_PROCESO')

# Primer intento: max(numero_intento) = None => 1.
servicio, db = preparar([ejecucion, None, None])
servicio.intentos.iniciar.return_value = SimpleNamespace(id=intento_id)
assert servicio.iniciar(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url) == intento_id
assert servicio.intentos.iniciar.call_args.kwargs['numero_intento'] == 1
assert db.commit.call_count == 1 and db.rollback.call_count == 0
print('PRIMER_INTENTO_OK')

# Reintento posterior: max(numero_intento) = 2 => 3.
servicio, db = preparar([ejecucion, None, 2])
servicio.intentos.iniciar.return_value = SimpleNamespace(id=intento_id)
servicio.iniciar(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url)
assert servicio.intentos.iniciar.call_args.kwargs['numero_intento'] == 3
assert db.commit.call_count == 1
print('NUMERACION_CONSECUTIVA_OK')

# No se permite otro intento mientras exista uno INICIADO.
servicio, db = preparar([ejecucion, uuid4()])
try:
    servicio.iniciar(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url)
except ValueError as exc:
    assert 'INICIADO' in str(exc)
else:
    raise AssertionError('Se acepto un intento activo duplicado')
assert db.rollback.call_count == 1 and db.commit.call_count == 0
servicio.intentos.iniciar.assert_not_called()
print('INTENTO_ACTIVO_RECHAZADO_OK')

# Fallo del repositorio: rollback y propagacion de la excepcion.
servicio, db = preparar([ejecucion, None, None])
servicio.intentos.iniciar.side_effect = RuntimeError('Fallo simulado')
try:
    servicio.iniciar(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url)
except RuntimeError:
    pass
else:
    raise AssertionError('No se propago el error')
assert db.rollback.call_count == 1 and db.commit.call_count == 0
print('ROLLBACK_INICIO_OK')

# Finalizacion exitosa: commit independiente.
servicio, db = preparar([intento_id])
servicio.finalizar(
    intento_id=intento_id,
    estado='COMPLETADO',
    estado_recuperacion='RECUPERADA',
    estado_comparacion='SIN_CAMBIOS',
    hash_actual='abc',
)
assert db.commit.call_count == 1 and db.rollback.call_count == 0
assert servicio.intentos.finalizar.call_args.kwargs['estado_incorporacion'] == 'NO_EVALUADA'
print('FINALIZACION_OK')

# Fallo al finalizar: rollback independiente.
servicio, db = preparar([intento_id])
servicio.intentos.finalizar.side_effect = ValueError('Transicion invalida')
try:
    servicio.finalizar(intento_id=intento_id, estado='FALLIDO', estado_recuperacion='NO_RECUPERABLE')
except ValueError:
    pass
else:
    raise AssertionError('No se propago el error de finalizacion')
assert db.rollback.call_count == 1 and db.commit.call_count == 0
print('ROLLBACK_FINALIZACION_OK')

# La forma de los SELECT debe incluir FOR UPDATE donde corresponde.
servicio, db = preparar([ejecucion, None, None])
servicio.intentos.iniciar.return_value = SimpleNamespace(id=intento_id)
servicio.iniciar(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url)
primer_select = db.scalar.call_args_list[0].args[0]
assert primer_select._for_update_arg is not None
servicio, db = preparar([intento_id])
servicio.finalizar(intento_id=intento_id, estado='FALLIDO', estado_recuperacion='NO_RECUPERABLE')
assert db.scalar.call_args.args[0]._for_update_arg is not None
print('BLOQUEOS_SOLICITADOS_OK')
print('TRANSACCIONES_REINSPECCION_MOCK_OK')
