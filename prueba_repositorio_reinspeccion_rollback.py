"""P4.8.8 / 14D.1: prueba real PostgreSQL; siempre ROLLBACK."""
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.proyecto import Proyecto
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental
from app.repositories.intento_reinspeccion_documental_repository import IntentoReinspeccionDocumentalRepository

repo = IntentoReinspeccionDocumentalRepository()
ids = {}
with SessionLocal() as db:
    try:
        proyecto_id = db.scalar(select(Proyecto.id).limit(1))
        if proyecto_id is None:
            raise RuntimeError('No hay proyectos existentes: no se puede preparar la prueba sin crear un proyecto.')
        ahora = datetime.now(timezone.utc)
        obs = ObservacionDigitalProyecto(
            id=uuid4(), proyecto_id=proyecto_id,
            nombre='TEMP PRUEBA ROLLBACK P4.8.8',
            marco_observacion='Marco exclusivamente técnico para prueba transaccional',
            estado='BORRADOR',
        )
        db.add(obs)
        db.flush()
        ejecucion = EjecucionObservacionDigital(
            id=uuid4(), observacion_digital_id=obs.id,
            numero_corte=1, fecha_desde=ahora-timedelta(days=1), fecha_hasta=ahora,
            estado='EN_PROCESO', marco_snapshot={'prueba': True},
            identidad_snapshot=[], iniciada_en=ahora,
        )
        publicacion = PublicacionDigitalObservada(
            id=uuid4(), observacion_digital_id=obs.id,
            plataforma='WEB_PUBLICA', tipo_publicacion='DOCUMENTO_WEB',
            tipo_aparicion='DOCUMENTO_WEB',
            url_canonica='https://ejemplo.test/prueba-rollback-'+str(uuid4()),
        )
        db.add_all([ejecucion, publicacion])
        db.flush()
        ids = {'obs': obs.id, 'ejecucion': ejecucion.id, 'publicacion': publicacion.id}

        intento = repo.iniciar(
            db, ejecucion_id=ejecucion.id, publicacion_id=publicacion.id,
            numero_intento=1, url_solicitada=publicacion.url_canonica,
        )
        ids['intento'] = intento.id
        assert intento.estado == 'INICIADO'
        print('INICIAR_OK')

        try:
            repo.iniciar(db, ejecucion_id=ejecucion.id, publicacion_id=publicacion.id,
                        numero_intento=2, url_solicitada='https://otra.test')
        except ValueError:
            print('URL_INCORRECTA_RECHAZADA_OK')
        else:
            raise AssertionError('No se rechazó URL incorrecta')

        repo.finalizar(
            db, intento_id=intento.id, estado='COMPLETADO',
            estado_recuperacion='RECUPERADA', estado_comparacion='SIN_BASE_COMPARABLE',
            hash_actual='a'*64,
        )
        assert intento.finalizado_en is not None
        print('FINALIZAR_OK')

        encontrados = repo.listar_por_publicacion_y_ejecucion(
            db, publicacion_id=publicacion.id, ejecucion_id=ejecucion.id,
        )
        assert len(encontrados) == 1 and encontrados[0].id == intento.id
        print('CONSULTA_OK')

        try:
            repo.finalizar(db, intento_id=intento.id, estado='COMPLETADO',
                          estado_recuperacion='RECUPERADA')
        except ValueError:
            print('DOBLE_FINALIZACION_RECHAZADA_OK')
        else:
            raise AssertionError('No se rechazó doble finalización')
    finally:
        db.rollback()
        print('ROLLBACK_EJECUTADO')

if ids:
    with SessionLocal() as db:
        assert db.get(ObservacionDigitalProyecto, ids['obs']) is None
        assert db.get(EjecucionObservacionDigital, ids['ejecucion']) is None
        assert db.get(PublicacionDigitalObservada, ids['publicacion']) is None
        assert db.get(IntentoReinspeccionDocumental, ids['intento']) is None
    print('SIN_RESIDUOS_OK')
    print('REPOSITORIO_AUDITORIA_POSTGRES_OK')
