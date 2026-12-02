from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import (
    Column, MetaData, Table, Uuid, create_engine, delete, event, func, select, update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.adquisicion_observacion_digital import AdquisicionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.snapshot_metrica_publicacion_digital import SnapshotMetricaPublicacionDigital
from app.api.dependencies.auth import get_current_user
from app.api.routes import observaciones_digitales_proyecto as routes
from app.core.database import get_db
from app.schemas.snapshot_metrica_publicacion_digital import SnapshotMetricaCreate
from app.services.snapshot_metrica_publicacion_digital_service import SnapshotMetricaPublicacionDigitalService

_metadata_temporal = MetaData()
_observations_temporal = Table(
    "observaciones_digitales_proyecto", _metadata_temporal,
    Column("id", Uuid, primary_key=True),
)


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'lc02.sqlite'}")
    event.listen(engine, "connect", lambda conn, record: conn.execute("PRAGMA foreign_keys=ON"))
    _observations_temporal.create(engine)
    PublicacionDigitalObservada.__table__.create(engine)
    AdquisicionObservacionDigital.__table__.create(engine)
    SnapshotMetricaPublicacionDigital.__table__.create(engine)
    with Session(engine) as session:
        observation_id, publication_id, acquisition_id = uuid4(), uuid4(), uuid4()
        session.execute(_observations_temporal.insert().values(id=observation_id))
        session.add_all([
            PublicacionDigitalObservada(
                id=publication_id, observacion_digital_id=observation_id,
                plataforma="TEST", tipo_aparicion="MENCION",
            ),
            AdquisicionObservacionDigital(
                id=acquisition_id, observacion_digital_id=observation_id,
                origen="TEST", fuente="TEST", identidad_operacion="test-op",
                clave_idempotencia="a" * 64,
            ),
        ])
        session.commit()
        yield session, observation_id, publication_id, acquisition_id
    engine.dispose()


def payload(identity="capture:abc", value=0):
    return SnapshotMetricaCreate(
        identidad_lectura=identity,
        indicadores={
            "indicador-configurado": {
                "valor": value,
                "estado": "OBSERVADO",
                "fuente": "fuente-original",
                "fecha_observada": "2026-11-23T10:00:00Z",
                "procedencia": {"referencia": "documento#campo"},
            },
            "campo-no-recuperado": {"estado": "AUSENTE"},
            "campo-fallido": {"estado": "RECUPERACION_FALLIDA"},
        },
        fecha_observada=datetime(2026, 11, 23, 10, tzinfo=timezone.utc),
        fecha_recuperada=datetime(2026, 11, 23, 10, 1, tzinfo=timezone.utc),
        fuente="fuente-original",
        referencias_documentales=[{"uri": "archivo://original/hash"}],
    )


