"""Piloto explícito y aislado P4.8.8: crea una observación nueva, sin modificar O4.
Uso: python piloto_reinspeccion_real.py --proyecto UUID --url https://... --confirmar
"""
import argparse
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from urllib.parse import urlparse

from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.proyecto import Proyecto
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental
from app.services.coordinador_reinspeccion_persistente_service import CoordinadorReinspeccionPersistenteService

p = argparse.ArgumentParser()
p.add_argument('--proyecto', type=UUID)
p.add_argument('--url')
p.add_argument('--confirmar', action='store_true')
a = p.parse_args()

if not a.confirmar:
    with SessionLocal() as db:
        proyectos = db.execute(select(Proyecto.id).limit(10)).scalars().all()
        print('PROYECTOS_DISPONIBLES:', *map(str, proyectos), sep='\n  ')
    print('SIN_ESCRITURAS: para ejecutar, indicar --proyecto UUID --url https://... --confirmar')
    raise SystemExit(0)
if not a.proyecto or not a.url:
    p.error('--confirmar requiere --proyecto y --url')
u = urlparse(a.url)
if u.scheme != 'https' or not u.hostname or u.username or u.password or len(a.url) > 2000:
    p.error('Se requiere URL HTTPS pública válida, sin credenciales y de hasta 2000 caracteres')
if u.hostname.lower() in {'localhost', '127.0.0.1', '::1'} or u.hostname.lower().endswith(('.local', '.internal')):
    p.error('No se permiten destinos locales')

ahora = datetime.now(timezone.utc)
obs_id, ejec_id, pub_id = uuid4(), uuid4(), uuid4()
with SessionLocal() as db:
    if db.get(Proyecto, a.proyecto) is None:
        raise SystemExit('Proyecto inexistente. No se realizaron escrituras.')
    db.add(ObservacionDigitalProyecto(
        id=obs_id, proyecto_id=a.proyecto, nombre='PILOTO AISLADO P4.8.8',
        marco_observacion='Prueba técnica de reinspección documental. No es análisis de reputación.',
        estado='BORRADOR',
    ))
    db.flush()
    db.add(EjecucionObservacionDigital(
        id=ejec_id, observacion_digital_id=obs_id, numero_corte=1,
        fecha_desde=ahora - timedelta(days=1), fecha_hasta=ahora,
        estado='EN_PROCESO', marco_snapshot={'tipo': 'PILOTO_TECNICO_P4_8_8'},
        identidad_snapshot=[], iniciada_en=ahora,
    ))
    db.add(PublicacionDigitalObservada(
        id=pub_id, observacion_digital_id=obs_id,
        plataforma='WEB_PUBLICA', tipo_publicacion='DOCUMENTO_WEB',
        tipo_aparicion='DOCUMENTO_WEB', url_canonica=a.url,
    ))
    db.commit()
print('PILOTO_CREADO', 'observacion=', obs_id, 'ejecucion=', ejec_id, 'publicacion=', pub_id)
try:
    resultado = CoordinadorReinspeccionPersistenteService().ejecutar(ejecucion_id=ejec_id, limite=1)
    print('ESTADISTICAS:', resultado.estadisticas)
    for d in resultado.diagnosticos:
        print('DIAGNOSTICO:', d.recuperacion, d.comparacion, 'motivo=', d.motivo)
except Exception as exc:
    print('ERROR_CONTROLADO:', type(exc).__name__, str(exc)[:400])
finally:
    with SessionLocal() as db:
        intentos = db.scalars(select(IntentoReinspeccionDocumental).where(
            IntentoReinspeccionDocumental.ejecucion_id == ejec_id
        )).all()
        for i in intentos:
            print('AUDITORIA_PERSISTIDA:', i.id, i.estado, i.estado_recuperacion, i.estado_comparacion)
        print('TOTAL_INTENTOS:', len(intentos))
        print('OBSERVACION_PILOTO:', obs_id)
