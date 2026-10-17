"""Piloto P4.8.8: evidencia documental real y comparación en corte posterior.

Sin --confirmar: solo preflight de lectura. Con --confirmar: escrituras
permanentes exclusivamente en la observación piloto indicada.
"""
import argparse
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import func, select
from app.core.database import SessionLocal
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.evidencia_digital import EvidenciaDigital
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental
from app.services.buscador_contexto_web import BuscadorContextoWeb
from app.services.persistencia_adquisicion_obs_digital_service import (
    DocumentoAdquirido, PersistenciaAdquisicionObsDigitalService,
)
from app.services.coordinador_reinspeccion_persistente_service import (
    CoordinadorReinspeccionPersistenteService,
)

OBS = UUID('1287c902-1eaf-4cd0-adcd-84839851ea95')
EJEC_1 = UUID('0a532c2a-67f6-45e8-9f55-52ed2ba751be')
PUB = UUID('0a2a1b62-7fa0-42a9-9761-191c90b3bf8f')
O4 = UUID('8fd32b52-d668-48ef-9146-678c382a12aa')

p = argparse.ArgumentParser()
p.add_argument('--confirmar', action='store_true')
a = p.parse_args()

# Preflight estricto: solo el piloto conocido, un corte, una publicación.
with SessionLocal() as db:
    obs = db.get(ObservacionDigitalProyecto, OBS)
    ej1 = db.get(EjecucionObservacionDigital, EJEC_1)
    pub = db.get(PublicacionDigitalObservada, PUB)
    if OBS == O4 or obs is None or obs.nombre != 'PILOTO AISLADO P4.8.8':
        raise SystemExit('ABORTADO: observación piloto no reconocida.')
    if ej1 is None or ej1.observacion_digital_id != OBS or ej1.numero_corte != 1:
        raise SystemExit('ABORTADO: corte 1 no coincide con el piloto.')
    if pub is None or pub.observacion_digital_id != OBS or not pub.url_canonica:
        raise SystemExit('ABORTADO: publicación piloto no coincide.')
    n_ejec = db.scalar(select(func.count()).select_from(EjecucionObservacionDigital).where(
        EjecucionObservacionDigital.observacion_digital_id == OBS))
    n_pub = db.scalar(select(func.count()).select_from(PublicacionDigitalObservada).where(
        PublicacionDigitalObservada.observacion_digital_id == OBS))
    n_evid = db.scalar(select(func.count()).select_from(EvidenciaDigital).where(
        EvidenciaDigital.publicacion_id == PUB))
    if (n_ejec, n_pub, n_evid) != (1, 1, 0):
        raise SystemExit(f'ABORTADO: piloto ya modificado (cortes={n_ejec}, publicaciones={n_pub}, evidencias={n_evid}).')
    url = pub.url_canonica
    print('PILOTO_VERIFICADO:', OBS)
    print('URL:', url)
    print('CORTE_1:', EJEC_1, 'estado=', ej1.estado)
    print('CORTES:', n_ejec, 'PUBLICACIONES:', n_pub, 'EVIDENCIAS:', n_evid)

if not a.confirmar:
    print('SIN_ESCRITURAS: ejecutar con --confirmar para recuperar y comparar.')
    raise SystemExit(0)

# HTTP fuera de toda sesión y transacción de escritura.
print('RECUPERANDO_REFERENCIA_HTTP...')
documento = BuscadorContextoWeb().recuperar(url)
contenido = documento.contenido
if not contenido or not contenido.strip():
    raise SystemExit('ABORTADO: recuperación sin contenido documental.')
print('REFERENCIA_RECUPERADA: caracteres=', len(contenido))

