"""P4.8.8 16D: prueba aislada de rollback, sin PostgreSQL ni escrituras."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from app.services.transacciones_reinspeccion_documental_service import (
    TransaccionesReinspeccionDocumentalService,
)


def main() -> None:
    intento_id, ejecucion_id, publicacion_id, observacion_id = [uuid4() for _ in range(4)]
    evidencia_id = uuid4()
    intento = SimpleNamespace(
        id=intento_id,
        ejecucion_id=ejecucion_id,
        publicacion_id=publicacion_id,
        estado="INICIADO",
        finalizado_en=None,
    )
    ejecucion = SimpleNamespace(id=ejecucion_id, estado="EN_PROCESO", observacion_digital_id=observacion_id)
    publicacion = SimpleNamespace(
        id=publicacion_id,
        observacion_digital_id=observacion_id,
        plataforma="WEB_PUBLICA",
        tipo_publicacion="DOCUMENTO_WEB",
    )

    db = Mock()
    db.__enter__ = Mock(return_value=db)
    db.__exit__ = Mock(return_value=False)
    db.get.side_effect = [intento, publicacion]
    db.scalar.side_effect = [ejecucion, intento, None]
    factory = Mock(return_value=db)
    service = TransaccionesReinspeccionDocumentalService(session_factory=factory)

    def crear_evidencia(_db, evidencia):
        assert _db is db
        assert evidencia.publicacion_id == publicacion_id
        assert evidencia.ejecucion_id == ejecucion_id
        assert evidencia.tipo == "DOCUMENTO_WEB"
        assert evidencia.contenido == "Contenido documental de prueba"
        return SimpleNamespace(id=evidencia_id)

    service.evidencias.crear = Mock(side_effect=crear_evidencia)
    service.intentos.finalizar = Mock(side_effect=RuntimeError("FALLO_CONTROLADO_AUDITORIA"))

    try:
        service.incorporar_y_finalizar(
            intento_id=intento_id,
            contenido="Contenido documental de prueba",
            estado_comparacion="SIN_CAMBIOS",
            evidencia_anterior_id=None,
            hash_anterior=None,
            hash_actual="0" * 64,
        )
    except RuntimeError as exc:
        assert str(exc) == "FALLO_CONTROLADO_AUDITORIA", f"Error inesperado: {exc}"
    else:
        raise AssertionError("La falla controlada no se propagó")

    service.evidencias.crear.assert_called_once()
    service.intentos.finalizar.assert_called_once()
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
    assert service.intentos.finalizar.call_args.kwargs["evidencia_nueva_id"] == evidencia_id

    print("FALLA_INYECTADA: FALLO_CONTROLADO_AUDITORIA")
    print("EVIDENCIA_PREPARADA: SI")
    print("AUDITORIA_FINALIZADA: NO (falla simulada)")
    print("ROLLBACK_INVOCADO: 1")
    print("COMMIT_INVOCADO: 0")
    print("VALIDACION_16D_UNITARIA: SUPERADA")
    print("ALCANCE: mocks; no comprueba rollback efectivo en PostgreSQL")
    print("SIN_ESCRITURAS: no se abrió conexión a PostgreSQL")


if __name__ == "__main__":
    main()
