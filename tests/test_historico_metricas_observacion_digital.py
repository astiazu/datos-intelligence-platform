from datetime import datetime, timezone
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from app.services.historico_metricas_observacion_digital_service import HistoricoMetricasObservacionDigitalService


@pytest.fixture
def db():
    engine = create_engine('sqlite+pysqlite:///:memory:')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE publicaciones_digitales_observadas (id CHAR(32) PRIMARY KEY, observacion_digital_id CHAR(32), url_canonica TEXT)'))
        c.execute(text('CREATE TABLE ejecuciones_observacion_digital (id CHAR(32) PRIMARY KEY, observacion_digital_id CHAR(32), numero_corte INTEGER, estado TEXT)'))
        c.execute(text('CREATE TABLE metricas_publicacion_digital (id CHAR(32) PRIMARY KEY, publicacion_id CHAR(32), ejecucion_id CHAR(32), observado_en DATETIME, reacciones BIGINT, comentarios_informados BIGINT, compartidos BIGINT, vistas BIGINT)'))
    with Session(engine) as session:
        yield session
    engine.dispose()


def agregar(db, obs, pub, corte, *, reacciones=None, comentarios=None):
    eid, mid = uuid4(), uuid4()
    db.execute(text('INSERT INTO ejecuciones_observacion_digital VALUES (:id,:obs,:corte,:estado)'), dict(id=eid.hex,obs=obs.hex,corte=corte,estado='FINALIZADA'))
    db.execute(text('INSERT INTO metricas_publicacion_digital VALUES (:id,:pub,:ej,:fecha,:r,:c,NULL,NULL)'), dict(id=mid.hex,pub=pub.hex,ej=eid.hex,fecha='2026-10-10 12:00:00',r=reacciones,c=comentarios))


def publicacion(db, obs):
    pub=uuid4()
    db.execute(text('INSERT INTO publicaciones_digitales_observadas VALUES (:id,:obs,:url)'),dict(id=pub.hex,obs=obs.hex,url='https://example.org/post'))
    return pub


def test_cortes_consecutivos_y_nulos(db):
    obs=uuid4(); pub=publicacion(db,obs)
    agregar(db,obs,pub,1,reacciones=10,comentarios=0)
    agregar(db,obs,pub,2,reacciones=13)
    serie=HistoricoMetricasObservacionDigitalService().obtener(db,obs)
    assert len(serie)==2
    assert serie[0]['cambios'] is None
    assert serie[1]['cambios']['reacciones']['diferencia']==3
    assert serie[1]['cambios']['comentarios_informados']['diferencia'] is None


def test_no_saltea_cortes(db):
    obs=uuid4();pub=publicacion(db,obs)
    agregar(db,obs,pub,1,reacciones=10)
    agregar(db,obs,pub,3,reacciones=30)
    serie=HistoricoMetricasObservacionDigitalService().obtener(db,obs)
    assert serie[1]['cambios'] is None


def test_aislamiento_entre_observaciones_y_publicaciones(db):
    a,b=uuid4(),uuid4(); p1=publicacion(db,a);p2=publicacion(db,a);p3=publicacion(db,b)
    agregar(db,a,p1,1,reacciones=1);agregar(db,a,p2,1,reacciones=100);agregar(db,b,p3,1,reacciones=999)
    agregar(db,a,p1,2,reacciones=4)
    serie=HistoricoMetricasObservacionDigitalService().obtener(db,a,p1)
    assert len(serie)==2 and serie[1]['cambios']['reacciones']['diferencia']==3
    assert all(s['publicacion_id']==str(p1) for s in serie)


def test_no_modifica_bd(db):
    obs=uuid4();pub=publicacion(db,obs);agregar(db,obs,pub,1,reacciones=5)
    before=db.execute(text('SELECT COUNT(*) FROM metricas_publicacion_digital')).scalar()
    HistoricoMetricasObservacionDigitalService().obtener(db,obs)
    assert db.execute(text('SELECT COUNT(*) FROM metricas_publicacion_digital')).scalar()==before
