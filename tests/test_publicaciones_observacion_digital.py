from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.routes import observaciones_digitales_proyecto as routes
from app.core.database import get_db
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.repositories.publicacion_digital_repository import PublicacionDigitalRepository


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'lf01.sqlite'}")
    PublicacionDigitalObservada.__table__.create(engine)
    session = Session(engine)
    yield session
    session.close()
    engine.dispose()


def agregar_publicacion(db, observacion_id, *, id=None, fecha=None, url=None):
    publicacion = PublicacionDigitalObservada(
        id=id or uuid4(),
        observacion_digital_id=observacion_id,
        plataforma="PLATAFORMA_ORIGEN",
        external_id=None,
        url_canonica=url,
        tipo_aparicion="MENCION",
        primera_observacion_en=fecha or datetime(2026, 1, 1, tzinfo=timezone.utc),
        ultima_observacion_en=fecha or datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    db.add(publicacion)
    db.commit()
    return publicacion


def cliente_api(monkeypatch, db, observation_id, *, client_id=None, user_client_id=None):
    app = FastAPI()
    app.include_router(routes.router)
    cliente = client_id or uuid4()
    usuario = SimpleNamespace(id=uuid4())
    observacion = SimpleNamespace(proyecto=SimpleNamespace(cliente_id=cliente))
    monkeypatch.setattr(
        routes.service.repository,
        "obtener_por_id",
        lambda session, oid: observacion if oid == observation_id else None,
    )

    def verificar(session, actual, requerido, roles_permitidos=None):
        if actual.id != usuario.id or user_client_id != requerido:
            raise HTTPException(status_code=403, detail="Sin acceso al cliente")

    monkeypatch.setattr(routes, "verificar_acceso_cliente", verificar)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: usuario
    return TestClient(app)


def test_lista_solo_publicaciones_de_observacion_y_orden_determinista(monkeypatch, db):
    obs_id, other_obs_id, client_id = uuid4(), uuid4(), uuid4()
    later_id, earlier_id = uuid4(), uuid4()
    agregar_publicacion(
        db, obs_id, id=later_id,
        fecha=datetime(2026, 2, 1, tzinfo=timezone.utc), url="https://example.test/b",
    )
    agregar_publicacion(
        db, obs_id, id=earlier_id,
        fecha=datetime(2026, 1, 1, tzinfo=timezone.utc), url="https://example.test/a",
    )
    agregar_publicacion(
        db, other_obs_id,
        fecha=datetime(2025, 1, 1, tzinfo=timezone.utc), url="https://example.test/other",
    )
    client = cliente_api(
        monkeypatch, db, obs_id, client_id=client_id, user_client_id=client_id
    )

    response = client.get(f"/observaciones-digitales-proyecto/{obs_id}/publicaciones")

    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data] == [str(earlier_id), str(later_id)]
    assert {item["observacion_digital_id"] for item in data} == {str(obs_id)}
    assert data[0]["url_canonica"] == "https://example.test/a"
    assert data[0]["plataforma"] == "PLATAFORMA_ORIGEN"
    assert "metricas" not in data[0]


def test_observacion_sin_publicaciones_devuelve_lista_vacia(monkeypatch, db):
    obs_id, client_id = uuid4(), uuid4()
    client = cliente_api(
        monkeypatch, db, obs_id, client_id=client_id, user_client_id=client_id
    )
    response = client.get(f"/observaciones-digitales-proyecto/{obs_id}/publicaciones")
    assert response.status_code == 200
    assert response.json() == []


def test_listado_exige_autenticacion():
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_db] = lambda: object()
    response = TestClient(app).get(
        f"/observaciones-digitales-proyecto/{uuid4()}/publicaciones"
    )
    assert response.status_code == 401


def test_listado_respeta_aislamiento_del_cliente(monkeypatch, db):
    obs_id, client_id = uuid4(), uuid4()
    agregar_publicacion(db, obs_id, url="https://example.test/private")
    client = cliente_api(
        monkeypatch, db, obs_id,
        client_id=client_id,
        user_client_id=uuid4(),
    )
    response = client.get(f"/observaciones-digitales-proyecto/{obs_id}/publicaciones")
    assert response.status_code == 403


def test_repositorio_filtra_por_observacion(db):
    obs_id, other_obs_id = uuid4(), uuid4()
    publicacion = agregar_publicacion(db, obs_id)
    agregar_publicacion(db, other_obs_id)
    resultados = PublicacionDigitalRepository().listar_por_observacion(db, obs_id)
    assert resultados == [publicacion]
