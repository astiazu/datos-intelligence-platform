# app\api\routes\capturas_sociales_observacion.py

"""API de capturas sociales. Autenticación y tenant obligatorios."""
from uuid import UUID
import re
from app.services.capturas_sociales_service import leer_estado, escribir_estado
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.services.ejecucion_observacion_digital_service import EjecucionObservacionDigitalService
from app.services.capturas_sociales_service import registrar, procesar, listar, MAX_BYTES, carpeta_captura
from app.services.analisis_semantico_service import AnalisisSemanticoService
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
import json
from app.adquisicion_social.registro_adaptadores import FormatoNoSoportado

router = APIRouter(prefix='/observaciones-digitales-sociales', tags=['Capturas sociales'])
servicio = EjecucionObservacionDigitalService()


def comprobar(db: Session, usuario: Usuario, observacion_id: UUID, escritura: bool = False):
    observacion = servicio.observacion_repository.obtener_por_id(db, observacion_id)
    if observacion is None:
        raise HTTPException(status_code=404, detail='Observación no encontrada')
    if escritura:
        verificar_acceso_cliente(db, usuario, observacion.proyecto.cliente_id,
            roles_permitidos=(RolUsuarioCliente.ADMIN_CLIENTE, RolUsuarioCliente.OPERADOR))
    else:
        verificar_acceso_cliente(db, usuario, observacion.proyecto.cliente_id)
    return observacion


@router.get('/observacion/{observacion_id}/capturas')
def listar_capturas(observacion_id: UUID, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(get_current_user)):
    comprobar(db, usuario, observacion_id)
    return {'observacion_digital_id': str(observacion_id), 'capturas': listar(observacion_id)}