def test_acepta_cero_y_estados_distintos(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    snapshot, created = service.registrar(session, obs, pub, acquisition, payload())
    assert created is True
    assert snapshot.indicadores["indicador-configurado"]["valor"] == 0
    assert {v["estado"] for v in snapshot.indicadores.values()} == {
        "OBSERVADO", "AUSENTE", "RECUPERACION_FALLIDA"
    }
    assert snapshot.fecha_recuperada is not None
    assert snapshot.referencias_documentales == [{"uri": "archivo://original/hash"}]


def test_identidad_repetida_es_idempotente_y_conflicto_se_detecta(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    first, created = service.registrar(session, obs, pub, acquisition, payload())
    repeated, repeated_created = service.registrar(session, obs, pub, acquisition, payload())
    assert created and not repeated_created and repeated.id == first.id
    with pytest.raises(HTTPException) as error:
        service.registrar(session, obs, pub, acquisition, payload(value=1))
    assert error.value.status_code == 409


def test_carrera_de_insercion_relee_el_snapshot_ganador(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    data = payload()
    huella = service._huella(data)
    ganador = SimpleNamespace(huella_contenido=huella, id=uuid4())

    class RepositoryEnCarrera:
        lecturas = 0

        def obtener_por_identidad(self, *args):
            self.lecturas += 1
            return None if self.lecturas == 1 else ganador

        def crear(self, *args):
            raise IntegrityError("insert", {}, RuntimeError("unique conflict"))

    service.repository = RepositoryEnCarrera()
    snapshot, creado = service.registrar(session, obs, pub, acquisition, data)
    assert snapshot is ganador
    assert creado is False


def test_permite_dos_lecturas_de_una_publicacion_en_una_adquisicion(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    service.registrar(session, obs, pub, acquisition, payload("capture:1"))
    service.registrar(session, obs, pub, acquisition, payload("capture:2"))
    assert session.scalar(select(func.count()).select_from(SnapshotMetricaPublicacionDigital)) == 2


def test_rechaza_publicacion_o_adquisicion_de_otra_observacion(db):
    session, obs, pub, acquisition = db
    original = session.get

    def get(model, identity, **kwargs):
        found = original(model, identity, **kwargs)
        if model is AdquisicionObservacionDigital:
            return SimpleNamespace(id=identity, observacion_digital_id=uuid4())
        return found

    session.get = get
    with pytest.raises(HTTPException) as error:
        SnapshotMetricaPublicacionDigitalService().registrar(
            session, obs, pub, acquisition, payload()
        )
    assert error.value.status_code == 404


def test_schema_rechaza_estado_observado_sin_valor():
    with pytest.raises(ValueError):
        SnapshotMetricaCreate(
            identidad_lectura="capture:invalid",
            indicadores={"x": {"estado": "OBSERVADO"}},
        )


def test_schema_exige_referencia_estructurada_para_heredado():
    with pytest.raises(ValueError):
        SnapshotMetricaCreate(
            identidad_lectura="capture:heredado-invalido",
            indicadores={"x": {"estado": "HEREDADO"}},
        )


def test_herencia_valida_copia_medicion_y_procedencia_original(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    source_data = SnapshotMetricaCreate(
        identidad_lectura="capture:origen",
        indicadores={"vistas": {
            "valor": 23, "estado": "OBSERVADO", "fuente": "captura-original",
            "fecha_observada": "2026-11-20T09:30:00Z",
            "procedencia": {"documento": "archivo-1", "campo": "view_count"},
        }},
    )
    source, _ = service.registrar(session, obs, pub, acquisition, source_data)
    inherited = SnapshotMetricaCreate(
        identidad_lectura="capture:heredado",
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(source.id), "indicador": "vistas",
        }}},
    )
    snapshot, created = service.registrar(session, obs, pub, acquisition, inherited)
    value = snapshot.indicadores["vistas"]
    assert created is True
    assert value["estado"] == "HEREDADO"
    assert value["valor"] == 23
    assert value["fuente"] == "captura-original"
    assert value["fecha_observada"] == "2026-11-20T09:30:00Z"
    assert value["procedencia"] == {"documento": "archivo-1", "campo": "view_count"}
    assert value["heredado_de"] == {"snapshot_id": str(source.id), "indicador": "vistas"}


def test_herencia_multinivel_persiste_origen_terminal_y_referencia_inmediata(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    original, _ = service.registrar(session, obs, pub, acquisition, SnapshotMetricaCreate(
        identidad_lectura="capture:original-multinivel",
        indicadores={"me gusta": {
            "valor": 41, "estado": "OBSERVADO", "fuente": "archivo-original",
            "fecha_observada": "2026-11-18T12:00:00Z",
            "fecha_recuperada": "2026-11-18T12:05:00Z",
            "procedencia": {"documento": "original.json", "campo": "likes"},
        }},
    ))
    middle, _ = service.registrar(session, obs, pub, acquisition, SnapshotMetricaCreate(
        identidad_lectura="capture:middle-multinivel",
        indicadores={"me gusta": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(original.id), "indicador": "me gusta",
        }}},
    ))
    final, created = service.registrar(session, obs, pub, acquisition, SnapshotMetricaCreate(
        identidad_lectura="capture:final-multinivel",
        indicadores={"me gusta": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(middle.id), "indicador": "me gusta",
        }}},
    ))
    value = final.indicadores["me gusta"]
    assert created is True
    assert value["estado"] == "HEREDADO"
    assert value["valor"] == 41
    assert value["fecha_observada"] == "2026-11-18T12:00:00Z"
    assert value["fecha_recuperada"] == "2026-11-18T12:05:00Z"
    assert value["procedencia"] == {"documento": "original.json", "campo": "likes"}
    assert value["heredado_de"] == {"snapshot_id": str(original.id), "indicador": "me gusta"}
    assert value["heredado_de_inmediato"] == {"snapshot_id": str(middle.id), "indicador": "me gusta"}


def test_rechaza_referencia_heredada_inexistente_o_indicador_ausente(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    for reference in (
        {"snapshot_id": str(uuid4()), "indicador": "vistas"},
    ):
        data = SnapshotMetricaCreate(
            identidad_lectura="capture:heredado-invalido",
            indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": reference}},
        )
        with pytest.raises(HTTPException) as error:
            service.registrar(session, obs, pub, acquisition, data)
        assert error.value.status_code == 422

    source, _ = service.registrar(session, obs, pub, acquisition, SnapshotMetricaCreate(
        identidad_lectura="capture:sin-indicador",
        indicadores={"comentarios": {"estado": "AUSENTE"}},
    ))
    data = SnapshotMetricaCreate(
        identidad_lectura="capture:indicador-ausente",
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(source.id), "indicador": "vistas",
        }}},
    )
    with pytest.raises(HTTPException) as error:
        service.registrar(session, obs, pub, acquisition, data)
    assert error.value.status_code == 422