# Incorporación atómica de evidencia del corte 2; no modificar corte 1.
ahora = datetime.now(timezone.utc)
ej2_id = uuid4()
with SessionLocal() as db:
    try:
        # Revalidar condiciones bajo bloqueo de la observación.
        db.scalar(select(ObservacionDigitalProyecto.id).where(
            ObservacionDigitalProyecto.id == OBS).with_for_update())
        max_corte = db.scalar(select(func.max(EjecucionObservacionDigital.numero_corte)).where(
            EjecucionObservacionDigital.observacion_digital_id == OBS))
        if max_corte != 1:
            raise ValueError('Otro proceso agregó cortes; se aborta.')
        ej2 = EjecucionObservacionDigital(
            id=ej2_id, observacion_digital_id=OBS, numero_corte=2,
            fecha_desde=ahora - timedelta(minutes=1), fecha_hasta=ahora,
            estado='EN_PROCESO', marco_snapshot={'tipo': 'PILOTO_TECNICO_P4_8_8'},
            identidad_snapshot=[], iniciada_en=ahora,
        )
        db.add(ej2)
        db.flush()
        pub2, evidencia, creada = PersistenciaAdquisicionObsDigitalService().incorporar(
            db, observacion_digital_id=OBS, ejecucion_id=ej2_id,
            documento=DocumentoAdquirido(
                url=url, contenido=contenido,
                tipo_aparicion='OTRA',
                publicado_en=getattr(documento, 'publicado_en', None),
                titulo=getattr(documento, 'titulo', None),
            ),
        )
        if not creada or pub2.id != PUB:
            raise ValueError('La evidencia no se incorporó en la publicación piloto esperada.')
        evidencia_id = evidencia.id
        ej2.estado = 'FINALIZADA'
        ej2.finalizada_en = datetime.now(timezone.utc)
        db.commit()
    except Exception:
        db.rollback()
        raise
print('CORTE_2_FINALIZADO:', ej2_id)
print('EVIDENCIA_REFERENCIA:', evidencia_id, 'caracteres=', len(contenido))

# Corte 3: un nuevo corte EN_PROCESO para reinspección y auditoría.
ej3_id = uuid4()
ahora3 = datetime.now(timezone.utc)
with SessionLocal() as db:
    try:
        db.scalar(select(ObservacionDigitalProyecto.id).where(
            ObservacionDigitalProyecto.id == OBS).with_for_update())
        max_corte = db.scalar(select(func.max(EjecucionObservacionDigital.numero_corte)).where(
            EjecucionObservacionDigital.observacion_digital_id == OBS))
        if max_corte != 2:
            raise ValueError('Otro proceso agregó cortes; se aborta.')
        db.add(EjecucionObservacionDigital(
            id=ej3_id, observacion_digital_id=OBS, numero_corte=3,
            fecha_desde=ahora3 - timedelta(minutes=1), fecha_hasta=ahora3,
            estado='EN_PROCESO', marco_snapshot={'tipo': 'PILOTO_TECNICO_P4_8_8'},
            identidad_snapshot=[], iniciada_en=ahora3,
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
print('CORTE_3_CREADO:', ej3_id)

try:
    lote = CoordinadorReinspeccionPersistenteService().ejecutar(ejecucion_id=ej3_id, limite=1)
    print('ESTADISTICAS:', lote.estadisticas)
    for d in lote.diagnosticos:
        print('COMPARACION_REAL:', d.recuperacion, d.comparacion)
        print('EVIDENCIA_ANTERIOR:', d.evidencia_anterior_id)
        print('HASH_ANTERIOR:', d.hash_anterior)
        print('HASH_ACTUAL:', d.hash_actual)
        print('MOTIVO:', d.motivo)
except Exception as exc:
    print('ERROR_REINSPECCION:', type(exc).__name__, str(exc)[:400])
finally:
    with SessionLocal() as db:
        intentos = db.scalars(select(IntentoReinspeccionDocumental).where(
            IntentoReinspeccionDocumental.ejecucion_id == ej3_id)).all()
        for intento in intentos:
            print('AUDITORIA:', intento.id, intento.estado,
                  intento.estado_recuperacion, intento.estado_comparacion,
                  'evidencia_anterior=', intento.evidencia_anterior_id)
        print('TOTAL_INTENTOS:', len(intentos))
        print('OBSERVACION_PILOTO:', OBS)
        print('CORTE_REFERENCIA:', ej2_id)
        print('CORTE_COMPARACION:', ej3_id)
