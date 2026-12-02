"""P4.8.8 / 14D.5: prueba aislada, sin PostgreSQL ni HTTP real."""
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock

from app.services.coordinador_reinspeccion_persistente_service import (
    CoordinadorReinspeccionPersistenteService,
)
from app.services.buscador_contexto_provider import DocumentoNoRecuperableError


def escenario(tipo):
    ejecucion_id, observacion_id, publicacion_id, intento_id = (uuid4() for _ in range(4))
    url = "https://example.org/prueba-documental"
    eventos = []
    sesiones = []

    class Sesion:
        def __init__(self):
            self.cerrada = False
        def __enter__(self):
            sesiones.append(self)
            eventos.append("abrir_sesion")
            return self
        def __exit__(self, *args):
            self.cerrada = True
            eventos.append("cerrar_sesion")
        def get(self, modelo, pk):
            assert pk == ejecucion_id
            return SimpleNamespace(estado="EN_PROCESO", observacion_digital_id=observacion_id)

    servicio = CoordinadorReinspeccionPersistenteService(session_factory=Sesion)

    def seleccionar(**kwargs):
        assert kwargs["observacion_digital_id"] == observacion_id
        assert kwargs["limite"] == 1
        return [SimpleNamespace(id=publicacion_id, url_canonica=url)]

    servicio.publicaciones.listar_para_reinspeccion = Mock(side_effect=seleccionar)

    def iniciar(**kwargs):
        eventos.append("iniciar")
        assert kwargs == dict(ejecucion_id=ejecucion_id, publicacion_id=publicacion_id, url_solicitada=url)
        return intento_id

    def finalizar(**kwargs):
        eventos.append("finalizar")
        assert kwargs["intento_id"] == intento_id
        if tipo == "exito":
            assert kwargs["estado"] == "COMPLETADO"
            assert kwargs["estado_recuperacion"] == "RECUPERADA"
            assert kwargs["estado_comparacion"] == "MODIFICADO"
        elif tipo == "no_recuperable":
            assert kwargs["estado"] == "FALLIDO"
            assert kwargs["estado_recuperacion"] == "NO_RECUPERABLE"
            assert kwargs["motivo"]

    servicio.transacciones.iniciar = Mock(side_effect=iniciar)
    servicio.transacciones.finalizar = Mock(side_effect=finalizar)

    def recuperar(url_recibida):
        eventos.append("http")
        assert url_recibida == url
        assert all(s.cerrada for s in sesiones), "HTTP ejecutado con sesión abierta"
        if tipo == "no_recuperable":
            raise DocumentoNoRecuperableError("Documento inaccesible")
        if tipo == "interrupcion":
            raise RuntimeError("Interrupción inesperada simulada")
        return SimpleNamespace(contenido="Documento nuevo", recuperado_en=datetime.now(timezone.utc), url_final=url)

    servicio.buscador.recuperar = Mock(side_effect=recuperar)

    def comparar(**kwargs):
        eventos.append("comparar")
        assert kwargs["publicacion_id"] == publicacion_id
        assert kwargs["ejecucion_actual_id"] == ejecucion_id
        assert kwargs["contenido_actual"] == "Documento nuevo"
        return SimpleNamespace(
            evidencia_anterior_id=None,
            comparacion=SimpleNamespace(estado="MODIFICADO", hash_anterior="a" * 64, hash_actual="b" * 64),
        )

    servicio.comparacion.comparar_con_anterior = Mock(side_effect=comparar)

    if tipo == "interrupcion":
        try:
            servicio.ejecutar(ejecucion_id=ejecucion_id, limite=1)
        except RuntimeError as exc:
            assert str(exc) == "Interrupción inesperada simulada"
        else:
            raise AssertionError("No se propagó la interrupción")
        servicio.transacciones.finalizar.assert_not_called()
        assert eventos.index("iniciar") < eventos.index("http")
        assert all(s.cerrada for s in sesiones)
        print("INTERRUPCION_DEJA_INICIADO_OK")
        return

    lote = servicio.ejecutar(ejecucion_id=ejecucion_id, limite=1)
    assert lote.ejecucion_id == ejecucion_id
    assert len(lote.diagnosticos) == 1
    assert eventos.index("iniciar") < eventos.index("http")
    assert eventos.index("http") < eventos.index("finalizar")
    assert all(s.cerrada for s in sesiones)
    servicio.transacciones.iniciar.assert_called_once()
    servicio.transacciones.finalizar.assert_called_once()
    if tipo == "exito":
        assert eventos.index("http") < eventos.index("comparar") < eventos.index("finalizar")
        assert lote.estadisticas["recuperadas"] == 1
        assert lote.estadisticas["modificadas"] == 1
        assert lote.diagnosticos[0].comparacion == "MODIFICADO"
        print("RECUPERACION_Y_COMPARACION_OK")
    else:
        servicio.comparacion.comparar_con_anterior.assert_not_called()
        assert lote.estadisticas["no_recuperables"] == 1
        assert lote.diagnosticos[0].comparacion == "NO_APLICA"
        print("NO_RECUPERABLE_AUDITADO_OK")
    print("SESIONES_CERRADAS_ANTES_HTTP_OK")
    print("ORDEN_AUDITORIA_OK")


if __name__ == "__main__":
    escenario("exito")
    escenario("no_recuperable")
    escenario("interrupcion")
    print("COORDINADOR_PERSISTENTE_INTEGRACION_MOCK_OK")
