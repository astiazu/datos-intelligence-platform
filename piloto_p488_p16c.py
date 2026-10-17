"""P4.8.8 / 16C: prueba aislada de incorporación y auditoría en corte 4.

Por defecto solo lectura. --confirmar crea el corte 4 y ejecuta una
reinspección HTTP real. No modifica O4 ni los cortes anteriores.
"""
from __future__ import annotations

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
from app.services.coordinador_reinspeccion_persistente_service import CoordinadorReinspeccionPersistenteService

OBS = UUID('1287c902-1eaf-4cd0-adcd-84839851ea95')
PUB = UUID('0a2a1b62-7fa0-42a9-9761-191c90b3bf8f')
EJ2 = UUID('7c49bfaf-2c2c-4253-8c9c-e794bc54f03e')
EV2 = UUID('f728f9b7-9e79-4e6f-bc68-84a819589ecf')
EJ3 = UUID('38b2ea9f-da5b-4b06-8bf9-bc05c32d03c6')
O4 = UUID('8fd32b52-d668-48ef-9146-678c382a12aa')

parser = argparse.ArgumentParser()
parser.add_argument('--confirmar', action='store_true')
args = parser.parse_args()


def validar(db):
    obs = db.get(ObservacionDigitalProyecto, OBS)
    pub = db.get(PublicacionDigitalObservada, PUB)
    ej2 = db.get(EjecucionObservacionDigital, EJ2)
    ej3 = db.get(EjecucionObservacionDigital, EJ3)
    ev2 = db.get(EvidenciaDigital, EV2)
    if OBS == O4 or obs is None or obs.nombre != 'PILOTO AISLADO P4.8.8':
        raise ValueError('La observación no es el piloto aislado esperado.')
    if pub is None or pub.observacion_digital_id != OBS or not pub.url_canonica:
        raise ValueError('La publicación no pertenece al piloto.')
    if pub.plataforma != 'WEB_PUBLICA' or pub.tipo_publicacion != 'DOCUMENTO_WEB':
        raise ValueError('La publicación no es documental WEB_PUBLICA.')
    if ej2 is None or ej2.observacion_digital_id != OBS or ej2.numero_corte != 2 or ej2.estado != 'FINALIZADA':
        raise ValueError('El corte 2 no es una referencia finalizada válida.')
    if ev2 is None or ev2.publicacion_id != PUB or ev2.ejecucion_id != EJ2 or ev2.tipo != 'DOCUMENTO_WEB':
        raise ValueError('La evidencia histórica no coincide con el corte 2.')
    if ej3 is None or ej3.observacion_digital_id != OBS or ej3.numero_corte != 3:
        raise ValueError('El corte 3 no coincide con el piloto.')
    max_corte = db.scalar(select(func.max(EjecucionObservacionDigital.numero_corte)).where(
        EjecucionObservacionDigital.observacion_digital_id == OBS))
    n_pub = db.scalar(select(func.count()).select_from(PublicacionDigitalObservada).where(
        PublicacionDigitalObservada.observacion_digital_id == OBS))
    if max_corte != 3 or n_pub != 1:
        raise ValueError(f'Estado inesperado: ultimo_corte={max_corte}, publicaciones={n_pub}. No repetir el piloto.')
    return pub.url_canonica


with SessionLocal() as db:
    try:
        url = validar(db)
    except ValueError as exc:
        raise SystemExit(f'ABORTADO: {exc}') from exc
    print('PILOTO_VERIFICADO:', OBS)
    print('REFERENCIA_FINALIZADA:', EJ2, 'EVIDENCIA:', EV2)
    print('ULTIMO_CORTE:', 3)
    print('URL:', url)

if not args.confirmar:
    print('SIN_ESCRITURAS: ejecutar con --confirmar para crear corte 4 y verificar incorporación.')
    raise SystemExit(0)

# Crear un único corte nuevo; no tocar el estado del corte 3 ni de O4.
ej4_id = uuid4()
ahora = datetime.now(timezone.utc)
with SessionLocal() as db:
    try:
        db.scalar(select(ObservacionDigitalProyecto.id).where(
            ObservacionDigitalProyecto.id == OBS).with_for_update())
        validar(db)  # Revalidación bajo bloqueo antes del primer commit.
        db.add(EjecucionObservacionDigital(
            id=ej4_id,
            observacion_digital_id=OBS,
            numero_corte=4,
            fecha_desde=ahora - timedelta(minutes=1),
            fecha_hasta=ahora,
            estado='EN_PROCESO',
            marco_snapshot={'tipo': 'PILOTO_TECNICO_P4_8_8'},
            identidad_snapshot=[],
            iniciada_en=ahora,
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
print('CORTE_4_CREADO:', ej4_id)

try:
    lote = CoordinadorReinspeccionPersistenteService().ejecutar(ejecucion_id=ej4_id, limite=1)
    print('ESTADISTICAS:', lote.estadisticas)
    for d in lote.diagnosticos:
        print('DIAGNOSTICO:', d.recuperacion, d.comparacion, 'evidencia_anterior=', d.evidencia_anterior_id)
except Exception as exc:
    print('ERROR_OPERATIVO:', type(exc).__name__, str(exc)[:600])
    print('NO_REPETIR: corte 4 ya creado. Revisar auditoría antes de continuar.')
    raise SystemExit(1) from exc

with SessionLocal() as db:
    intentos = db.scalars(select(IntentoReinspeccionDocumental).where(
        IntentoReinspeccionDocumental.ejecucion_id == ej4_id,
        IntentoReinspeccionDocumental.publicacion_id == PUB,
    )).all()
    evidencias = db.scalars(select(EvidenciaDigital).where(
        EvidenciaDigital.ejecucion_id == ej4_id,
        EvidenciaDigital.publicacion_id == PUB,
        EvidenciaDigital.tipo == 'DOCUMENTO_WEB',
    )).all()
    print('INTENTOS_CORTE_4:', len(intentos))
    print('EVIDENCIAS_CORTE_4:', len(evidencias))
    for intento in intentos:
        print('AUDITORIA:', intento.id, intento.estado, intento.estado_recuperacion,
              intento.estado_comparacion, intento.estado_incorporacion,
              'evidencia_anterior=', intento.evidencia_anterior_id,
              'evidencia_nueva=', intento.evidencia_nueva_id)
    for evidencia in evidencias:
        print('EVIDENCIA_NUEVA:', evidencia.id, 'caracteres=', len(evidencia.contenido))
    ok = (
        len(intentos) == 1 and len(evidencias) == 1
        and intentos[0].estado == 'COMPLETADO'
        and intentos[0].estado_recuperacion == 'RECUPERADA'
        and intentos[0].estado_incorporacion == 'INCORPORADA'
        and intentos[0].estado_comparacion in {'SIN_CAMBIOS', 'MODIFICADO'}
        and intentos[0].evidencia_anterior_id == EV2
        and intentos[0].evidencia_nueva_id == evidencias[0].id
        and evidencias[0].id != EV2
    )
    if not ok:
        print('VALIDACION_16C: NO_SUPERADA. No repetir; compartir salida.')
        raise SystemExit(2)

    # Solo después de verificar auditoría y evidencia, cerrar corte de prueba.
    ejecucion = db.get(EjecucionObservacionDigital, ej4_id)
    ejecucion.estado = 'FINALIZADA'
    ejecucion.finalizada_en = datetime.now(timezone.utc)
    db.commit()
    print('CORTE_4_FINALIZADO:', ej4_id)
    print('VALIDACION_16C: SUPERADA')
