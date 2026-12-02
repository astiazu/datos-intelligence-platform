from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies.auth import get_current_user
from app.api.routes import observaciones_digitales_proyecto as routes
from app.core.database import get_db
from app.models.adquisicion_observacion_digital import (
    AdquisicionObservacionDigital,
)
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.schemas.adquisicion_observacion_digital import (
    AdquisicionObservacionDigitalCreate,
)
from app.services.adquisicion_observacion_digital_service import (
    AdquisicionObservacionDigitalService,
)


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(
        f"sqlite+pysqlite:///{tmp_path / 'lc01.sqlite'}",
        connect_args={"check_same_thread": False},
    )
    AdquisicionObservacionDigital.__table__.create(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    yield factory
    engine.dispose()


class ObservacionExistente:
    def obtener_por_id(self, db, observacion_id):
        return object()


def servicio(session_factory):
    instancia = AdquisicionObservacionDigitalService()
    instancia.observaciones = ObservacionExistente()
    return instancia


def datos_externos(**cambios):
    valores = {
        "origen": "IMPORTACION_EXTERNA",
        "fuente": "FUENTE_DOCUMENTAL",
        "inventario_externo_id": "inventario-123",
        "ejecucion_externa_id": "ejecucion-456",
        "periodo_documental_desde": date(2026, 1, 1),
        "periodo_documental_hasta": date(2026, 12, 31),
        "fecha_adquisicion": datetime(2026, 11, 20, 10, tzinfo=timezone.utc),
        "estado_origen": "COMPLETADA",
        "referencia_documental": "archivo://inventario/123",
        "hashes_documentales": {"inventario": "a" * 64},
        "version_marco": "emm-v3",
        "marco_snapshot": {"entidades": ["configurada"]},
    }
    valores.update(cambios)
    return AdquisicionObservacionDigitalCreate(**valores)


def test_crea_y_lee_evento_sin_marcar_evidencia_incorporada(session_factory):
    observacion_id = uuid4()
    app_service = servicio(session_factory)
    with session_factory() as db:
        creado, nueva = app_service.registrar(db, observacion_id, datos_externos())
        assert nueva is True
        assert creado.estado_incorporacion == "NO_INCORPORADA"

    with session_factory() as db:
        leido = app_service.repository.obtener_por_id(db, creado.id)
        assert leido.observacion_digital_id == observacion_id
        assert leido.inventario_externo_id == "inventario-123"
        assert leido.ejecucion_externa_id == "ejecucion-456"
        assert leido.marco_snapshot == {"entidades": ["configurada"]}
        assert leido.hashes_documentales == {"inventario": "a" * 64}
        assert leido.registrada_en is not None
        assert leido.fecha_adquisicion.replace(tzinfo=timezone.utc) == datetime(
            2026, 11, 20, 10, tzinfo=timezone.utc
        )


def test_repeticion_externa_es_idempotente(session_factory):
    observacion_id = uuid4()
    app_service = servicio(session_factory)
    datos = datos_externos()
    with session_factory() as db:
        primero, nueva = app_service.registrar(db, observacion_id, datos)
        segundo, creada_de_nuevo = app_service.registrar(db, observacion_id, datos)
        total = db.scalar(
            select(func.count()).select_from(AdquisicionObservacionDigital)
        )

    assert nueva is True
    assert creada_de_nuevo is False
    assert segundo.id == primero.id
    assert total == 1


def test_hash_distinto_para_misma_identidad_es_conflicto(session_factory):
    app_service = servicio(session_factory)
    observacion_id = uuid4()
    with session_factory() as db:
        app_service.registrar(db, observacion_id, datos_externos())
        with pytest.raises(HTTPException) as error:
            app_service.registrar(
                db,
                observacion_id,
                datos_externos(hashes_documentales={"inventario": "b" * 64}),
            )
    assert error.value.status_code == 409


def test_restriccion_sql_garantiza_unicidad_por_observacion(session_factory):
    observacion_id = uuid4()
    app_service = servicio(session_factory)
    with session_factory() as db:
        evento, _ = app_service.registrar(db, observacion_id, datos_externos())
        duplicado = AdquisicionObservacionDigital(
            observacion_digital_id=observacion_id,
            origen=evento.origen,
            fuente=evento.fuente,
            identidad_operacion=evento.identidad_operacion,
            clave_idempotencia=evento.clave_idempotencia,
            estado_incorporacion="NO_INCORPORADA",
        )
        db.add(duplicado)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


class RepoEnCarrera:
    def __init__(self, existente):
        self.existente = existente
        self.lecturas = 0

    def obtener_por_clave(self, db, observacion_id, clave):
        self.lecturas += 1
        return None if self.lecturas == 1 else self.existente

    def crear(self, db, adquisicion):
        raise IntegrityError("insert", {}, RuntimeError("unique conflict"))


def test_conflicto_concurrente_relee_y_reutiliza_registro(session_factory):
    app_service = servicio(session_factory)
    observacion_id = uuid4()
    datos = datos_externos()
    identidad, clave = app_service._clave_idempotencia(datos)
    existente = AdquisicionObservacionDigital(
        id=uuid4(),
        observacion_digital_id=observacion_id,
        origen=datos.origen,
        fuente=datos.fuente,
        identidad_operacion=identidad,
        clave_idempotencia=clave,
        inventario_externo_id=datos.inventario_externo_id,
        ejecucion_externa_id=datos.ejecucion_externa_id,
        periodo_documental_desde=datos.periodo_documental_desde,
        periodo_documental_hasta=datos.periodo_documental_hasta,
        fecha_adquisicion=datos.fecha_adquisicion,
        estado_origen=datos.estado_origen,
        estado_incorporacion="NO_INCORPORADA",
        referencia_documental=datos.referencia_documental,
        hashes_documentales=datos.hashes_documentales,
        version_marco=datos.version_marco,
        marco_snapshot=datos.marco_snapshot,
    )
    app_service.repository = RepoEnCarrera(existente)

    with session_factory() as db:
        resultado, creada = app_service.registrar(db, observacion_id, datos)

    assert resultado.id == existente.id
    assert creada is False


def cliente_api(
    monkeypatch,
    *,
    observacion_id,
    cliente_id,
    usuario_cliente,
    usuario_rol,
):
    app = FastAPI()
    app.include_router(routes.router)
    usuario = SimpleNamespace(
        id=uuid4(),
        cliente_id=usuario_cliente,
        rol=usuario_rol,
    )
    observacion = SimpleNamespace(
        proyecto=SimpleNamespace(cliente_id=cliente_id)
    )
    monkeypatch.setattr(
        routes.service.repository,
        "obtener_por_id",
        lambda db, oid: observacion if oid == observacion_id else None,
    )

    def verificar(db, actual, requerido, roles_permitidos=None):
        if actual.cliente_id != requerido:
            raise HTTPException(status_code=403, detail="Sin acceso al cliente")
        if roles_permitidos and actual.rol not in roles_permitidos:
            raise HTTPException(status_code=403, detail="Rol sin permiso de escritura")

    monkeypatch.setattr(routes, "verificar_acceso_cliente", verificar)
    app.dependency_overrides[get_db] = lambda: object()
    app.dependency_overrides[get_current_user] = lambda: usuario
    return TestClient(app), usuario


def test_api_autentica_autoriza_y_aisla_por_cliente(monkeypatch):
    observacion_id = uuid4()
    cliente_id = uuid4()
    client, usuario = cliente_api(
        monkeypatch,
        observacion_id=observacion_id,
        cliente_id=cliente_id,
        usuario_cliente=cliente_id,
        usuario_rol="OPERADOR",
    )
    obs_id = observacion_id

    registro = SimpleNamespace(
        id=uuid4(),
        observacion_digital_id=obs_id,
        origen="BUSQUEDA",
        fuente="PROVEEDOR",
        identidad_operacion="op-1",
        inventario_externo_id=None,
        ejecucion_externa_id=None,
        periodo_documental_desde=None,
        periodo_documental_hasta=None,
        fecha_adquisicion=None,
        registrada_en=datetime.now(timezone.utc),
        estado_origen=None,
        estado_incorporacion="NO_INCORPORADA",
        referencia_documental=None,
        hashes_documentales=None,
        version_marco=None,
        marco_snapshot=None,
    )
    monkeypatch.setattr(
        routes.adquisicion_service,
        "registrar",
        lambda db, oid, data: (registro, True),
    )
    monkeypatch.setattr(
        routes.adquisicion_service,
        "listar",
        lambda db, oid: [registro],
    )

    payload = {
        "origen": "BUSQUEDA",
        "fuente": "PROVEEDOR",
        "identidad_operacion": "op-1",
    }
    path = f"/observaciones-digitales-proyecto/{obs_id}/adquisiciones"
    creada = client.post(path, json=payload)
    leida = client.get(path)

    assert creada.status_code == 201
    assert creada.json()["adquisicion"]["estado_incorporacion"] == "NO_INCORPORADA"
    assert leida.status_code == 200
    assert len(leida.json()) == 1

    usuario.rol = "LECTOR"
    escritura_sin_rol = client.post(path, json=payload)
    lectura_con_rol = client.get(path)
    assert escritura_sin_rol.status_code == 403
    assert lectura_con_rol.status_code == 200

    usuario.cliente_id = uuid4()
    denegada = client.post(path, json=payload)
    lectura_ajena = client.get(path)
    assert denegada.status_code == 403
    assert lectura_ajena.status_code == 403


def test_api_requiere_autenticacion():
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_db] = lambda: object()
    client = TestClient(app)

    respuesta = client.get(
        f"/observaciones-digitales-proyecto/{uuid4()}/adquisiciones"
    )

    assert respuesta.status_code == 401
