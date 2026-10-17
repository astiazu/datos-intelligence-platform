# app/datos_intelligence_v2/ejecutar_primer_analisis.py

"""P4.8.8: prueba real, SOLO LECTURA, de un MHTML con el Marco congelado.
No persiste ni incorpora evidencia histórica a O1.
"""
from __future__ import annotations

import argparse
import json
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.observacion_digital_proyecto import ObservacionDigitalProyecto
from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml
from app.adquisicion_social.normalizacion import normalizar_comentarios_facebook
from app.adquisicion_social.adaptador_primer_corte import preparar_primer_corte
from app.adquisicion_social.registro_adaptadores import adquirir_archivo
from app.adquisicion_social.adaptador_primer_corte import preparar_corte_multifuente

from app.services.semantic.gemini_backend import GeminiSemanticBackend
from app.services.semantic.batch_runner import (
    SemanticBatchRunner, ResultadoLoteSemantico, reunir_clasificaciones_observatorio,
)
from app.services.semantic.adaptador_consolidacion_observatorio import preparar_consolidacion_observatorio
from app.services.semantic.consolidator import SemanticConsolidator
from app.schemas.resultado_semantico import ResultadoSemanticoV1
from app.schemas.clasificacion_observatorio import ClasificacionObservatorio
from app.schemas.entrada_semantica import EntradaSemantica


