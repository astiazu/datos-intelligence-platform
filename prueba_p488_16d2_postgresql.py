"""P4.8.8 16D.2: rollback REAL en PostgreSQL, sin escrituras persistentes.

Usa una transaccion exterior y SAVEPOINT de SQLAlchemy para que la
prueba completa (incluidos corte e intento temporales) se revierta.
No hace HTTP ni toca la observacion O4.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import SessionLocal
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.evidencia_digital import EvidenciaDigital
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental
from app.services.transacciones_reinspeccion_documental_service import TransaccionesReinspeccionDocumentalService

OBS = UUID('1287c902-1eaf-4cd0-adcd-84839851ea95')
PUB = UUID('0a2a1b62-7fa0-42a9-9761-191c90b3bf8f')
O4 = UUID('8fd32b52-d668-48ef-9146-678c382a12aa')

class FallaControlada(Exception):
    pass

# Obtiene el motor REAL configurado por la aplicacion; no crea bases de datos.
engine = SessionLocal.kw['bind']
if engine is None or engine.dialect.name != 'postgresql':
    raise SystemExit('ABORTADO: se requiere PostgreSQL real configurado en SessionLocal.')

with engine.connect() as conexion:
    exterior = conexion.begin()
    try:
        fabrica = sessionmaker(bind=conexion, join_transaction_mode='create_savepoint', expire_on_commit=False)
        with fabrica() as db:
            obs = db.get(ObservacionDigitalProyecto, OBS)
            pub = db.get(PublicacionDigitalObservada, PUB)
            ultimo = db.scalar(select(func.max(EjecucionObservacionDigital.numero_corte)).where(
                EjecucionObservacionDigital.observacion_digital_id == OBS))
            if (OBS == O4 or obs is None or obs.nombre != 'PILOTO AISLADO P4.8.8'
                    or pub is None or pub.observacion_digital_id != OBS
                    or pub.plataforma != 'WEB_PUBLICA' or pub.tipo_publicacion != 'DOCUMENTO_WEB'
                    or ultimo != 4):
                raise ValueError('Precondiciones del piloto no satisfechas; no se hizo ninguna escritura.')
            print('PILOTO_VERIFICADO:', OBS, 'ultimo_corte=', ultimo)
            ahora = datetime.now(timezone.utc)
            corte_id, intento_id = uuid4(), uuid4()
            db.add(EjecucionObservacionDigital(
                id=corte_id, observacion_digital_id=OBS, numero_corte=5,
                fecha_desde=ahora-timedelta(minutes=1), fecha_hasta=ahora,
                estado='EN_PROCESO', marco_snapshot={'tipo': 'PRUEBA_ROLLBACK_16D2'},
                identidad_snapshot=[], iniciada_en=ahora,
            ))
            db.flush()
            db.add(IntentoReinspeccionDocumental(
                id=intento_id, ejecucion_id=corte_id, publicacion_id=PUB,
                numero_intento=1, estado='INICIADO',
                estado_recuperacion='NO_INTENTADA', estado_comparacion='NO_APLICA',
                estado_incorporacion='NO_EVALUADA', url_solicitada=pub.url_canonica,
                iniciado_en=ahora,
            ))
            db.commit()  # Confirma SOLO el SAVEPOINT, no la transaccion exterior.
        print('DATOS_TEMPORALES_EN_TRANSACCION: corte_5=', corte_id, 'intento=', intento_id)

        servicio = TransaccionesReinspeccionDocumentalService(session_factory=fabrica)
        original = servicio.intentos.finalizar
        def fallar_despues_de_insertar(*args, **kwargs):
            # El repositorio de evidencias ya hizo flush antes de esta llamada.
            raise FallaControlada('FALLO_CONTROLADO_AUDITORIA_PG')
        servicio.intentos.finalizar = fallar_despues_de_insertar
        try:
            try:
                servicio.incorporar_y_finalizar(
                    intento_id=intento_id,
                    contenido='DOCUMENTO DE PRUEBA TRANSACCIONAL 16D2',
                    estado_comparacion='SIN_BASE_COMPARABLE',
                    evidencia_anterior_id=None, hash_anterior=None, hash_actual=None,
                )
            except FallaControlada as exc:
                print('FALLA_INYECTADA:', exc)
            else:
                raise AssertionError('No se produjo la falla esperada.')
        finally:
            servicio.intentos.finalizar = original

        with fabrica() as db:
            intento = db.get(IntentoReinspeccionDocumental, intento_id)
            evidencias = db.scalars(select(EvidenciaDigital).where(
                EvidenciaDigital.ejecucion_id == corte_id,
                EvidenciaDigital.publicacion_id == PUB,
                EvidenciaDigital.tipo == 'DOCUMENTO_WEB',
            )).all()
            if intento is None:
                raise AssertionError('Desaparecio el intento inicial de prueba.')
            print('EVIDENCIAS_TRAS_ROLLBACK:', len(evidencias))
            print('INTENTO_TRAS_ROLLBACK:', intento.estado, intento.estado_incorporacion,
                  'evidencia_nueva=', intento.evidencia_nueva_id)
            if (evidencias or intento.estado != 'INICIADO'
                    or intento.estado_incorporacion != 'NO_EVALUADA'
                    or intento.evidencia_nueva_id is not None):
                raise AssertionError('ROLLBACK_INCORRECTO: hay escrituras parciales.')
        print('VALIDACION_16D2_POSTGRESQL: SUPERADA')
    finally:
        exterior.rollback()  # Elimina incluso el corte y el intento de prueba.
        print('TRANSACCION_EXTERIOR_REVERTIDA: sin escrituras persistentes')
