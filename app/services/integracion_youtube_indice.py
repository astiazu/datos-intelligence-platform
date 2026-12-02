"""Complemento YouTube para informes de índice externo; no altera el índice fuente."""
from __future__ import annotations

from datetime import date

from app.services.descubridor_youtube import DescubridorYoutube
from app.services.web.extractor_youtube_publico import ExtractorYoutubePublico, ErrorYoutubePublico
from app.services.web.verificacion_marco_busqueda import marco_operativo
from app.services.acreditacion_documental import evaluar_documento, validar_marco
from app.services.cache_adquisicion_digital import guardar

def complementar_youtube(consulta: str, periodo: dict, anteriores: list[dict],
                         urls_indice: list[str], *, descubridor=None, extractor=None) -> dict:
    """Descubre, recupera y evalúa; fallas no revocan evidencia previa."""
    previos = {str(e.get('identificador_tecnico')): dict(e) for e in anteriores
               if isinstance(e, dict) and e.get('identificador_tecnico')}
    ids_indice = {i for url in urls_indice
                  if (i := ExtractorYoutubePublico.identificar_video(str(url or '')))}
    previos = {k: v for k, v in previos.items() if k not in ids_indice}
    diagnostico = {'estado': 'NO_EJECUTADO', 'nuevos': 0, 'conservados': len(previos)}
    try:
        buscador = descubridor if descubridor is not None else DescubridorYoutube()
        encontrados, diagnostico_busqueda = buscador.buscar_contextual(
            consulta, limite=40, max_consultas=4, por_consulta=20, periodo=periodo)
        diagnostico = dict(diagnostico_busqueda)
    except (ErrorYoutubePublico, ValueError, OSError, RuntimeError) as exc:
        diagnostico = {'estado': 'ERROR_DESCUBRIMIENTO', 'error_tipo': type(exc).__name__}
        encontrados = []
    ids_nuevos = {}
    for item in encontrados:
        if not isinstance(item, dict):
            continue
        video_id = ExtractorYoutubePublico.identificar_video(str(item.get('url') or ''))
        if video_id and video_id not in ids_indice:
            ids_nuevos[video_id] = item
    ids_a_recuperar = list(dict.fromkeys([*previos, *ids_nuevos]))
    if not ids_a_recuperar:
        return {'evidencias': [], 'diagnostico': diagnostico}
    try:
        servicio = extractor if extractor is not None else ExtractorYoutubePublico()
    except (ValueError, OSError) as exc:
        diagnostico['estado_recuperacion'] = 'NO_CONFIGURADO'
        diagnostico['error_recuperacion'] = type(exc).__name__
        return {'evidencias': list(previos.values()), 'diagnostico': diagnostico}
    marco = marco_operativo(consulta)
    validar_marco(marco)
    desde, hasta = date.fromisoformat(periodo['desde']), date.fromisoformat(periodo['hasta'])
    for inicio in range(0, len(ids_a_recuperar), 50):
        lote = ids_a_recuperar[inicio:inicio + 50]
        try:
            videos = {v['id']: v for v in servicio.obtener_videos(lote)}
        except (ErrorYoutubePublico, ValueError, OSError) as exc:
            diagnostico['estado_recuperacion'] = 'PARCIAL_ERROR'
            diagnostico['error_recuperacion'] = type(exc).__name__
            continue
        for video_id in lote:
            video = videos.get(video_id)
            if not video:
                continue
            publicado = str(video.get('publicado_en') or '')[:10]
            try:
                fecha = date.fromisoformat(publicado)
            except ValueError:
                fecha = None
            # Los videos sin fecha o fuera del intervalo permanecen en auditoría.
            estado_temporal = ('FECHA_NO_ACREDITADA' if fecha is None else
                               'DENTRO_PERIODO' if desde <= fecha <= hasta else 'FUERA_PERIODO')
            url = f'https://www.youtube.com/watch?v={video_id}'

            # Persistir exclusivamente métricas observadas en esta recuperación.
            # No convertir valores heredados en snapshots actuales.
            metricas_observadas = {
                'plataforma': 'YOUTUBE',
                'autor': video.get('canal'),
                'publicado_en': video.get('publicado_en'),
                'recuperado_en': video.get('recuperado_en'),
                'fuente': video.get('fuente'),
                'video_id': video_id,
            }

            for destino, origen in (
                ('visualizaciones', 'visualizaciones'),
                ('me_gusta', 'me_gusta'),
                ('comentarios', 'comentarios_informados'),
            ):
                valor = video.get(origen)
                if (
                    isinstance(valor, (int, float))
                    and not isinstance(valor, bool)
                    and 0 <= valor < float('inf')
                ):
                    metricas_observadas[destino] = valor

            if (
                metricas_observadas.get('recuperado_en')
                and metricas_observadas.get('fuente')
                and any(
                    campo in metricas_observadas
                    for campo in ('visualizaciones', 'me_gusta', 'comentarios')
                )
            ):
                guardar('metricas', url, metricas_observadas)

            # La acreditación se realiza después de recuperar el documento y
            # las interacciones. Los comentarios son evidencia de terceros:
            # nunca bastan, por sí solos, para acreditar el contenido del video.
            documento = {'url': url, 'titulo': video.get('titulo') or '',
                         'descripcion': video.get('descripcion') or '', 'contenido': ''}
            anterior = previos.get(video_id, {})
            datos = {**(anterior.get('datos') or {}),
                     'plataforma': 'YOUTUBE', 'video_id': video_id,
                     'titulo': video.get('titulo'), 'descripcion': video.get('descripcion'),
                     'autor': video.get('canal'), 'canal_id': video.get('canal_id'),
                     'publicado_en': video.get('publicado_en'),
                     'recuperado_en': video.get('recuperado_en'), 'fuente': video.get('fuente')}
            for destino, origen in [('visualizaciones', 'visualizaciones'), ('me_gusta', 'me_gusta'),
                                    ('comentarios', 'comentarios_informados')]:
                if video.get(origen) is not None:
                    datos[destino] = video[origen]
            try:
                conversacion = servicio.obtener_comentarios(video_id)
                nuevos = [*conversacion.get('comentarios', []), *conversacion.get('respuestas', [])]
                consolidados = {str(c['identificador']): c for c in datos.get('interacciones_recuperadas', [])
                                if isinstance(c, dict) and c.get('identificador')}
                for c in nuevos:
                    if isinstance(c, dict) and c.get('id') and str(c.get('texto') or '').strip():
                        clave = str(c['id'])
                        consolidados[clave] = {
                            'plataforma': 'YOUTUBE', 'tipo': c.get('nivel'),
                            'identificador': clave, 'autor': c.get('autor'),
                            'texto': c.get('texto'), 'fecha_hora_original': c.get('publicado_en'),
                            'url': url, 'procedencia': 'YOUTUBE_DATA_API_V3',
                            'me_gusta': c.get('me_gusta'), 'parent_id': c.get('parent_id')}
                datos['interacciones_recuperadas'] = list(consolidados.values())
                datos['cobertura_documental'] = {k: v for k, v in conversacion.items()
                                                  if k not in ('comentarios', 'respuestas')}
            except (ErrorYoutubePublico, ValueError, OSError) as exc:
                datos['error_comentarios'] = type(exc).__name__
            # Conservar por separado el texto aportado por terceros para
            # auditoría, sin confundirlo con título/descripcion del emisor.
            textos_terceros = [
                {'identificador': c.get('identificador'), 'tipo': c.get('tipo'),
                 'texto': c.get('texto'), 'procedencia': c.get('procedencia')}
                for c in datos.get('interacciones_recuperadas', [])
                if isinstance(c, dict) and str(c.get('texto') or '').strip()
            ]
            # V3: solo el documento del emisor; canal y comentarios son metadatos.
            evaluacion = evaluar_documento(documento, marco)
            candidato = evaluacion['clasificacion'] == 'CANDIDATO_DOCUMENTAL'
            admitido = candidato and estado_temporal == 'DENTRO_PERIODO'
            motivo = evaluacion['motivo']
            if estado_temporal != 'DENTRO_PERIODO':
                motivo = f'{motivo} | Control temporal: {estado_temporal}'
            estado_admision = (
                'CANDIDATO_DOCUMENTAL' if admitido else
                estado_temporal if estado_temporal != 'DENTRO_PERIODO' else
                evaluacion['clasificacion']
            )
            previos[video_id] = {
                **anterior, 'url': url, 'plataforma': 'YOUTUBE', 'identificador_tecnico': video_id,
                'titulo_inventario': documento['titulo'], 'descripcion_inventario': documento['descripcion'],
                'documento_acreditacion': documento if admitido else None,
                'evaluacion_documental_v3': evaluacion,
                'clasificacion_documental': evaluacion['clasificacion'],
                'textos_terceros_auditoria': textos_terceros,
                'admision_informe_flash': {'admitido_preliminarmente': admitido,
                                            'estado': estado_admision, 'motivo': motivo},
                'estado_acreditacion_flash': 'CANDIDATO_DOCUMENTAL' if admitido else 'NO_ACREDITADO_O_PENDIENTE',
                'estado_temporal': estado_temporal, 'publicado_en': publicado or None,
                'datos': datos, 'interacciones_recuperadas': datos.get('interacciones_recuperadas', []),
                'comentarios_texto_recuperado': len(datos.get('interacciones_recuperadas', [])),
                'comentarios_informados': datos.get('comentarios'),
                'metricas_disponibles': {k: datos[k] for k in ('visualizaciones', 'me_gusta', 'comentarios')
                                        if isinstance(datos.get(k), (int, float)) and not isinstance(datos[k], bool)},
                'estado_recuperacion': 'NUEVOS', 'procedencia_recuperacion': 'YOUTUBE_DATA_API_V3',
                'origen_evidencia': 'DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO',
                'consulta_origen': (ids_nuevos.get(video_id) or {}).get('consulta_origen') or anterior.get('consulta_origen'),
            }
    # Los registros no recuperados conservan sus datos anteriores para auditoría.
    # No se ejecuta GLiNER ni se usa el EMM como filtro del complemento.
    diagnostico['documental_v3'] = {
        'candidatos': sum(e.get('clasificacion_documental') == 'CANDIDATO_DOCUMENTAL'
                          for e in previos.values()),
        'revision': sum(e.get('clasificacion_documental') == 'REVISION'
                        for e in previos.values()),
        'candidatos_en_periodo': sum(
            e.get('clasificacion_documental') == 'CANDIDATO_DOCUMENTAL'
            and e.get('estado_temporal') == 'DENTRO_PERIODO'
            for e in previos.values()),
    }
    diagnostico['nuevos'] = len(set(previos) - set(str(e.get('identificador_tecnico')) for e in anteriores))
    diagnostico['total_complementario'] = len(previos)
    return {'evidencias': list(previos.values()), 'diagnostico': diagnostico}