def _guardar_json_atomico(ruta: Path, objeto: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + '.tmp')
    temporal.write_text(json.dumps(objeto, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporal, ruta)


def _analizar_por_lotes(entrada: EntradaSemantica, *, mhtml: str, salida: str):
    """Checkpoint verificable por captura, Marco, modelo y universo de evidencias."""
    backend = GeminiSemanticBackend()
    tamano = 10  # Respuestas individuales extensas: margen frente al límite de salida.
    contenidos = entrada.contenidos
    total = (len(contenidos) + tamano - 1) // tamano
    ruta_checkpoint = Path(salida).with_suffix('.lotes.json')
    firma = hashlib.sha256(json.dumps({
        'mhtml_sha256': hashlib.sha256(Path(mhtml).read_bytes()).hexdigest(),
        'contexto': entrada.contexto.model_dump(mode='json'),
        'ids': [str(c.contenido_id) for c in contenidos],
        'textos_sha256': [hashlib.sha256(c.texto.encode('utf-8')).hexdigest() for c in contenidos],
        'modelo': backend._model,
        'tamano_lote': tamano,
        'contrato': 'OBSERVATORIO_LOTES_V1',
    }, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()
    if ruta_checkpoint.exists():
        checkpoint = json.loads(ruta_checkpoint.read_text(encoding='utf-8'))
        if checkpoint.get('firma') != firma:
            raise RuntimeError(
                f'El checkpoint {ruta_checkpoint} corresponde a otra captura, Marco, '
                'modelo o universo. No se reutilizará ni sobrescribirá automáticamente.'
            )
    else:
        checkpoint = {'firma': firma, 'lotes': {}}

    lotes = []
    for numero, inicio in enumerate(range(0, len(contenidos), tamano), start=1):
        grupo = contenidos[inicio:inicio + tamano]
        ids = [str(c.contenido_id) for c in grupo]
        guardado = checkpoint['lotes'].get(str(numero))
        if guardado is not None:
            if guardado['contenido_ids'] != ids:
                raise RuntimeError(f'Checkpoint inconsistente en lote {numero}.')
            lote = ResultadoLoteSemantico(
                numero_lote=numero, total_lotes=total, contenidos=len(grupo),
                contenido_ids=ids,
                resultado=ResultadoSemanticoV1.model_validate(guardado['resultado']),
                clasificacion_observatorio=ClasificacionObservatorio.model_validate(guardado['clasificacion']),
            )
            print(f'Lote {numero}/{total} recuperado del checkpoint.')
        else:
            entrada_lote = EntradaSemantica(
                ingesta_id=entrada.ingesta_id, fecha_captura=entrada.fecha_captura,
                contexto=entrada.contexto, contenidos=grupo,
            )
            lote = SemanticBatchRunner(backend, tamano_lote=tamano).ejecutar(
                entrada_lote, modo_observatorio=True,
            )[0]
            lote.numero_lote = numero
            lote.total_lotes = total
            if lote.resultado is not None and lote.clasificacion_observatorio is not None:
                checkpoint['lotes'][str(numero)] = {
                    'contenido_ids': ids,
                    'resultado': lote.resultado.model_dump(mode='json'),
                    'clasificacion': lote.clasificacion_observatorio.model_dump(mode='json'),
                }
                _guardar_json_atomico(ruta_checkpoint, checkpoint)
        lotes.append(lote)

    reunion = reunir_clasificaciones_observatorio(
        lotes, {c.contenido_id for c in contenidos},
    )
    if reunion.estado != 'COMPLETO':
        raise RuntimeError(
            f'Análisis {reunion.estado}: {reunion.total_clasificados}/'
            f'{reunion.total_esperados} clasificados. Lotes fallidos: '
            f'{reunion.lotes_fallidos}. Los lotes exitosos están guardados '
            f'en {ruta_checkpoint}; reintentá sin volver a subir el archivo.'
        )
    preparado = preparar_consolidacion_observatorio(entrada, lotes)
    consolidado = SemanticConsolidator().consolidar(preparado['datos_consolidacion'])
    return consolidado, reunion.clasificacion


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--listar', action='store_true', help='Listar ejecuciones disponibles')
    parser.add_argument('--ejecucion', type=UUID, help='UUID de ejecución existente')
    parser.add_argument('--mhtml', default='capturas/Facebook.mhtml')
    parser.add_argument(
        '--plataforma',
        choices=('FACEBOOK', 'INSTAGRAM'),
        default='FACEBOOK',
        help='Plataforma de origen de la captura MHTML.',
    )    
    parser.add_argument('--salida', default='capturas/primer_analisis_p488.json')
    parser.add_argument('--permitir-historico', action='store_true', help='Analizar fuera de período sin asociarlo a O1')
    args = parser.parse_args()
    if not args.listar and args.ejecucion is None:
        parser.error('Indicá --listar o --ejecucion UUID')

    with SessionLocal() as db:
        if args.listar:
            rows = db.execute(select(EjecucionObservacionDigital, ObservacionDigitalProyecto)
                .join(ObservacionDigitalProyecto, EjecucionObservacionDigital.observacion_digital_id == ObservacionDigitalProyecto.id)
                .order_by(EjecucionObservacionDigital.creado_en.desc()).limit(20)).all()
            for e, o in rows:
                print(f'{e.id} | {o.nombre} | O{e.numero_corte} | {e.fecha_desde.date()} a {e.fecha_hasta.date()} | {e.estado}')
            return
        ejecucion = db.get(EjecucionObservacionDigital, args.ejecucion)
        if ejecucion is None:
            raise ValueError('No existe esa ejecución.')
        observacion = db.get(ObservacionDigitalProyecto, ejecucion.observacion_digital_id)
        if observacion is None:
            raise ValueError('No existe la observación vinculada.')
        marco = (ejecucion.marco_snapshot or {}).get('marco_observacion')
        if not isinstance(marco, str) or not marco.strip():
            raise ValueError('La ejecución no contiene marco_observacion congelado.')
        identidades = ejecucion.identidad_snapshot or []
        nombres = [i.get('valor', '').strip() for i in identidades if isinstance(i, dict)
                   and i.get('activo', True) and i.get('tipo') == 'NOMBRE' and i.get('valor')]
        if not nombres:
            raise ValueError('No hay identificador NOMBRE activo en el snapshot; revisar identidad antes de analizar.')
        identidad = nombres[0]
        periodo_desde = ejecucion.fecha_desde.date()
        periodo_hasta = ejecucion.fecha_hasta.date()
        observacion_id = ejecucion.observacion_digital_id
        ejecucion_id = ejecucion.id


    if args.plataforma == 'FACEBOOK':
        # Se conserva el recorrido histórico validado de Facebook.
        captura = leer_facebook_mhtml(args.mhtml)
        fecha_publicacion = captura.get('fecha_publicacion')
    else:
        adquisicion = adquirir_archivo(
            args.mhtml,
            plataforma=args.plataforma,
        )
        fecha_publicacion = adquisicion.fecha_publicacion

    # Sin fecha verificable se admite análisis documental, pero NUNCA
    # se atribuye la publicación al período del corte ni a su evolución.
    fecha_pub = datetime.fromisoformat(fecha_publicacion).date() if fecha_publicacion else None
    dentro = (periodo_desde <= fecha_pub <= periodo_hasta) if fecha_pub else False

    print(f'Identidad: {identidad} | Corte: {ejecucion_id}')
    print(
        f'Publicación: {fecha_pub} | '
        f'Período: {periodo_desde} a {periodo_hasta}'
    )

    if not dentro and not args.permitir_historico:
        raise SystemExit(
            'FUERA DE PERÍODO: para prueba histórica sin persistencia, '
            'agregá --permitir-historico.'
        )

    if args.plataforma == 'FACEBOOK':
        comentarios = normalizar_comentarios_facebook(captura)

        entrada, cobertura = preparar_primer_corte(
            captura,
            comentarios,
            ejecucion_id=ejecucion_id,
            observacion_id=observacion_id,
            identidad=identidad,
            marco_congelado=marco,
            fecha_captura=datetime.now(timezone.utc),
        )
    else:
        entrada, cobertura = preparar_corte_multifuente(
            adquisicion,
            ejecucion_id=ejecucion_id,
            observacion_id=observacion_id,
            identidad=identidad,
            marco_congelado=marco,
            fecha_captura=datetime.now(timezone.utc),
        )

        
    print(f'Comentarios: {cobertura["comentarios_recuperados"]} recuperados; '
          f'{cobertura["comentarios_enviados_al_motor"]} enviados a Gemini.')

    resultado, clasificacion = _analizar_por_lotes(
        entrada, mhtml=args.mhtml, salida=args.salida
    )

    documento = {
        'tipo': 'PRUEBA_ANALITICA_HISTORICA_SIN_PERSISTENCIA' if not dentro else 'PRUEBA_ANALITICA_SIN_PERSISTENCIA',
        'identidad': identidad, 'ejecucion_referencia': str(ejecucion_id),'identidad': identidad,
        'plataforma': args.plataforma,
        'ejecucion_referencia': str(ejecucion_id),
        'fecha_publicacion': fecha_publicacion, 'dentro_periodo_corte': dentro,
        'advertencia_temporal': (None if dentro else ('Fecha de publicación no verificable: NO se asigna al período del corte ni a su curva.' if not fecha_pub else 'Evidencia fuera del período: NO representa el corte ni un punto de su curva.')),
        'cobertura': cobertura,
        'resultado_semantico': resultado,
        'clasificacion_observatorio': clasificacion.model_dump(mode='json'),
    }

    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    _guardar_json_atomico(salida, documento)
    print(f'Análisis real guardado en {salida}. No se modificó PostgreSQL.')
    for dimension in resultado.get('dimensiones_contextuales', []):
        print(f'DIMENSIÓN: {dimension.get("nombre")}')


if __name__ == '__main__':
    main()
