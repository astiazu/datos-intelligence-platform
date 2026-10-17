"""P4.8.8: clasificación individual + informe HTML del primer MHTML.
Sólo lectura de PostgreSQL; no incorpora datos históricos a O1.
Ejecutar desde la raíz del proyecto con el entorno virtual activo.
"""
from __future__ import annotations

import argparse
import html
import json

from collections import Counter
from pathlib import Path
from uuid import UUID

from app.core.database import SessionLocal
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml
from app.adquisicion_social.normalizacion import normalizar_comentarios_facebook
from app.adquisicion_social.adaptador_primer_corte import preparar_primer_corte
from app.adquisicion_social.registro_adaptadores import adquirir_archivo
from app.adquisicion_social.adaptador_primer_corte import preparar_corte_multifuente
from datetime import datetime, timezone

from app.schemas.clasificacion_observatorio import ClasificacionObservatorio

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ejecucion', required=True, type=UUID)
    parser.add_argument('--mhtml', default='capturas/Facebook.mhtml')
    parser.add_argument(
        '--plataforma',
        choices=('FACEBOOK', 'INSTAGRAM'),
        default='FACEBOOK',
    )
    parser.add_argument('--analisis', default='capturas/primer_analisis_p488.json')
    parser.add_argument('--salida', default='capturas/primer_informe_p488.html')
    args = parser.parse_args()

    base = json.loads(Path(args.analisis).read_text(encoding='utf-8'))
    plataforma_analisis = base.get('plataforma', 'FACEBOOK')

    if plataforma_analisis != args.plataforma:
        raise ValueError(
            'La plataforma indicada no coincide con el análisis original.'
        )    
    if str(args.ejecucion) != base.get('ejecucion_referencia'):
        raise ValueError('El JSON y la ejecución seleccionada no coinciden.')
    if base.get('dentro_periodo_corte') is not False:
        raise ValueError('Este piloto está diseñado para la captura histórica fuera de O1.')

    with SessionLocal() as db:
        ejecucion = db.get(EjecucionObservacionDigital, args.ejecucion)
        if ejecucion is None:
            raise ValueError('No existe la ejecución.')
        marco = (ejecucion.marco_snapshot or {}).get('marco_observacion')
        if not isinstance(marco, str) or not marco.strip():
            raise ValueError('Falta el Marco congelado.')
        observacion_id = ejecucion.observacion_digital_id


    if args.plataforma == 'FACEBOOK':
        captura = leer_facebook_mhtml(args.mhtml)
        fecha_publicacion = captura.get('fecha_publicacion')
    else:
        adquisicion = adquirir_archivo(
            args.mhtml,
            plataforma=args.plataforma,
        )
        fecha_publicacion = adquisicion.fecha_publicacion

    if fecha_publicacion != base.get('fecha_publicacion'):
        raise ValueError(
            'La fecha de publicación no coincide con el análisis original.'
        )

    if args.plataforma == 'FACEBOOK':
        comentarios = normalizar_comentarios_facebook(captura)
        entrada, cobertura = preparar_primer_corte(
            captura,
            comentarios,
            ejecucion_id=args.ejecucion,
            observacion_id=observacion_id,
            identidad=base['identidad'],
            marco_congelado=marco,
            fecha_captura=datetime.now(timezone.utc),
        )
    else:
        comentarios = []
        entrada, cobertura = preparar_corte_multifuente(
            adquisicion,
            ejecucion_id=args.ejecucion,
            observacion_id=observacion_id,
            identidad=base['identidad'],
            marco_congelado=marco,
            fecha_captura=datetime.now(timezone.utc),
        )

    originales = {str(c.contenido_id): c for c in entrada.contenidos}
    ids_anteriores = set(base['cobertura']['referencias_por_contenido_id'])
    if set(originales) != ids_anteriores:
        raise ValueError('Los comentarios del MHTML no coinciden con el JSON previo.')

    datos_clasificacion = base.get('clasificacion_observatorio')
    if datos_clasificacion is None:
        raise ValueError(
            'El análisis original no contiene clasificaciones individuales. '
            'Se conserva el informe histórico; generá un análisis nuevo '
            'con el motor integrado.'
        )

    clasificacion = ClasificacionObservatorio.model_validate(
        datos_clasificacion
    )

    por_id = {
        str(item.contenido_id): item
        for item in clasificacion.clasificaciones
    }

    if len(por_id) != len(clasificacion.clasificaciones):
        raise ValueError('Hay identificadores de clasificación duplicados.')

    if set(por_id) != set(originales):
        raise ValueError(
            'Las clasificaciones no coinciden con los comentarios originales.'
        )

    referencias = cobertura['referencias_por_contenido_id']
    conteo = Counter(item.valoracion_dirigida for item in por_id.values())
    total = len(por_id)
    def e(valor):
        return html.escape(str(valor or ''), quote=True)
    filas = []
    for identificador, contenido in originales.items():
        c = por_id[identificador]
        ref = referencias[identificador]
        filas.append('<tr><td>' + e(ref.get('posicion_captura')) + '</td><td>'
            + e(ref.get('autor_publico')) + '</td><td>' + e(ref.get('fecha_comentario'))
            + '</td><td>' + e(contenido.texto) + '</td><td><strong>'
            + e(c.valoracion_dirigida) + '</strong></td><td>' + e(c.destinatario)
            + '</td><td>' + e(c.fundamento_valoracion) + '</td></tr>')
    for excluido in cobertura['excluidos']:
        pos = excluido.get('posicion', '—')

        if args.plataforma == 'FACEBOOK':
            autor = next(
                (
                    c.get('autor')
                    for c in comentarios
                    if c['posicion_captura'] == pos
                ),
                '',
            )
        else:
            autor = excluido.get('autor', '')

        filas.append(
            '<tr class="excluded"><td>' + e(pos)
            + '</td><td>' + e(autor)
            + '</td><td>—</td>'
            + '<td>Contenido no interpretable por el motor textual</td>'
            + '<td>NO ANALIZADO</td><td>—</td>'
            + '<td>' + e(excluido.get('motivo', 'Sin detalle'))
            + '</td></tr>'
        )
    tarjetas = ''.join('<div class="stat"><b>' + str(conteo.get(k, 0)) + '</b><span>'
        + e(k.title()) + '</span></div>' for k in ('POSITIVO','NEGATIVO','NEUTRO','MIXTO','INDETERMINABLE'))
    documento = '''<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>DATOS — Primer informe histórico</title>
<style>body{font-family:system-ui,Arial,sans-serif;background:#f4f6f9;color:#142033;margin:0;padding:28px}
main{max-width:1200px;margin:auto}h1{margin-bottom:5px}.sub{color:#526276}.warning{padding:16px;background:#fff4df;border-left:4px solid #b47c14;margin:22px 0}
.stats{display:flex;flex-wrap:wrap;gap:12px}.stat{background:white;border:1px solid #dbe1e8;border-radius:12px;padding:18px;min-width:125px;display:flex;flex-direction:column}
.stat b{font-size:30px}.stat span{color:#536276}table{border-collapse:collapse;width:100%;background:white}th,td{border-bottom:1px solid #e1e6ed;padding:12px;text-align:left;vertical-align:top;font-size:13px}th{background:#e9eef4}tr.excluded{color:#6b7280;background:#fafafa}
section{margin-top:28px;overflow-x:auto}small{color:#526276}</style></head><body><main>
<h1>DATOS · Primer informe de sentimientos</h1><p class="sub">Identidad: ''' + e(base['identidad']) + ''' · Publicación: ''' + e(base.get('fecha_publicacion') or 'No verificable') + ''' · ''' + e(args.plataforma.title()) + '''</p>
<div class="warning"><strong>Prueba histórica, no es el corte O1 de 2026.</strong><p>La publicación no tiene pertenencia temporal verificada al corte (puede estar fuera del período o carecer de fecha verificable). No se incorporó a la base de datos ni constituye un punto de su curva de evolución.</p></div>
<p><strong>Cobertura:</strong> ''' + str(cobertura['comentarios_recuperados']) + ''' comentarios recuperados; ''' + str(total) + ''' analizados individualmente; ''' + str(len(cobertura['excluidos'])) + ''' sin texto interpretable. Muestra parcial, no representativa.</p>
<h2>Valoración dirigida a la identidad</h2><div class="stats">''' + tarjetas + '''</div>
<p><small>Denominador: ''' + str(total) + ''' comentarios enviados a clasificación individual. La categoría indeterminable no equivale a neutral. Los porcentajes poblacionales y electorales no son inferibles.</small></p>
<section><h2>Detalle verificable por comentario</h2><table><thead><tr><th>#</th><th>Autor público</th><th>Fecha</th><th>Contenido</th><th>Valoración</th><th>Destinatario</th><th>Fundamento</th></tr></thead><tbody>''' + ''.join(filas) + '''</tbody></table></section>
<p><small>Clasificación automática experimental. Revisar manualmente atribuciones ambiguas. No se modificó PostgreSQL.</small></p></main></body></html>'''
    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(documento, encoding='utf-8')
    json_path = salida.with_suffix('.json')
    json_path.write_text(json.dumps({
        'tipo':'CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA',
        'ejecucion_referencia':str(args.ejecucion), 'identidad':base['identidad'],
        'fecha_publicacion':base['fecha_publicacion'], 'dentro_periodo_corte':False,
        'total_analizados':total, 'distribucion':dict(conteo),
        'clasificaciones': [
            item.model_dump(mode='json')
            for item in clasificacion.clasificaciones
        ],
        'excluidos':cobertura['excluidos'], 'referencias_por_contenido_id':referencias,
        'plataforma': args.plataforma,
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Informe visible: {salida}')
    print(f'Clasificación auditable: {json_path}')
    print('Distribución:', dict(conteo))
    print('PostgreSQL sin modificaciones. No representa O1 de 2026.')

if __name__ == '__main__':
    main()