@router.post('/observacion/{observacion_id}/capturas', status_code=202)
async def cargar_captura(
    observacion_id: UUID,
    background_tasks: BackgroundTasks,
    archivo: UploadFile = File(...),
    plataforma: str = Form('FACEBOOK'),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    comprobar(db, usuario, observacion_id, escritura=True)

    plataforma_normalizada = plataforma.strip().upper()

    if plataforma_normalizada not in ('FACEBOOK', 'INSTAGRAM'):
        raise HTTPException(
            status_code=422,
            detail='La plataforma indicada no está admitida.',
        )

    datos = await archivo.read(MAX_BYTES + 1)

    try:
        estado = registrar(
            observacion_id,
            archivo.filename or 'captura.mhtml',
            datos,
            plataforma=plataforma_normalizada,
        )
    except (ValueError, FormatoNoSoportado) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if estado['estado'] == 'RECIBIDA':
        background_tasks.add_task(
            procesar,
            observacion_id,
            estado['captura_id'],
        )

    return estado


@router.get('/observacion/{observacion_id}/capturas/{captura_id}/informe-contextual')
def obtener_informe_contextual_historico(
    observacion_id: UUID,
    captura_id: str,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    comprobar(db, usuario, observacion_id)
    if len(captura_id) != 64 or any(c not in '0123456789abcdef' for c in captura_id):
        raise HTTPException(status_code=422, detail='Identificador de captura inválido.')
    ruta = carpeta_captura(observacion_id, captura_id) / 'informe.json'
    if not ruta.is_file():
        raise HTTPException(status_code=404, detail='La captura no tiene informe histórico guardado.')
    try:
        informe = json.loads(ruta.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=422, detail='El informe guardado es ilegible.') from exc
    if informe.get('tipo') != 'CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA':
        raise HTTPException(status_code=422, detail='La captura no es un informe histórico compatible.')
    try:
        ejecucion_id = UUID(str(informe.get('ejecucion_referencia')))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail='Referencia de ejecución inválida.') from exc
    ejecucion = db.get(EjecucionObservacionDigital, ejecucion_id)
    if ejecucion is None or ejecucion.observacion_digital_id != observacion_id:
        raise HTTPException(status_code=422, detail='La ejecución no pertenece a esta observación.')
    marco = (ejecucion.marco_snapshot or {}).get('marco_observacion')
    rectificacion = _leer_rectificacion(carpeta_captura(observacion_id, captura_id))
    if rectificacion and informe.get('fecha_publicacion') is None:
        # El contrato histórico original permanece intacto.
        respuesta = AnalisisSemanticoService().presentar_observatorio_historico(
            marco_congelado=str(marco or ''), informe=informe, captura_id=captura_id,
        )
        respuesta['fecha_publicacion'] = rectificacion['fecha_publicacion']
        respuesta['origen_fecha_publicacion'] = 'DECLARADA_OPERADOR'
        respuesta['compatibilidad_temporal'] = 'DENTRO_DEL_PERIODO'
        respuesta['advertencia'] = 'Fecha declarada por operador; publicación dentro del período. Evidencia aún no incorporada a la ejecución del corte.'
        return respuesta
    try:
        return AnalisisSemanticoService().presentar_observatorio_historico(
            marco_congelado=str(marco or ''),
            informe=informe,
            captura_id=captura_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/observacion/{observacion_id}/capturas/{captura_id}/informe-desde-analisis')
def informe_desde_analisis_existente(
    observacion_id: UUID, captura_id: str,
    db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    """Informe de evidencia REAL ya clasificada. Nunca llama al proveedor de IA."""
    from datetime import datetime, timezone
    from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml
    from app.adquisicion_social.normalizacion import normalizar_comentarios_facebook
    from app.adquisicion_social.adaptador_primer_corte import preparar_primer_corte
    from app.adquisicion_social.registro_adaptadores import adquirir_archivo
    from app.adquisicion_social.adaptador_primer_corte import preparar_corte_multifuente

    comprobar(db, usuario, observacion_id)
    if len(captura_id) != 64 or any(c not in '0123456789abcdef' for c in captura_id):
        raise HTTPException(status_code=422, detail='Identificador de captura inválido.')
    carpeta = carpeta_captura(observacion_id, captura_id)
    ruta = carpeta / 'analisis.json'
    if not ruta.is_file():
        raise HTTPException(status_code=409, detail='La captura no tiene análisis semántico persistido. No se puede fabricar un informe.')
    try:
        base = json.loads(ruta.read_text(encoding='utf-8'))
        corte_id = UUID(str(base['ejecucion_referencia']))
        corte = db.get(EjecucionObservacionDigital, corte_id)
        if corte is None or corte.observacion_digital_id != observacion_id:
            raise ValueError('El análisis no pertenece a esta observación.')
        marco = (corte.marco_snapshot or {}).get('marco_observacion')
        if not isinstance(marco, str) or not marco.strip():
            raise ValueError('No existe Marco congelado.')
        plataforma = base.get('plataforma', 'FACEBOOK')
        mhtml = carpeta / 'captura.mhtml'
        if plataforma == 'FACEBOOK':
            captura = leer_facebook_mhtml(str(mhtml))
            comentarios = normalizar_comentarios_facebook(captura)
            entrada, cobertura = preparar_primer_corte(
                captura, comentarios, ejecucion_id=corte_id,
                observacion_id=observacion_id, identidad=base['identidad'],
                marco_congelado=marco, fecha_captura=datetime.now(timezone.utc),
            )
            fecha = captura.get('fecha_publicacion')
        else:
            adquisicion = adquirir_archivo(str(mhtml), plataforma=plataforma)
            entrada, cobertura = preparar_corte_multifuente(
                adquisicion, ejecucion_id=corte_id,
                observacion_id=observacion_id, identidad=base['identidad'],
                marco_congelado=marco, fecha_captura=datetime.now(timezone.utc),
            )
            fecha = adquisicion.fecha_publicacion
        if fecha != base.get('fecha_publicacion'):
            raise ValueError('La fecha original no coincide con el análisis guardado.')
        respuesta = AnalisisSemanticoService().presentar_observatorio_desde_analisis(
            marco_congelado=marco, analisis=base, entrada=entrada,
            cobertura=cobertura, captura_id=captura_id,
        )
        rectificacion = _leer_rectificacion(carpeta)
        if rectificacion and base.get('fecha_publicacion') is None:
            fecha_rectificada = rectificacion['fecha_publicacion']
            fecha_desde = corte.fecha_desde.date()
            fecha_hasta = corte.fecha_hasta.date()
            from datetime import date
            compatible = fecha_desde <= date.fromisoformat(fecha_rectificada) <= fecha_hasta
            respuesta['fecha_publicacion'] = fecha_rectificada
            respuesta['origen_fecha_publicacion'] = 'DECLARADA_OPERADOR'
            respuesta['compatibilidad_temporal'] = 'DENTRO_DEL_PERIODO' if compatible else 'FUERA_DEL_PERIODO'
            respuesta['estado'] = 'ANALISIS_NO_INCORPORADO'
            respuesta['advertencia'] = (
                'Fecha de publicación declarada por operador, no extraída del MHTML. '
                + ('Dentro del período del corte; análisis aún no incorporado a su ejecución.' if compatible
                   else 'Fuera del período del corte.')
            )
        # Vinculación documental opcional. No cambia la ejecución ni el análisis.
        vinculacion = carpeta / 'vinculacion_corte.json'
        if vinculacion.is_file():
            vinculo = json.loads(vinculacion.read_text(encoding='utf-8'))
            if (vinculo.get('observacion_digital_id') == str(observacion_id)
                    and vinculo.get('ejecucion_id') == str(corte_id)
                    and vinculo.get('captura_analizada_id') == captura_id
                    and rectificacion is not None
                    and vinculo.get('identidad_publicacion') == rectificacion.get('identidad_publicacion')
                    and vinculo.get('capturas_relacionadas')
                    and captura_id in vinculo['capturas_relacionadas']
                    and vinculo.get('fecha_publicacion') == respuesta.get('fecha_publicacion')
                    and vinculo.get('origen_fecha') == 'DECLARADA_OPERADOR'
                    and respuesta.get('compatibilidad_temporal') == 'DENTRO_DEL_PERIODO'
                    and vinculo.get('tipo') == 'EVIDENCIA_SOCIAL_INCORPORADA'):
                respuesta['incorporacion_documental'] = True
                respuesta['estado'] = 'EVIDENCIA_SOCIAL_INCORPORADA'
                respuesta['advertencia'] = ('Evidencia social incorporada documentalmente al informe del corte; '
                                           'fecha declarada por operador. La ejecución del corte continúa pendiente.')
        # Sólo PostgreSQL acredita incorporación real; el vínculo JSON es documental.
        from sqlalchemy import select
        from app.models.evidencia_digital import EvidenciaDigital
        from app.models.publicacion_digital_observada import PublicacionDigitalObservada
        ids_informe = set(respuesta.get('evidencias_originales') or {})
        ids_db = set(db.scalars(select(EvidenciaDigital.external_id).join(
            PublicacionDigitalObservada,
            EvidenciaDigital.publicacion_id == PublicacionDigitalObservada.id,
        ).where(
            EvidenciaDigital.ejecucion_id == corte_id,
            PublicacionDigitalObservada.observacion_digital_id == observacion_id,
            PublicacionDigitalObservada.plataforma == plataforma,
            EvidenciaDigital.tipo == 'COMENTARIO_RED_SOCIAL',
            EvidenciaDigital.archivo_origen == str((carpeta / 'captura.mhtml').relative_to(carpeta.parent.parent.parent)),
        )).all())
        if ids_informe and ids_informe <= ids_db and respuesta.get('compatibilidad_temporal') != 'FUERA_DEL_PERIODO':
            respuesta['incorporacion_postgresql'] = True
            respuesta['estado'] = 'INCORPORADA_POSTGRESQL'
            respuesta['advertencia'] = ('Evidencias originales incorporadas a PostgreSQL en este corte. '
                'Las clasificaciones y referencias conversacionales permanecen en el análisis guardado.')
        return respuesta
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/observacion/{observacion_id}/capturas/{captura_id}/incorporar-al-corte')
def incorporar_captura_al_corte(
    observacion_id: UUID, captura_id: str,
    db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    """Transacción real; reutiliza validación del informe sin llamar a IA."""
    from datetime import datetime, timezone, date, time
    from app.services.persistencia_adquisicion_obs_digital_service import PersistenciaAdquisicionObsDigitalService
    from app.adquisicion_social.plataformas.facebook import leer_facebook_mhtml
    from app.adquisicion_social.registro_adaptadores import adquirir_archivo

    comprobar(db, usuario, observacion_id, escritura=True)
    if not re.fullmatch(r'[a-f0-9]{64}', captura_id):
        raise HTTPException(status_code=422, detail='Identificador de captura inválido.')
    carpeta = carpeta_captura(observacion_id, captura_id)
    if not (carpeta / 'analisis.json').is_file():
        raise HTTPException(status_code=409, detail='No existe análisis guardado.')
    # Esta función valida exhaustivamente MHTML, IDs, Marco y clasificaciones.
    informe = informe_desde_analisis_existente(observacion_id, captura_id, db, usuario)
    fecha_texto = informe.get('fecha_publicacion')
    if not fecha_texto or informe.get('compatibilidad_temporal') == 'FUERA_DEL_PERIODO':
        raise HTTPException(status_code=422, detail='La publicación no tiene fecha admisible.')
    fecha = datetime.combine(date.fromisoformat(fecha_texto[:10]), time.min, tzinfo=timezone.utc)
    plataforma = informe.get('plataforma')
    mhtml = carpeta / 'captura.mhtml'
    if plataforma == 'FACEBOOK':
        url = leer_facebook_mhtml(str(mhtml)).get('url_origen')
    else:
        url = adquirir_archivo(str(mhtml), plataforma=plataforma).url_origen
    try:
        resultado = PersistenciaAdquisicionObsDigitalService().incorporar_social_desde_informe(
            db, observacion_digital_id=observacion_id,
            ejecucion_id=UUID(informe['ejecucion_referencia']), informe=informe,
            archivo_origen=str(mhtml.relative_to(carpeta.parent.parent.parent)),
            url_publicacion=url, fecha_publicacion=fecha,
        )
        db.commit()
        return resultado
    except (ValueError, TypeError, KeyError) as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        db.rollback()
        raise


@router.post('/observacion/{observacion_id}/capturas/{captura_id}/reprocesar', status_code=202)
def reprocesar_captura(observacion_id: UUID, captura_id: str, background_tasks: BackgroundTasks,
                      db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    comprobar(db, usuario, observacion_id, escritura=True)
    if not re.fullmatch(r'[a-f0-9]{64}', captura_id):
        raise HTTPException(status_code=422, detail='Identificador de captura inválido.')
    carpeta = carpeta_captura(observacion_id, captura_id)
    if not (carpeta / 'captura.mhtml').is_file() or not (carpeta / 'estado.json').is_file():
        raise HTTPException(status_code=404, detail='Captura no encontrada.')
    estado = leer_estado(carpeta)
    if estado.get('estado') not in ('ERROR', 'RECIBIDA'):
        raise HTTPException(status_code=409, detail='Esta captura no admite reprocesamiento en su estado actual.')
    estado['estado'] = 'PROCESANDO'
    estado['fase_procesamiento'] = 'EN_COLA'
    estado['error'] = None
    escribir_estado(carpeta, estado)
    background_tasks.add_task(procesar, observacion_id, captura_id)
    return estado


def _leer_rectificacion(carpeta):
    """Metadato temporal complementario; no modifica el MHTML ni el análisis."""
    from datetime import date
    ruta = carpeta / 'rectificacion_fecha_publicacion.json'
    if not ruta.is_file():
        return None
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    if datos.get('origen') != 'DECLARADA_OPERADOR':
        raise HTTPException(
            status_code=422,
            detail='Origen de rectificación temporal incompatible.'
        )

    identidad = datos.get('identidad_publicacion')

    if not isinstance(identidad, str) or not identidad.strip():
        raise HTTPException(
            status_code=422,
            detail='La rectificación no identifica la publicación.'
        )
    date.fromisoformat(datos['fecha_publicacion'])
    return datos
