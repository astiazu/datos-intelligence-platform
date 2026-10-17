# app\services\capturas_sociales_service.py
"""Capturas sociales por observación. Almacenamiento privado; no modifica cortes O1/O2.

Fase de integración: ejecuta los dos analizadores históricos ya existentes.
El análisis de publicaciones dentro del período requiere ampliar el clasificador.
"""
from __future__ import annotations
import hashlib
import json
import logging
import subprocess
import sys

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit, parse_qs

from app.core.database import SessionLocal
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.services.metricas_interaccion import enriquecer_captura
from app.adquisicion_social.registro_adaptadores import (
    validar_origen_facebook_bytes,
)

LOG = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'capturas' / 'observaciones_sociales'
MAX_BYTES = 25 * 1024 * 1024


def carpeta_captura(observacion_id: UUID, sha: str) -> Path:
    return BASE / str(observacion_id) / sha


def leer_estado(carpeta: Path) -> dict:
    ruta = carpeta / 'estado.json'
    return json.loads(ruta.read_text(encoding='utf-8'))


def escribir_estado(carpeta: Path, estado: dict) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)

    destino = carpeta / "estado.json"
    temporal = carpeta / f".estado-{uuid4().hex}.tmp"

    try:
        temporal.write_text(
            json.dumps(estado, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporal.replace(destino)
    finally:
        temporal.unlink(missing_ok=True)


def identidad_publicacion(datos: bytes, plataforma: str) -> str | None:
    """Identidad conservadora desde la URL de origen declarada por MHTML."""
    cabecera = BytesParser(policy=policy.default).parsebytes(datos, headersonly=True)
    origen = cabecera.get('Snapshot-Content-Location') or cabecera.get('Content-Location')
    if not origen:
        return None
    url = urlsplit(str(origen).strip())
    host = (url.hostname or '').lower()
    if plataforma == 'FACEBOOK':
        if host not in ('facebook.com', 'www.facebook.com', 'm.facebook.com', 'web.facebook.com'):
            return None
        partes = [x for x in url.path.split('/') if x]
        if len(partes) >= 2 and partes[0] in ('reel', 'videos') and partes[1].isdigit():
            return f'FACEBOOK:{partes[1]}'
        if partes and partes[0] == 'watch':
            identificador = parse_qs(url.query).get('v', [''])[0]
            if identificador.isdigit():
                return f'FACEBOOK:{identificador}'
    elif plataforma == 'INSTAGRAM' and host in ('instagram.com', 'www.instagram.com'):
        partes = [x for x in url.path.split('/') if x]
        if len(partes) >= 2 and partes[0] in ('p', 'reel'):
            return f'INSTAGRAM:{partes[1]}'
    return None  # Nunca vincular automáticamente publicaciones ambiguas.


def identidad_desde_archivo(carpeta: Path, plataforma: str) -> str | None:
    try:
        return identidad_publicacion((carpeta / 'captura.mhtml').read_bytes(), plataforma)
    except (OSError, ValueError):
        return None


def capturas_previas_misma_publicacion(observacion_id: UUID, sha: str, identidad: str) -> list[dict]:
    anteriores = []
    base = BASE / str(observacion_id)
    for carpeta in base.iterdir():
        if not carpeta.is_dir() or carpeta.name == sha or not (carpeta / 'estado.json').is_file():
            continue
        try:
            previo = leer_estado(carpeta)
            clave = previo.get('identidad_publicacion') or identidad_desde_archivo(carpeta, previo.get('plataforma', 'FACEBOOK'))
            if clave == identidad:
                anteriores.append(previo)
        except (OSError, ValueError, TypeError):
            LOG.warning('No se pudo leer snapshot previo %s', carpeta)
    return sorted(anteriores, key=lambda x: x.get('recibida_en', ''))


def registrar(
    observacion_id: UUID,
    nombre: str,
    datos: bytes,
    plataforma: str = 'FACEBOOK',
) -> dict:

    if not datos or len(datos) > MAX_BYTES:
        raise ValueError('El MHTML debe tener entre 1 byte y 25 MB.')

    if not nombre.lower().endswith(('.mhtml', '.mht')):
        raise ValueError('El archivo debe tener extensión .mhtml o .mht.')

    cabecera = datos[:4096].lower()
    if b'mime-version:' not in cabecera and b'multipart/related' not in cabecera:
        raise ValueError('El archivo no parece ser una captura MHTML válida.')

    plataforma = plataforma.strip().upper()

    if plataforma not in ('FACEBOOK', 'INSTAGRAM'):
        raise ValueError('Plataforma social no admitida.')

    if plataforma == 'FACEBOOK':
        validar_origen_facebook_bytes(datos)
    else:
        mensaje = BytesParser(policy=policy.default).parsebytes(
            datos, headersonly=True
        )
        origen = (
            mensaje.get('Snapshot-Content-Location')
            or mensaje.get('Content-Location')
        )

        url = urlsplit(str(origen).strip()) if origen else None

        if (
            url is None
            or url.scheme != 'https'
            or (url.hostname or '').lower()
            not in ('instagram.com', 'www.instagram.com')
            or not url.path.startswith('/p/')
        ):
            raise ValueError(
                'La captura no corresponde a una publicación de Instagram.'
            )

    identidad = identidad_publicacion(datos, plataforma)
    sha = hashlib.sha256(datos).hexdigest()

    carpeta = carpeta_captura(observacion_id, sha)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / 'captura.mhtml'
    if not ruta.exists():
        ruta.write_bytes(datos)
    estado_path = carpeta / 'estado.json'

    if estado_path.exists():
        estado_existente = leer_estado(carpeta)

        plataforma_existente = estado_existente.get(
            'plataforma', 'FACEBOOK'
        )

        if plataforma_existente != plataforma:
            raise ValueError(
                'Esta captura ya está registrada con otra plataforma.'
            )

        return estado_existente

    estado = {
        'captura_id': sha,
        'identidad_publicacion': identidad,
        'tipo_registro': 'SNAPSHOT',
        'observacion_digital_id': str(observacion_id),
        'plataforma': plataforma,
        'nombre_original': Path(nombre).name,
        'estado': 'RECIBIDA',
        'recibida_en': datetime.now(timezone.utc).isoformat(),
        'error': None,
    }
    # El registro no ejecuta Gemini; el procesamiento posterior decide si es una actualización.
    escribir_estado(carpeta, estado)
    return estado


def procesar(observacion_id: UUID, sha: str) -> None:
    carpeta = carpeta_captura(observacion_id, sha)
    estado = leer_estado(carpeta)
    plataforma = estado.get('plataforma', 'FACEBOOK')
    estado['estado'] = 'PROCESANDO'
    estado['error'] = None
    escribir_estado(carpeta, estado)

    # P4.8.9: extracción independiente del análisis semántico.
    # No ejecuta Gemini ni modifica los informes históricos.
    ruta_metricas = carpeta / 'metricas_interaccion.json'
    ruta_metricas_v2 = carpeta / 'metricas_interaccion_v2.json'


    if plataforma == 'FACEBOOK':
        try:
            if not ruta_metricas.is_file():
                enriquecer_captura(
                    carpeta / 'captura.mhtml',
                    plataforma='FACEBOOK',
                    fecha_captura=estado.get('recibida_en'),
                    ruta_salida=ruta_metricas,
                )

            # Complemento nuevo: conserva intacto el archivo histórico v1.
            if not ruta_metricas_v2.is_file():
                enriquecer_captura(
                    carpeta / 'captura.mhtml',
                    plataforma='FACEBOOK',
                    fecha_captura=estado.get('recibida_en'),
                    ruta_salida=ruta_metricas_v2,
                )

            estado.pop('advertencia_metricas', None)
            estado['extraccion_metricas'] = 'DISPONIBLE'

        except Exception:
            LOG.exception(
                'No se pudo extraer métricas de la captura %s',
                sha,
            )
            estado['extraccion_metricas'] = 'NO_DISPONIBLE'
            estado['advertencia_metricas'] = (
                'No se pudo recuperar las métricas de interacción.'
            )
    else:
        estado['extraccion_metricas'] = 'NO_DISPONIBLE'
        estado['advertencia_metricas'] = (
            'Las métricas de interacción de Instagram '
            'no están integradas en este servicio.'
        )

    # Snapshot sucesivo: preservar extracción y métricas; no repetir el análisis
    # semántico de intervenciones ya clasificadas. No fusionar ni sobrescribir.
    identidad = estado.get('identidad_publicacion') or identidad_desde_archivo(carpeta, plataforma)
    if identidad:
        estado['identidad_publicacion'] = identidad
        anteriores = capturas_previas_misma_publicacion(observacion_id, sha, identidad)
        if anteriores:
            estado['capturas_relacionadas'] = [x['captura_id'] for x in anteriores]
            estado['tipo_registro'] = 'ACTUALIZACION_PUBLICACION'
            estado['estado'] = 'SNAPSHOT_DISPONIBLE'
            estado['analisis_semantico'] = 'NO_EJECUTADO'
            estado['fase_procesamiento'] = 'FINALIZADO'
            estado['advertencia'] = (
                'Nueva captura de una publicación ya registrada. Se conservaron '
                'sus métricas como snapshot independiente. El análisis de diferencias '
                'y la clasificación de intervenciones nuevas están pendientes; '
                'no se volvió a ejecutar Gemini.'
            )
            estado['actualizada_en'] = datetime.now(timezone.utc).isoformat()
            escribir_estado(carpeta, estado)
            return

    estado['fase_procesamiento'] = 'ANALISIS_SEMANTICO'
    estado['analisis_semantico'] = 'EN_PROCESO'
    escribir_estado(carpeta, estado)

    try:
        with SessionLocal() as db:
            corte = (db.query(EjecucionObservacionDigital)
                .filter(EjecucionObservacionDigital.observacion_digital_id == observacion_id)
                .order_by(EjecucionObservacionDigital.numero_corte.desc()).first())
            if corte is None:
                raise ValueError('Creá primero un corte con Marco e identidad congelados.')
            corte_id = str(corte.id)
        
        primero = ROOT / 'ejecutar_primer_analisis.py'
        segundo = ROOT / 'cerrar_primer_informe.py'
        
        if not primero.is_file() or not segundo.is_file():
            raise ValueError('No están instalados los analizadores históricos validados en la raíz del proyecto.')
        
        analisis = carpeta / 'analisis.json'
        informe_html = carpeta / 'informe.html'
        informe_json = carpeta / 'informe.json'
        comandos = [
            [
                sys.executable,
                str(primero),
                '--ejecucion', corte_id,
                '--mhtml', str(carpeta / 'captura.mhtml'),
                '--plataforma', plataforma,
                '--salida', str(analisis),
                '--permitir-historico',
            ],
        ]

        for comando in comandos:
            resultado = subprocess.run(comando, cwd=ROOT, capture_output=True, text=True, timeout=3600)
            if resultado.returncode:
                raise RuntimeError((resultado.stderr or resultado.stdout)[-1500:])
        base = json.loads(analisis.read_text(encoding='utf-8'))
        estado['fase_procesamiento'] = 'GENERACION_INFORME'
        escribir_estado(carpeta, estado)
        if base.get('dentro_periodo_corte') is not False:
            estado['estado'] = 'ANALISIS_SIN_INCORPORAR'
            estado['analisis_semantico'] = 'PARCIAL'
            estado['advertencia'] = (
                'La publicación pertenece al período del corte y fue analizada, '
                'pero sus evidencias todavía no se incorporaron a O1. '
                'No forma parte de la curva de evolución.'
            )
        else:
            resultado = subprocess.run([
                sys.executable, str(segundo),
                '--ejecucion', corte_id,
                '--mhtml', str(carpeta / 'captura.mhtml'),
                '--plataforma', plataforma,
                '--analisis', str(analisis),
                '--salida', str(informe_html),
            ], cwd=ROOT, capture_output=True, text=True, timeout=240)
            if resultado.returncode:
                raise RuntimeError((resultado.stderr or resultado.stdout)[-1500:])
            
            if not informe_json.is_file():
                raise RuntimeError(
                    "El análisis finalizó, pero no se generó informe.json."
                )
            estado['estado'] = 'INFORME_DISPONIBLE'
            estado['analisis_semantico'] = 'DISPONIBLE'
           
        estado['advertencia_temporal'] = base.get('advertencia_temporal')
        estado['fecha_publicacion'] = base.get('fecha_publicacion')
        estado['ejecucion_referencia'] = corte_id

    except Exception as exc:
        LOG.exception('Fallo procesamiento social %s', sha)
        estado['fase_procesamiento'] = 'ERROR'
        estado['estado'] = 'ERROR'
        estado['analisis_semantico'] = 'ERROR'
        estado['error'] = str(exc)[:1500]
    finally:
        if estado.get('estado') != 'ERROR':
            estado['fase_procesamiento'] = 'FINALIZADO'
        estado['actualizada_en'] = datetime.now(timezone.utc).isoformat()
        escribir_estado(carpeta, estado)


def listar(observacion_id: UUID) -> list[dict]:
    carpeta = BASE / str(observacion_id)
    if not carpeta.is_dir():
        return []
    salida = []
    for ruta in carpeta.iterdir():
        if ruta.is_dir() and (ruta / 'estado.json').is_file():
            try:
                estado = leer_estado(ruta)
                estado.setdefault('identidad_publicacion', identidad_desde_archivo(ruta, estado.get('plataforma', 'FACEBOOK')))
                rectificacion = ruta / 'rectificacion_fecha_publicacion.json'
                if rectificacion.is_file():
                    datos_fecha = json.loads(rectificacion.read_text(encoding='utf-8'))
                    if (datos_fecha.get('origen') == 'DECLARADA_OPERADOR'
                            and isinstance(datos_fecha.get('identidad_publicacion'), str)
                            and isinstance(datos_fecha.get('fecha_publicacion'), str)):
                        from datetime import date
                        date.fromisoformat(datos_fecha['fecha_publicacion'])
                        # Una rectificación no reemplaza una identidad extraída distinta.
                        if estado.get('identidad_publicacion') not in (None, datos_fecha['identidad_publicacion']):
                            raise ValueError('Rectificación incompatible con identidad extraída')
                        estado['identidad_publicacion'] = datos_fecha['identidad_publicacion']
                        estado['fecha_publicacion_rectificada'] = datos_fecha['fecha_publicacion']
                        estado['origen_fecha_publicacion'] = 'DECLARADA_OPERADOR'
                        vinculo_path = ruta / 'vinculacion_corte.json'
                        if vinculo_path.is_file():
                            vinculo = json.loads(vinculo_path.read_text(encoding='utf-8'))
                            if (vinculo.get('tipo') == 'CAPTURA_METRICA_INCORPORADA'
                                    and vinculo.get('observacion_digital_id') == str(observacion_id)
                                    and vinculo.get('captura_id') == ruta.name
                                    and vinculo.get('identidad_publicacion') == datos_fecha['identidad_publicacion']
                                    and vinculo.get('fecha_publicacion') == datos_fecha['fecha_publicacion']):
                                estado['incorporacion_documental_metricas'] = True
                                estado['ejecucion_vinculada'] = vinculo.get('ejecucion_id')
                estado['analisis_disponible'] = (ruta / 'analisis.json').is_file()
                if (ruta / 'informe.json').is_file():
                    estado['informe'] = json.loads(
                        (ruta / 'informe.json').read_text(encoding='utf-8')
                    )

                ruta_metricas = ruta / 'metricas_interaccion_v2.json'
                if not ruta_metricas.is_file():
                    ruta_metricas = ruta / 'metricas_interaccion.json'
                if ruta_metricas.is_file():
                    try:
                        estado['metricas_interaccion'] = json.loads(
                            ruta_metricas.read_text(encoding='utf-8')
                        )
                    except (OSError, ValueError, TypeError):
                        LOG.warning(
                            'Métricas complementarias ilegibles: %s',
                            ruta_metricas,
                        )
                        estado['metricas_interaccion'] = None

                salida.append(estado)
                
            except (OSError, ValueError, TypeError):
                LOG.warning('Captura ilegible %s', ruta)
    return sorted(salida, key=lambda x: x.get('recibida_en', ''), reverse=True)