def test_rechaza_origen_de_otra_publicacion_y_cadena_circular(db):
    session, obs, pub, acquisition = db
    service = SnapshotMetricaPublicacionDigitalService()
    other_pub = uuid4()
    other_publication = PublicacionDigitalObservada(
        id=other_pub, observacion_digital_id=obs,
        plataforma="TEST", tipo_aparicion="MENCION",
    )
    session.add(other_publication)
    session.flush()
    other = SnapshotMetricaPublicacionDigital(
        id=uuid4(), observacion_digital_id=obs, publicacion_id=other_pub,
        adquisicion_id=acquisition, identidad_lectura="other-source",
        huella_contenido="a" * 64,
        indicadores={"vistas": {"valor": 5, "estado": "OBSERVADO"}},
        registrada_en=datetime.now(timezone.utc),
    )
    session.add(other)
    session.commit()
    cross = SnapshotMetricaCreate(
        identidad_lectura="capture:cross-publication",
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(other.id), "indicador": "vistas",
        }}},
    )
    with pytest.raises(HTTPException) as error:
        service.registrar(session, obs, pub, acquisition, cross)
    assert error.value.status_code == 422

    other_obs_id, other_pub_id, other_acq_id = uuid4(), uuid4(), uuid4()
    session.execute(_observations_temporal.insert().values(id=other_obs_id))
    session.add_all([
        PublicacionDigitalObservada(
            id=other_pub_id, observacion_digital_id=other_obs_id,
            plataforma="TEST", tipo_aparicion="MENCION",
        ),
        AdquisicionObservacionDigital(
            id=other_acq_id, observacion_digital_id=other_obs_id,
            origen="TEST", fuente="TEST", identidad_operacion="other-op",
            clave_idempotencia="b" * 64,
        ),
    ])
    session.flush()
    other_observation = SnapshotMetricaPublicacionDigital(
        id=uuid4(), observacion_digital_id=other_obs_id, publicacion_id=other_pub_id,
        adquisicion_id=other_acq_id, identidad_lectura="other-observation-source",
        huella_contenido="d" * 64,
        indicadores={"vistas": {"valor": 6, "estado": "OBSERVADO"}},
        registrada_en=datetime.now(timezone.utc),
    )
    session.add(other_observation)
    session.commit()
    cross_observation = SnapshotMetricaCreate(
        identidad_lectura="capture:cross-observation",
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(other_observation.id), "indicador": "vistas",
        }}},
    )
    with pytest.raises(HTTPException) as error:
        service.registrar(session, obs, pub, acquisition, cross_observation)
    assert error.value.status_code == 422

    first_id, second_id = uuid4(), uuid4()
    first = SnapshotMetricaPublicacionDigital(
        id=first_id, observacion_digital_id=obs, publicacion_id=pub,
        adquisicion_id=acquisition, identidad_lectura="cycle-1", huella_contenido="b" * 64,
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(second_id), "indicador": "vistas"}}},
        registrada_en=datetime.now(timezone.utc),
    )
    second = SnapshotMetricaPublicacionDigital(
        id=second_id, observacion_digital_id=obs, publicacion_id=pub,
        adquisicion_id=acquisition, identidad_lectura="cycle-2", huella_contenido="c" * 64,
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(first_id), "indicador": "vistas"}}},
        registrada_en=datetime.now(timezone.utc),
    )
    session.add_all([first, second])
    session.commit()
    cycle = SnapshotMetricaCreate(
        identidad_lectura="capture:cycle-entry",
        indicadores={"vistas": {"estado": "HEREDADO", "heredado_de": {
            "snapshot_id": str(first_id), "indicador": "vistas"}}},
    )
    with pytest.raises(HTTPException) as error:
        service.registrar(session, obs, pub, acquisition, cycle)
    assert error.value.status_code == 422


def test_fk_compuestas_rechazan_mezclar_observaciones_en_sql(db):
    session, obs, pub, acquisition = db
    other_obs, other_pub, other_acq = uuid4(), uuid4(), uuid4()
    session.execute(_observations_temporal.insert().values(id=other_obs))
    session.add_all([
        PublicacionDigitalObservada(
            id=other_pub, observacion_digital_id=other_obs,
            plataforma="TEST", tipo_aparicion="MENCION",
        ),
        AdquisicionObservacionDigital(
            id=other_acq, observacion_digital_id=other_obs,
            origen="TEST", fuente="TEST", identidad_operacion="sql-other-op",
            clave_idempotencia="e" * 64,
        ),
    ])
    session.commit()

    combinaciones_invalidas = [
        (pub, other_acq),
        (other_pub, acquisition),
    ]
    for index, (publication_id, acquisition_id) in enumerate(combinaciones_invalidas):
        session.add(SnapshotMetricaPublicacionDigital(
            observacion_digital_id=obs,
            publicacion_id=publication_id,
            adquisicion_id=acquisition_id,
            identidad_lectura=f"invalid-sql-{index}",
            huella_contenido="f" * 64,
            indicadores={"x": {"estado": "AUSENTE"}},
        ))
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


def test_fk_compuestas_restringen_reasignacion_y_borrado_de_padres(db):
    session, obs, pub, acquisition = db
    SnapshotMetricaPublicacionDigitalService().registrar(
        session, obs, pub, acquisition, payload("stable-reference")
    )
    other_obs = uuid4()
    session.execute(_observations_temporal.insert().values(id=other_obs))
    session.commit()

    for statement in (
        update(PublicacionDigitalObservada.__table__)
        .where(PublicacionDigitalObservada.id == pub)
        .values(observacion_digital_id=other_obs),
        update(AdquisicionObservacionDigital.__table__)
        .where(AdquisicionObservacionDigital.id == acquisition)
        .values(observacion_digital_id=other_obs),
        delete(PublicacionDigitalObservada.__table__).where(
            PublicacionDigitalObservada.id == pub
        ),
        delete(AdquisicionObservacionDigital.__table__).where(
            AdquisicionObservacionDigital.id == acquisition
        ),
    ):
        with pytest.raises(IntegrityError):
            session.execute(statement)
            session.flush()
        session.rollback()


def test_migracion_declara_indices_y_triggers_de_integridad():
    from pathlib import Path

    migration = Path(__file__).parents[1] / "alembic/versions/c7d91a4e2f60_crear_snapshots_metricas_longitudinales.py"
    source = migration.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, Sequence[str], None] = "a61f0e2b93c7"' in source
    assert "ix_snap_metricas_observacion_id" in source
    assert "ix_snapshots_metricas_publicacion_digital_publicacion_id" in source
    assert "ix_snapshots_metricas_publicacion_digital_adquisicion_id" in source
    assert "BEFORE UPDATE OR DELETE ON snapshots_metricas_publicacion_digital" in source
    assert '"uq_publicacion_digital_id_observacion"' in source
    assert '"uq_adquisicion_id_observacion"' in source
    assert '"fk_snapshot_publicacion_observacion"' in source
    assert '"fk_snapshot_adquisicion_observacion"' in source
    assert '"fk_snapshot_observacion"' in source
    constraints = {
        fk.name: (tuple(element.parent.name for element in fk.elements),
                  tuple(element.target_fullname for element in fk.elements),
                  fk.onupdate, fk.ondelete)
        for fk in SnapshotMetricaPublicacionDigital.__table__.foreign_key_constraints
    }
    assert constraints["fk_snapshot_publicacion_observacion"] == (
        ("publicacion_id", "observacion_digital_id"),
        ("publicaciones_digitales_observadas.id",
         "publicaciones_digitales_observadas.observacion_digital_id"),
        "RESTRICT", "RESTRICT",
    )
    assert constraints["fk_snapshot_adquisicion_observacion"] == (
        ("adquisicion_id", "observacion_digital_id"),
        ("adquisiciones_observacion_digital.id",
         "adquisiciones_observacion_digital.observacion_digital_id"),
        "RESTRICT", "RESTRICT",
    )


def test_endpoint_exige_autenticacion():
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_db] = lambda: object()
    response = TestClient(app).get(
        f"/observaciones-digitales-proyecto/{uuid4()}/publicaciones/{uuid4()}/snapshots-metricas"
    )
    assert response.status_code == 401


def test_endpoint_rechaza_lector_y_cliente_ajeno(monkeypatch):
    app = FastAPI()
    app.include_router(routes.router)
    observation_id, client_id = uuid4(), uuid4()
    db = object()
    user = SimpleNamespace(id=uuid4(), cliente_id=client_id, rol="LECTOR")
    observation = SimpleNamespace(proyecto=SimpleNamespace(cliente_id=client_id))
    monkeypatch.setattr(routes.service.repository, "obtener_por_id",
                        lambda session, oid: observation if oid == observation_id else None)

    def verify(session, actual, required, roles_permitidos=None):
        if actual.cliente_id != required or (roles_permitidos and actual.rol not in roles_permitidos):
            raise HTTPException(status_code=403, detail="Sin autorización")

    monkeypatch.setattr(routes, "verificar_acceso_cliente", verify)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: user
    client = TestClient(app)
    path = (f"/observaciones-digitales-proyecto/{observation_id}/publicaciones/"
            f"{uuid4()}/adquisiciones/{uuid4()}/snapshots-metricas")
    body = {"identidad_lectura": "capture:x", "indicadores": {"vistas": {"estado": "AUSENTE"}}}
    assert client.post(path, json=body).status_code == 403
    user.rol = "OPERADOR"
    user.cliente_id = uuid4()
    assert client.post(path, json=body).status_code == 403
