# app/api/routes/busqueda_digital.py

import httpx
from app.core.config import settings
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
import re
import csv
import json
import hashlib
import os
from google.genai.errors import ServerError
from pathlib import Path
from datetime import datetime, timezone, date
from collections import Counter
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.services.web.extractor_facebook_publico import ExtractorFacebookPublico
from app.services.web.recuperacion_facebook_publico import recuperar_facebook_publico
from app.services.web.extractor_metricas_sociales import (
    ExtractorMetricasSociales,
)
from app.services.web.extractor_youtube_publico import (
    ExtractorYoutubePublico, ErrorYoutubePublico,
)
from app.api.dependencies.auth import get_current_user
from app.models.usuario import Usuario
from app.services.buscador_contexto_provider import (
    BuscadorNoDisponibleError,
    ConsultaBusquedaContexto,
)
from app.services.buscador_contexto_web import BuscadorContextoWeb
from app.services.web.pertinencia_consulta import EvaluadorPertinenciaConsulta
from app.services.web.verificacion_marco_busqueda import evaluar_admision, interpretar_marco, marco_operativo, evaluar_acreditacion_contextual
from app.services.descubridor_youtube import DescubridorYoutube
from app.services.cache_adquisicion_digital import leer as leer_cache, guardar as guardar_cache
from app.services.periodos_busqueda_digital import (
    evaluar_estado_operativo, huella_marco, resolver_periodo,
    seleccionar_ejecucion_externa,
)

router = APIRouter(
    prefix="/busqueda-digital",
    tags=["Búsqueda Digital"],
)

class BusquedaDigitalInput(BaseModel):
    consulta: str = Field(min_length=2, max_length=2000)
    limite: int = Field(default=30, ge=1, le=200)
    modo: str = Field(default="continuar", pattern="^(consultar|continuar|actualizar)$")
    reiniciar: bool = False  # Reinicio explícito, sólo de esta consulta
    desde: date | None = None
    hasta: date | None = None
    ampliacion_historica: bool = False


class MetadataActualizacionBusqueda(BaseModel):
    metadata_busqueda: dict | None = None

# app/api/routes/busqueda_digital.py

def _extraer_temas_calientes(resultados: list[dict]) -> list[dict]:
    """Extrae términos frecuentes de títulos/descripciones sin usar IA.
    Devuelve un ranking de 10 términos, excluyendo stopwords, URLs y nombres de plataformas."""
    stopwords = {
        "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", 
        "en", "que", "y", "a", "por", "para", "con", "sin", "sobre", "tras",
        "al", "lo", "como", "más", "pero", "sus", "le", "ya", "o", "este",
        "esta", "entre", "cuando", "muy", "ser", "son", "fue", "han",
        "hay", "tiene", "desde", "hasta", "contra", "según", "durante",
        "https", "http", "www", "com", "ar", "net", "org",
        # NUEVO: Evitar que las plataformas ensucien el análisis
        "youtube", "instagram", "twitter", "facebook", "video", "canal", "vivo"
    }
    textos = []
    for r in resultados:
        if r.get("titulo"):
            textos.append(r["titulo"])
        if r.get("descripcion"):
            textos.append(r["descripcion"])
    
    palabras = []
    for t in textos:
        limpio = re.sub(r'<[^>]+>', ' ', t)
        limpio = re.sub(r'https?://\S+', '', limpio) # Eliminar URLs también
        limpio = re.sub(r'[^\w\sáéíóúñÁÉÍÓÚÑ]', ' ', limpio)
        for p in limpio.split():
            p_lower = p.lower().strip()
            if len(p_lower) > 3 and p_lower not in stopwords and not p_lower.isdigit():
                palabras.append(p_lower)
    
    conteo = Counter(palabras)
    return [{"termino": term, "frecuencia": freq} for term, freq in conteo.most_common(10)]

def _emm_paths(consulta: str) -> tuple[Path, Path, Path, Path]:
    """Archivos de la misma consulta; nunca mezclan búsquedas distintas."""
    from app.services.coordinador_recuperacion_digital import ruta_inventario
    inventario = ruta_inventario(consulta)
    auditoria = inventario.with_name(inventario.name.replace("inventario_", "no_admitidos_", 1))
    decisiones = inventario.with_name(inventario.name.replace("inventario_", "acreditaciones_emm_", 1)).with_suffix(".json")
    bitacora = inventario.with_name(inventario.name.replace("inventario_", "historial_emm_", 1)).with_suffix(".jsonl")
    return inventario, auditoria, decisiones, bitacora



def identidad_url(valor):
    # No descartar parámetros: algunos identifican publicaciones (p. ej. story_fbid).
    return str(valor or "").strip().rstrip("/").casefold()

def _emm_leer_vigentes(consulta: str) -> dict:
    """Lee acreditaciones vigentes con respaldo documental consistente."""
    _, _, archivo, _ = _emm_paths(consulta)
    if not archivo.is_file():
        return {}

    try:
        with archivo.open(encoding="utf-8") as f:
            registro = json.load(f)

        if not isinstance(registro, dict):
            return {}
        if str(registro.get("consulta") or "").strip().casefold() != consulta.strip().casefold():
            return {}

        admitidos = registro.get("admitidos")
        if not isinstance(admitidos, dict):
            return {}

        vigentes = {}

        for decision in admitidos.values():
            if not isinstance(decision, dict):
                continue
            if decision.get("estado") != "ADMITIDO_CONTEXTUAL":
                continue

            documento = decision.get("documento_acreditacion")
            if not isinstance(documento, dict):
                continue

            url = str(decision.get("url") or "").strip().rstrip("/").casefold()
            url_documento = str(documento.get("url") or "").strip().rstrip("/").casefold()
            if not url or url != url_documento or not any(
                isinstance(documento.get(campo), str) and documento[campo].strip()
                for campo in ("titulo", "descripcion", "contenido")
            ):
                continue

            vigentes[url] = dict(decision)

        return vigentes

    except (OSError, ValueError, TypeError):
        return {}


def _emm_escribir_csv_atomico(ruta: Path, filas: list[dict], campos: list[str]) -> None:
    temporal = ruta.with_name(f".{ruta.name}.{uuid4().hex}.tmp")
    try:
        with temporal.open("w", encoding="utf-8-sig", newline="") as f:
            escritor = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
            escritor.writeheader()
            escritor.writerows(filas)
        os.replace(temporal, ruta)
    finally:
        temporal.unlink(missing_ok=True)


def _emm_persistir_coordinacion(consulta: str, resultado: dict) -> dict:
    """Incorpora nuevas acreditaciones y conserva las vigentes."""
    import shutil
    inventario, auditoria, decisiones, bitacora = _emm_paths(consulta)
    if not inventario.is_file():
        raise FileNotFoundError("Inventario vigente no encontrado")

    def leer_csv(ruta):
        if not ruta.is_file():
            return [], []
        with ruta.open(encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            return list(lector), list(lector.fieldnames or [])

    def clave(fila):
        return str(fila.get("url") or "").strip().rstrip("/").casefold()

    filas_admitidas, campos = leer_csv(inventario)
    filas_auditoria, campos_auditoria = leer_csv(auditoria)
    admitidas = {clave(f): f for f in filas_admitidas if clave(f)}
    auditadas = {clave(f): f for f in filas_auditoria if clave(f)}
    if decisiones.is_file():
        registro_previo = json.loads(decisiones.read_text(encoding="utf-8"))
        if str(registro_previo.get("consulta") or "").strip().casefold() != consulta.strip().casefold():
            raise ValueError("Decisiones EMM pertenecen a otra consulta")
        anteriores = registro_previo.get("admitidos", {})
        if not isinstance(anteriores, dict):
            raise ValueError("Decisiones EMM inválidas")
    else:
        anteriores = {}
    actuales = dict(anteriores)
    vigentes = _emm_leer_vigentes(consulta)
    registros_en_revision = [
        identificador for identificador, decision in anteriores.items()
        if not isinstance(decision, dict)
        or (decision.get("estado") == "ADMITIDO_CONTEXTUAL" and clave(decision) not in vigentes)
    ]
    marco = marco_operativo(consulta)
    ahora = datetime.now(timezone.utc).isoformat()
    transiciones = []
    promovidas = []
    modificados = False

    # Una nueva acreditación solo se acepta con documento completo y revalidado.
    for evidencia in resultado.get("evidencias", []):
        if not isinstance(evidencia, dict):
            continue
        url = clave(evidencia)
        if not url or (url not in admitidas and url not in auditadas):
            continue
        if url in vigentes:
            continue
        documento = evidencia.get("documento_acreditacion")
        if not isinstance(documento, dict) or clave(documento) != url:
            continue
        evaluacion = evaluar_acreditacion_contextual([documento], marco)
        if evaluacion.get("estado") != "ADMITIDO_CONTEXTUAL":
            continue
        anterior = actuales.get(url)
        nuevo = {"url": evidencia["url"], "estado": "ADMITIDO_CONTEXTUAL",
                 "motivo": evaluacion.get("motivo"), "relacion": evaluacion.get("relacion"),
                 "territorio": evaluacion.get("territorio"),
                 "evidencias": evaluacion.get("evidencias") or [],
                 "evaluado_en": ahora, "origen": "COORDINADOR_ENRIQUECIDO",
                 "documento_acreditacion": documento}
        actuales[url] = nuevo
        vigentes[url] = nuevo
        estado_anterior = anterior.get("estado") if isinstance(anterior, dict) else None
        transiciones.append({**nuevo, "estado_anterior": estado_anterior or "NO_ACREDITADO"})
        modificados = True
        if url in auditadas:
            fila = auditadas.pop(url)
            admitidas[url] = {k: fila.get(k, "") for k in campos}
            promovidas.append(url)
            modificados = True
        fila = admitidas.get(url)
        if fila is not None:
            for campo in ("titulo", "descripcion", "contenido"):
                valor = str(documento.get(campo) or "")
                if valor and fila.get(campo) != valor:
                    fila[campo] = valor
                    modificados = True
            procedencia = str(documento.get("procedencia") or "")
            if procedencia and fila.get("procedencia_documental") != procedencia:
                fila["procedencia_documental"] = procedencia
                modificados = True

    estados_historicos = {
        clave(d): d["estado"] for d in actuales.values()
        if isinstance(d, dict) and clave(d) and d.get("estado") == "NO_ACREDITADO"
    }
    if not modificados:
        return {"promovidas": 0, "revocadas": 0, "decisiones_nuevas": 0,
                "escrituras": 0, "registros_en_revision": registros_en_revision,
                "estados_vigentes": {**estados_historicos, **dict.fromkeys(vigentes, "ADMITIDO_CONTEXTUAL")}}

    # Respaldos de las proyecciones; nunca se modifican las cachés de métricas.
    for archivo in (inventario, auditoria, decisiones):
        if archivo.is_file():
            shutil.copy2(archivo, archivo.with_name(f"{archivo.name}.snapshot_{uuid4().hex}.bak"))
    campos = list(dict.fromkeys([*campos, "titulo", "descripcion", "contenido", "procedencia_documental"]))
    campos_auditoria = list(dict.fromkeys([*campos_auditoria, *campos,
                                          "estado_emm", "motivo_emm", "relacion_emm", "encontrado_ahora"]))
    _emm_escribir_csv_atomico(inventario, list(admitidas.values()), campos)
    _emm_escribir_csv_atomico(auditoria, list(auditadas.values()), campos_auditoria)
    temporal = decisiones.with_name(f".{decisiones.name}.{uuid4().hex}.tmp")
    try:
        temporal.write_text(json.dumps({"consulta": consulta.strip(), "admitidos": actuales},
                                       ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporal, decisiones)
    finally:
        temporal.unlink(missing_ok=True)
    if transiciones:
        from app.services.historial_evaluaciones_digitales import registrar_evaluaciones
        registrar_evaluaciones(consulta, marco, [
            {"url": d["url"], "estado_anterior": d["estado_anterior"],
             "estado_nuevo": d["estado"], "motivo": d.get("motivo"),
             "relacion": d.get("relacion"), "territorio": d.get("territorio"),
             "referencias_documentales": d.get("evidencias"), "origen": d["origen"]}
            for d in transiciones])
        with bitacora.open("a", encoding="utf-8") as archivo:
            for decision in transiciones:
                archivo.write(json.dumps(decision, ensure_ascii=False) + "\n")
    return {"promovidas": len(promovidas), "revocadas": 0,
            "decisiones_nuevas": len(transiciones), "escrituras": 1,
            "registros_en_revision": registros_en_revision,
                "estados_vigentes": {**estados_historicos, **dict.fromkeys(vigentes, "ADMITIDO_CONTEXTUAL")}}


def _emm_sincronizar_flash(coordinacion: dict, consulta: str) -> None:
    """Reconstruye vistas Flash desde la decisión documental actual, sin tocar métricas."""
    vigentes = _emm_leer_vigentes(consulta)
    inventario_externo = coordinacion.get("inventario_externo")
    inventario_id = inventario_externo.get("inventario_id") if isinstance(inventario_externo, dict) else None

    def clave(e):
        return str(e.get("url") or "").strip().rstrip("/").casefold()
    for evidencia in coordinacion.get("evidencias", []):
        if not isinstance(evidencia, dict):
            continue
        importacion = evidencia.get("importacion_externa")
        externa_confirmada = (
            bool(inventario_id)
            and bool(evidencia.get("unidad_id"))
            and isinstance(importacion, dict)
            and importacion.get("inventario_id") == inventario_id
            and evidencia.get("pertinencia_indice_externo") == "CONFIRMADA"
        )
        admitida = clave(evidencia) in vigentes or externa_confirmada
        admision = evidencia.setdefault("admision_informe_flash", {})
        admision["admitido_preliminarmente"] = admitida
        if not admitida:
            evidencia["estado_flash"] = "NO_ADMITIDA"
    candidatas = [e for e in coordinacion.get("evidencias_informe_flash", [])
                  if e.get("admision_informe_flash", {}).get("admitido_preliminarmente")]
    coordinacion["evidencias_informe_flash"] = candidatas
    coordinacion["evidencias_no_admitidas_flash"] = [e for e in coordinacion.get("evidencias", [])
        if e not in candidatas and not e.get("duplicado_tecnico_flash")]
    coordinacion["conteo_no_admitidas_flash"] = len(coordinacion["evidencias_no_admitidas_flash"])
    # La vista completa del índice es independiente de la decisión EMM.
    # No modificar ni filtrar evidencias_indice_flash.
    coordinacion["evidencias_indice_flash"] = list(coordinacion.get("evidencias", []))
    coordinacion["conteo_indice_flash"] = len(coordinacion["evidencias_indice_flash"])
    _emm_actualizar_contadores_flash(coordinacion)


def _emm_actualizar_contadores_flash(coordinacion: dict) -> None:
    candidatas = coordinacion.get("evidencias_informe_flash", [])
    informe = coordinacion.setdefault("informe_flash", {})
    coordinacion["conteo_informe_flash"] = len(candidatas)
    informe["evidencias"] = candidatas
    informe["total_candidatas"] = len(candidatas)
    informe["total_no_admitidas"] = len(coordinacion.get("evidencias_no_admitidas_flash", []))
    informe["publicaciones_con_metricas"] = sum(bool(e.get("metricas_disponibles")) for e in candidatas)
    informe["candidatas_con_datos"] = sum(isinstance(e.get("datos"), dict) and bool(e["datos"]) for e in candidatas)
    informe["candidatas_pendientes"] = sum(not isinstance(e.get("datos"), dict) or not e["datos"] for e in candidatas)


def _construir_informe_final_desde_coordinacion(
    consulta: str,
    marco: dict,
    coordinacion: dict,
) -> dict:
    """Construye el Informe Final sin modificar evidencia ni decisiones EMM."""
    from app.services.informes.contrato_informe_final import (
        construir_informe_final,
    )

    _, archivo_auditoria, _, _ = _emm_paths(consulta)

    auditoria = []
    if archivo_auditoria.is_file():
        with archivo_auditoria.open(
            "r", encoding="utf-8-sig", newline=""
        ) as archivo:
            for fila in csv.DictReader(archivo):
                if (
                    str(fila.get("consulta") or "").strip().casefold()
                    == consulta.strip().casefold()
                ):
                    auditoria.append(dict(fila))

    return construir_informe_final(
        consulta=consulta,
        marco=marco,
        evidencias=coordinacion.get("evidencias") or [],
        decisiones_vigentes=_emm_leer_vigentes(consulta),
        auditoria=auditoria,
    )


@router.post("/buscar")
def buscar_digital(
    data: BusquedaDigitalInput,
    usuario: Usuario = Depends(get_current_user),
):
    texto = data.consulta.strip()
    if data.modo == "consultar" and data.reiniciar:
        raise HTTPException(status_code=422, detail="Consultar no permite reiniciar la búsqueda.")
    if data.desde and data.hasta and data.desde > data.hasta:
        raise HTTPException(status_code=422, detail="La fecha inicial es posterior a la final")
    print(
        f"[BUSQUEDA CONTROL] modo={data.modo} "
        f"reiniciar={data.reiniciar} limite={data.limite}",
        flush=True,
    )
    try:
        marco = marco_operativo(texto)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not marco["entidades"]:
        raise HTTPException(status_code=422, detail="La búsqueda requiere una entidad no vacía.")
    fingerprint = huella_marco(marco)
    continuidad_previa = leer_cache("continuidad_busqueda", fingerprint)
    inventario_previo = (
        continuidad_previa.get("contenido") if continuidad_previa else None
    )
    periodo_original_previo = (
        (inventario_previo or {}).get("periodo_original")
    )
    periodo_original_previo_valido = False
    if isinstance(periodo_original_previo, dict):
        try:
            desde_original_previo = date.fromisoformat(
                str(periodo_original_previo.get("desde"))
            )
            hasta_original_previo = date.fromisoformat(
                str(periodo_original_previo.get("hasta"))
            )
        except (TypeError, ValueError):
            pass
        else:
            periodo_original_previo_valido = (
                desde_original_previo <= hasta_original_previo
            )
    try:
        externo = seleccionar_ejecucion_externa(_ARCHIVO_INDICES, marco)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if (
        data.ampliacion_historica
        and externo is None
        and continuidad_previa is None
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "No existe una continuidad DATOS previa que ampliar"
            ),
        )
    if (
        data.modo != "consultar"
        and continuidad_previa is not None
        and str((inventario_previo or {}).get("identidad_inventario") or "").startswith(
            "DATOS:"
        )
        and not periodo_original_previo_valido
        and (data.desde is None or data.hasta is None)
    ):
        incidencia = (
            "El período original de la continuidad DATOS "
            + (
                "no es recuperable"
                if periodo_original_previo is None
                else "es inválido, incompleto o está invertido"
            )
        )
        raise HTTPException(status_code=409, detail=incidencia)
    if externo and not (
        inventario_previo
        and inventario_previo.get("identidad_inventario") == externo.get("identidad_inventario")
    ):
        inventario_previo = externo
    try:
        metadata_busqueda = resolver_periodo(
            marco, desde=data.desde, hasta=data.hasta,
            inventario=inventario_previo,
            ampliacion_historica=data.ampliacion_historica,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    identidad = metadata_busqueda.get("identidad_inventario")
    es_datos = str(identidad or "").startswith("DATOS:")
    incidencia_periodo_original = None

    if es_datos:
        if periodo_original_previo is None:
            incidencia_periodo_original = (
                "El período original de la continuidad DATOS "
                "no es recuperable"
            )
        else:
            periodo_original_valido = True
            if not isinstance(periodo_original_previo, dict):
                periodo_original_valido = False
            else:
                desde_original = periodo_original_previo.get("desde")
                hasta_original = periodo_original_previo.get("hasta")
                try:
                    desde_original = date.fromisoformat(str(desde_original))
                    hasta_original = date.fromisoformat(str(hasta_original))
                except (TypeError, ValueError):
                    periodo_original_valido = False
                else:
                    if desde_original > hasta_original:
                        periodo_original_valido = False
            if periodo_original_valido:
                metadata_busqueda["periodo_original"] = dict(
                    periodo_original_previo
                )
            else:
                incidencia_periodo_original = (
                    "El período original de la continuidad DATOS "
                    "es inválido, incompleto o está invertido"
                )

        if incidencia_periodo_original:
            metadata_busqueda["incidencia_periodo_original"] = (
                incidencia_periodo_original
            )
            if (
                data.modo != "consultar"
                and continuidad_previa is not None
                and (data.desde is None or data.hasta is None)
            ):
                raise HTTPException(
                    status_code=409,
                    detail=incidencia_periodo_original,
                )
            if periodo_original_previo is None and not inventario_previo:
                periodo_solicitado = metadata_busqueda.get(
                    "periodo_solicitado"
                )
                if periodo_solicitado is not None:
                    try:
                        desde_original = date.fromisoformat(
                            str(periodo_solicitado.get("desde"))
                        )
                        hasta_original = date.fromisoformat(
                            str(periodo_solicitado.get("hasta"))
                        )
                    except (AttributeError, TypeError, ValueError):
                        raise HTTPException(
                            status_code=422,
                            detail=(
                                "El período inicial resuelto no es válido"
                            ),
                        ) from None
                    if desde_original > hasta_original:
                        raise HTTPException(
                            status_code=422,
                            detail=(
                                "El período inicial resuelto está invertido"
                            ),
                        )
                    metadata_busqueda["periodo_original"] = {
                        "desde": desde_original.isoformat(),
                        "hasta": hasta_original.isoformat(),
                    }
                    metadata_busqueda.pop(
                        "incidencia_periodo_original", None
                    )
                    incidencia_periodo_original = None

    if data.modo == "consultar":
        ultima_ventana = (inventario_previo or {}).get("ventana_ultima_ejecucion")
        if ultima_ventana:
            metadata_busqueda["ventana_efectiva_descubrimiento"] = ultima_ventana
    periodo = metadata_busqueda["ventana_efectiva_descubrimiento"]
    desde_clave = periodo["desde"] if periodo else "SIN_LIMITE_INICIAL"
    hasta_clave = periodo["hasta"] if periodo else "SIN_LIMITE_FINAL"
    clave = (
        f"b62313-descubrimiento-v4|{fingerprint}|{texto.casefold()}|"
        f"desde={desde_clave}|hasta={hasta_clave}"
    )
    previo = None if data.reiniciar else leer_cache("busquedas", clave)
    guardada = dict(previo["contenido"]) if previo else None
    diagnostico_anterior = (guardada or {}).get("diagnostico_web") or {}
    # Una solicitud de continuar o actualizar ejecuta descubrimiento web real.
    # Consultar conserva el comportamiento de lectura sin nueva búsqueda.
    # Los resultados anteriores permanecen disponibles para acumulación.
    ejecutar = (
        data.reiniciar
        or data.modo in ("continuar", "actualizar")
    )
                
    origen_web = "GUARDADOS" if not ejecutar else "NUEVOS"
    diagnostico_web = diagnostico_anterior if not ejecutar else None
    guardado_en_web = previo["guardado_en"] if previo else None

    if ejecutar:
        buscador = BuscadorContextoWeb()
        try:
            # Una búsqueda nueva recorre automáticamente las operaciones del plan.
            # El límite es de seguridad, no un criterio de completitud.
            continuidad = diagnostico_anterior if data.modo == "continuar" else None
            resultados = []
            firmas_vistas = set()
            for lote in range(30 if data.modo == "actualizar" else 1):
                nuevos = buscador.buscar_multifuente(
                    ConsultaBusquedaContexto(texto=texto), limite=200,
                    continuidad=continuidad, presupuesto=10, marco=marco,
                    periodo=periodo,
                )
                resultados.extend(nuevos)
                diagnostico_lote = getattr(buscador, "diagnostico_busqueda", {}) or {}
                pendientes = diagnostico_lote.get("operaciones_pendientes") or []
                if not pendientes:
                    break
                firma = json.dumps(pendientes, sort_keys=True, ensure_ascii=False)
                if firma in firmas_vistas:
                    diagnostico_lote["estado"] = "PARCIAL_SIN_AVANCE"
                    break
                firmas_vistas.add(firma)
                continuidad = diagnostico_lote
            else:
                diagnostico_lote["estado"] = "PARCIAL_LIMITE_SEGURIDAD"
            buscador.diagnostico_busqueda = diagnostico_lote
        except BuscadorNoDisponibleError:
            resultados = []
            diagnostico_web = getattr(buscador, "diagnostico_busqueda", {
                "estado": "NO_DISPONIBLE", "consultas_fallidas": [],
            })
        else:
            diagnostico_web = getattr(buscador, "diagnostico_busqueda", None)
        # No perder resultados guardados cuando falla una actualización.
        acumulados = {}
        for r in ([] if data.reiniciar else (guardada or {}).get("resultados", [])):
            if isinstance(r, dict) and r.get("url"):
                acumulados[str(r["url"]).strip().rstrip("/").casefold()] = dict(r)
        for r in resultados:
            def valor(campo):
                return r.get(campo) if isinstance(r, dict) else getattr(r, campo, None)

            url = str(valor("url") or "").strip()
            if not url:
                continue

            identidad = url.rstrip("/").casefold()
            nuevo = {
                "url": url,
                "titulo": valor("titulo") or "",
                "descripcion": valor("descripcion") or "",
                "consulta_origen": valor("consulta") or "",
                "eje_origen": valor("eje") or "",
                "pregunta_origen": valor("pregunta") or "",
            }
            if identidad in acumulados:
                anterior_url = acumulados[identidad]
                for campo, valor in nuevo.items():
                    if valor and not anterior_url.get(campo):
                        anterior_url[campo] = valor
            else:
                acumulados[identidad] = nuevo
        respuesta = {
            "consulta": texto, "proveedor": buscador.nombre,
            "estado": "CON_RESULTADOS" if acumulados else "SIN_RESULTADOS",
            "total": len(acumulados), "resultados": list(acumulados.values()),
            "diagnostico_web": diagnostico_web,
            "metadata_busqueda": metadata_busqueda,
        }
        estado_operativo = evaluar_estado_operativo([diagnostico_web])
        operativa_completa = bool(ejecutar) and estado_operativo["estado_operativo"] == "COMPLETADA"
        ventana = metadata_busqueda["ventana_efectiva_descubrimiento"]
        clave_ventana = f"{ventana['desde']}..{ventana['hasta']}"
        pendientes_previas = list(inventario_previo.get("ventanas_pendientes") or []) if inventario_previo else []
        pendientes_previas = [p for p in pendientes_previas if p.get("clave") != clave_ventana]
        if not operativa_completa:
            pendientes_previas.append({
                "clave": clave_ventana, "desde": ventana["desde"], "hasta": ventana["hasta"],
                "estado": "PENDIENTE_REINTENTO", "diagnostico": diagnostico_web,
            })
        limite_previo = (inventario_previo or {}).get("limite_operativo_descubrimiento")
        limite_nuevo = ventana["hasta"] if operativa_completa else limite_previo
        if operativa_completa and limite_previo:
            limite_nuevo = max(str(limite_previo), str(ventana["hasta"]))
        metadata_busqueda.update({
            "proveedores": {
                "web": diagnostico_web,
                "youtube": diagnostico_youtube if "diagnostico_youtube" in locals() else None,
            },
            "estado_operativo": "COMPLETADA" if operativa_completa else "PARCIAL_O_PENDIENTE",
            "ventanas_pendientes": pendientes_previas,
            "limite_operativo_descubrimiento": limite_nuevo,
            "cobertura_temporal": "NO_ACREDITADA",
            "fecha_ejecucion_descubrimiento": datetime.now(timezone.utc).isoformat(),
            "ventana_ultima_ejecucion": ventana,
            "fecha_actualizacion_metricas": metadata_busqueda.get("fecha_actualizacion_metricas"),
            "fecha_consolidacion": datetime.now(timezone.utc).isoformat(),
            "identidad_consolidacion": str(uuid4()),
        })
        respuesta["metadata_busqueda"] = metadata_busqueda
        # Persistir también estados parciales: sirven para reanudar.
        registro_guardado = guardar_cache("busquedas", clave, respuesta)
        guardado_en_web = registro_guardado["guardado_en"]
    else:
        respuesta = guardada or {
            "consulta": texto, "proveedor": "BuscadorContextoWeb",
            "estado": "SIN_RESULTADOS", "total": 0, "resultados": [],
            "diagnostico_web": {"estado": "SIN_EJECUTAR"},
        }
        diagnostico_web = respuesta.get("diagnostico_web")
        if es_datos and incidencia_periodo_original:
            metadata_consulta = dict(
                respuesta.get("metadata_busqueda") or {}
            )
            metadata_consulta.pop("periodo_original", None)
            metadata_consulta["incidencia_periodo_original"] = (
                incidencia_periodo_original
            )
            respuesta["metadata_busqueda"] = metadata_consulta
        elif es_datos and "periodo_original" in metadata_busqueda:
            metadata_consulta = dict(
                respuesta.get("metadata_busqueda") or {}
            )
            metadata_consulta["periodo_original"] = dict(
                metadata_busqueda["periodo_original"]
            )
            metadata_consulta.pop("incidencia_periodo_original", None)
            respuesta["metadata_busqueda"] = metadata_consulta

    clave_youtube = (
        f"youtube-contextual-v4|{fingerprint}|{texto.casefold()}|40|4|20|"
        f"desde={desde_clave}|hasta={hasta_clave}"
    )
    previo_youtube = (
        None
        if data.reiniciar or data.modo == "actualizar"
        else leer_cache("busquedas", clave_youtube)
    )
    estado_youtube = "GUARDADOS" if previo_youtube else "PENDIENTE"
    youtube = DescubridorYoutube()
    diagnostico_youtube = None
    if previo_youtube is not None:
        videos = previo_youtube["contenido"].get("resultados", [])
        diagnostico_youtube = previo_youtube["contenido"].get("diagnostico")
    elif data.modo != "consultar" and youtube.esta_configurado():
        try:
            encontrados, diagnostico_youtube = youtube.buscar_contextual(
                ConsultaBusquedaContexto(texto=texto), limite=40,
                max_consultas=4, por_consulta=20, periodo=periodo,
            )
            videos = [
                {
                    "url": str(r["url"]),
                    "titulo": r.get("titulo"),
                    "descripcion": r.get("descripcion"),
                }
                if isinstance(r, dict)
                else {
                    "url": str(r.url),
                    "titulo": r.titulo,
                    "descripcion": r.descripcion,
                }
                for r in encontrados
            ]
            if diagnostico_youtube["consultas_fallidas"] == 0:
                guardar_cache("busquedas", clave_youtube, {
                    "resultados": videos, "diagnostico": diagnostico_youtube,
                })
                estado_youtube = "CONSULTADO"
            else:
                estado_youtube = "PARCIAL"
        except BuscadorNoDisponibleError:
            videos = []
            estado_youtube = "NO_DISPONIBLE"
    else:
        videos = []
        estado_youtube = "NO_CONFIGURADO"

    if ejecutar:
        metadata_busqueda["proveedores"]["youtube"] = diagnostico_youtube or {"estado": estado_youtube}
        fallidas_youtube = (diagnostico_youtube or {}).get("consultas_fallidas", 0)
        if isinstance(fallidas_youtube, list):
            hay_fallas_youtube = bool(fallidas_youtube)
        else:
            hay_fallas_youtube = bool(fallidas_youtube)
        if estado_youtube == "PARCIAL" or hay_fallas_youtube:
            ventana_fallida = metadata_busqueda["ventana_efectiva_descubrimiento"]
            clave_fallida = f"{ventana_fallida['desde']}..{ventana_fallida['hasta']}"
            pendientes = list(metadata_busqueda.get("ventanas_pendientes") or [])
            existente = next((p for p in pendientes if p.get("clave") == clave_fallida), None)
            incidencia = {"estado": estado_youtube, "diagnostico": diagnostico_youtube}
            if existente:
                existente.setdefault("incidencias_proveedor", {})["youtube"] = incidencia
            else:
                pendientes.append({**ventana_fallida, "clave": clave_fallida,
                                   "estado": "PENDIENTE_REINTENTO",
                                   "incidencias_proveedor": {"youtube": incidencia}})
            metadata_busqueda["ventanas_pendientes"] = pendientes
            metadata_busqueda["estado_operativo"] = "PARCIAL_O_PENDIENTE"
            metadata_busqueda["limite_operativo_descubrimiento"] = (
                inventario_previo or {}
            ).get("limite_operativo_descubrimiento")
        respuesta["metadata_busqueda"] = metadata_busqueda
        guardar_cache("continuidad_busqueda", fingerprint, {
            **metadata_busqueda,
            "identidad_inventario": metadata_busqueda["identidad_inventario"],
            "origen": (inventario_previo or {}).get("origen", "DATOS"),
            "limite_operativo_descubrimiento": metadata_busqueda["limite_operativo_descubrimiento"],
            "ventanas_pendientes": metadata_busqueda["ventanas_pendientes"],
        })

    # Inventario acumulativo por consulta exacta, independiente del límite de pantalla.
    # Los registros históricos nunca se confunden con hallazgos de esta ejecución.
    carpeta_csv = Path(__file__).resolve().parents[3] / "storage" / "busqueda_digital" / "exportaciones"
    identificador = hashlib.sha256(texto.casefold().encode("utf-8")).hexdigest()[:16]
    destino_csv = carpeta_csv / f"inventario_{identificador}.csv"
    destino_no_admitidos = carpeta_csv / f"no_admitidos_{identificador}.csv"
    destino_candidatos = carpeta_csv / f"candidatos_{identificador}.csv"
    campos = [
        "consulta", "url", "plataforma", "titulo", "descripcion",
        "descubierto_en", "ultima_aparicion_en",
        "metodo_descubrimiento", "fuente_hallazgo",
        "consulta_origen", "eje_origen", "pregunta_origen",
        "consultas_origen", "contenido", "procedencia_documental",
    ]

    # CONSULTAR es estrictamente de solo lectura: no reevalúa, no migra cachés,
    # no reescribe CSV ni modifica metadatos de procedencia.
    if data.modo == "consultar" and not data.reiniciar:
        from app.services.historial_evaluaciones_digitales import BASE as base_evaluaciones

        def leer_filas(ruta):
            if not ruta.is_file():
                return {}
            with ruta.open(encoding="utf-8-sig", newline="") as archivo:
                filas = {}
                for fila in csv.DictReader(archivo):
                    url = str(fila.get("url") or "").strip()
                    if url and str(fila.get("consulta") or "").strip().casefold() == texto.casefold():
                        datos = filas.setdefault(url, {})
                        for campo, valor in fila.items():
                            if valor and not datos.get(campo):
                                datos[campo] = valor
                        datos["url"] = url
                return filas

        from app.services.web.extractor_metricas_sociales import ExtractorMetricasSociales

        candidatos_guardados = leer_filas(destino_candidatos)
        admitidos_guardados = leer_filas(destino_csv)
        auditoria_guardada = leer_filas(destino_no_admitidos)
        vigentes = {
            str(decision.get("url") or "").strip(): decision
            for decision in _emm_leer_vigentes(texto).values()
        }
        evaluaciones = {}
        bitacora = base_evaluaciones / f"evaluaciones_{identificador}.jsonl"
        if bitacora.is_file():
            with bitacora.open(encoding="utf-8") as archivo:
                for linea in archivo:
                    try:
                        evento = json.loads(linea)
                    except ValueError:
                        continue
                    if (isinstance(evento, dict)
                            and str(evento.get("consulta") or "").strip().casefold() == texto.casefold()
                            and str(evento.get("url") or "").strip()
                            and evento.get("estado_nuevo")):
                        evaluaciones[str(evento["url"]).strip()] = {
                            k: evento.get(k) for k in
                            ("estado_nuevo", "motivo", "entidad", "relacion", "territorio", "registrado_en")
                        }

        combinados_consulta = []
        for clave_fila in dict.fromkeys([*candidatos_guardados, *admitidos_guardados, *auditoria_guardada]):
            admitida = clave_fila in admitidos_guardados
            auditada = clave_fila in auditoria_guardada
            proyecciones = {
                "Candidatos": candidatos_guardados.get(clave_fila, {}),
                "Admitidas": admitidos_guardados.get(clave_fila, {}),
                "Auditoría": auditoria_guardada.get(clave_fila, {}),
            }
            fila = {}
            for proyeccion in proyecciones.values():
                for campo, valor in proyeccion.items():
                    if valor and not fila.get(campo):
                        fila[campo] = valor
            campos_documento = ("titulo", "descripcion", "contenido", "procedencia_documental", "publicado_en")
            documentacion_complementaria = [
                {"origen": origen, **{k: proyeccion[k] for k in campos_documento if proyeccion.get(k)}}
                for origen, proyeccion in proyecciones.items()
                if any(proyeccion.get(k) and proyeccion[k] != fila.get(k) for k in campos_documento)
            ]
            acreditacion = vigentes.get(clave_fila)
            plataforma = str(fila.get("plataforma") or "").upper()
            url_original = fila["url"]
            # Identificador derivable de la URL, separado de identidad acreditada.
            identificador_tecnico = None
            try:
                if plataforma == "YOUTUBE":
                    identificador_tecnico = ExtractorYoutubePublico.identificar_video(url_original)
                elif plataforma == "FACEBOOK":
                    identificador_tecnico = ExtractorFacebookPublico.identificar_publicacion(url_original)
                elif plataforma == "INSTAGRAM":
                    identificador_tecnico = ExtractorMetricasSociales.identificar_publicacion(url_original)
            except ValueError:
                pass
            motivo = auditoria_guardada.get(clave_fila, {}).get("motivo_emm") if auditada and not admitida else None
            if admitida and not auditada:
                motivo = (acreditacion or evaluaciones.get(clave_fila) or {}).get("motivo")
            combinados_consulta.append({
                **{k: fila.get(k, "") for k in campos},
                "publicado_en": fila.get("publicado_en") or None,
                "encontrado_ahora": False,
                "admitido_analisis": admitida if admitida != auditada else None,
                "admision_contextual": {
                    "motivo": motivo,
                    "relacion": (acreditacion or evaluaciones.get(clave_fila) or {}).get("relacion"),
                },
                "auditoria_guardada": {
                    "motivo_admision": motivo,
                    "conflicto_admision": admitida and auditada,
                    "motivo_auditoria": auditoria_guardada.get(clave_fila, {}).get("motivo_emm"),
                    "documentacion_complementaria": documentacion_complementaria,
                    "identificador_tecnico_url": identificador_tecnico,
                    "evaluacion_registrada": evaluaciones.get(clave_fila),
                    "acreditacion_documental": acreditacion,
                    "incluida_flash": None,
                },
            })
        return {
            **respuesta,
            "resultados": combinados_consulta,
            "total": len(combinados_consulta),
            "estado": "CON_RESULTADOS" if combinados_consulta else "SIN_RESULTADOS",
            "origen_datos": "GUARDADOS",
            "guardado_en": guardado_en_web,
            "cobertura_youtube": estado_youtube,
            "diagnostico_youtube": diagnostico_youtube,
            "diagnostico_web": diagnostico_web,
            "temas_calientes": [],
            "cobertura_inventario": {
                "actuales": 0, "historicos": len(combinados_consulta),
                "acumulados": len(combinados_consulta),
            },
            "marco_operativo": marco,
            "control_marco": {
                "admitidos": sum(f["admitido_analisis"] is True for f in combinados_consulta),
                "no_admitidos_por_motivo": dict(Counter(
                    f["auditoria_guardada"]["motivo_admision"] for f in combinados_consulta
                    if f["admitido_analisis"] is False and f["auditoria_guardada"]["motivo_admision"]
                )),
                "archivo_no_admitidos": destino_no_admitidos.name,
                "reiniciado": False,
            },
        }

    carpeta_csv.mkdir(parents=True, exist_ok=True)
    momento = datetime.now(timezone.utc).isoformat()
    # Sólo son actuales las URLs observadas en esta ejecución, no las de caché.
    actuales = []

    if ejecutar:
        for r in resultados:
            def valor(campo):
                return r.get(campo) if isinstance(r, dict) else getattr(r, campo, None)

            url = str(valor("url") or "").strip()
            if not url:
                continue

            actuales.append({
                "url": url,
                "titulo": valor("titulo") or "",
                "descripcion": valor("descripcion") or "",
                "consulta_origen": valor("consulta") or "",
                "eje_origen": valor("eje") or "",
                "pregunta_origen": valor("pregunta") or "",
            })
        urls_actuales = {identidad_url(r["url"]) for r in actuales}
        for video in (videos if estado_youtube == "CONSULTADO" else []):
            identidad = identidad_url(video["url"])
            if identidad not in urls_actuales:
                actuales.append(video)
                urls_actuales.add(identidad)

    # B6.23.12.7.2: descubrir URLs de publicaciones X citadas en documentos
    # públicos ya encontrados. Sólo enlaces verificables; nunca inventar métricas.
    # Máximo 8 documentos y 1 MB por respuesta, sin seguir redirecciones.
    from ipaddress import ip_address
    from urllib.parse import urlsplit, urlunsplit
    import socket

    def _host_publico(host: str) -> bool:
        if not host or host == "localhost" or host.endswith((".local", ".internal")):
            return False
        try:
            direcciones = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            return bool(direcciones) and all(
                ip_address(item[4][0]).is_global for item in direcciones
            )
        except (OSError, ValueError):
            return False

    def _url_post_x(enlace: str) -> str | None:
        try:
            p = urlsplit(enlace)
            host = (p.hostname or "").casefold()
            if p.scheme not in ("https", "http") or host not in (
                "x.com", "www.x.com", "twitter.com", "www.twitter.com",
                "mobile.twitter.com",
            ):
                return None
            match = re.fullmatch(r"/([A-Za-z0-9_]{1,15})/status/(\d+)(?:/)?", p.path)
            if not match:
                return None
            return f"https://x.com/{match.group(1)}/status/{match.group(2)}"
        except ValueError:
            return None

    nuevos_x = []
    fuentes_examinadas = 0
    fuentes_candidatas = [
        item for item in actuales
        if (urlparse(str(item.get("url", ""))).hostname or "").casefold()
        not in ("x.com", "www.x.com", "twitter.com", "www.twitter.com",
                "instagram.com", "www.instagram.com", "facebook.com",
                "www.facebook.com", "youtube.com", "www.youtube.com", "youtu.be")
    ]
    for documento in fuentes_candidatas[:8]:
        pagina = str(documento.get("url") or "")
        parsed = urlparse(pagina)
        if parsed.scheme != "https" or not _host_publico(parsed.hostname or ""):
            continue
        try:
            with httpx.Client(timeout=7.0, follow_redirects=False,
                              headers={"User-Agent": "Mozilla/5.0"}) as cliente:
                with cliente.stream("GET", pagina) as response:
                    if response.status_code != 200 or "text/html" not in response.headers.get("content-type", "").lower():
                        continue
                    trozos = []
                    tamano = 0
                    for trozo in response.iter_bytes():
                        tamano += len(trozo)
                        if tamano > 1_000_000:
                            trozos = []
                            break
                        trozos.append(trozo)
                    if not trozos:
                        continue
                    html = b"".join(trozos).decode("utf-8", errors="replace")
            fuentes_examinadas += 1
            soup = BeautifulSoup(html, "html.parser")
            enlaces = [a.get("href", "") for a in soup.select("a[href]")]
            enlaces += [e.get("src", "") for e in soup.select("iframe[src]")]
            # También enlaces textuales en el HTML, incluso cuando están incrustados.
            enlaces += re.findall(r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[^\s\"'<>]+", html)
            for enlace in enlaces:
                enlace = str(enlace).replace("&amp;", "&")
                url_x = _url_post_x(urljoin(pagina, enlace))
                if not url_x:
                    continue
                identidad = identidad_url(url_x)
                if identidad in urls_actuales:
                    continue
                urls_actuales.add(identidad)
                nuevos_x.append({
                    "url": url_x,
                    "titulo": f"Publicación de X citada en {parsed.hostname}",
                    "descripcion": "Referencia original encontrada en documento público; contenido y métricas no verificados.",
                    "metodo_descubrimiento": "INDIRECTO_DOCUMENTO",
                    "fuente_hallazgo": pagina,
                })
        except (httpx.HTTPError, OSError, ValueError) as exc:
            print(f"[X INDIRECTO] documento no recuperable: {type(exc).__name__}", flush=True)
    actuales.extend(nuevos_x)
    print(f"[X INDIRECTO] documentos={fuentes_examinadas}; publicaciones={len(nuevos_x)}", flush=True)

    # URLs encontradas en la ejecución actual.
    # Se inicializa antes de recuperar y evaluar los históricos.
    urls_actuales = {
        identidad_url(item.get("url"))
        for item in actuales
        if item.get("url")
    }

    inventario = {}
    if data.reiniciar:
        _, _, archivo_emm_vigente, _ = _emm_paths(texto)
        if archivo_emm_vigente.is_file():
            os.replace(archivo_emm_vigente, archivo_emm_vigente.with_name(f"{archivo_emm_vigente.name}.anterior_{uuid4().hex}.bak"))
        for anterior_csv in (destino_csv, destino_no_admitidos):
            if anterior_csv.exists():
                archivo_archivado = carpeta_csv / f"{anterior_csv.stem}.anterior_{uuid4().hex[:12]}.bak"
                os.replace(anterior_csv, archivo_archivado)
    if destino_csv.exists():
        with destino_csv.open("r", encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                identidad = identidad_url(fila.get("url"))
                if identidad:
                    inventario[identidad] = {k: fila.get(k, "") for k in campos}

    # Reevaluar rechazos de la sesión vigente al continuar, usando el EMM actual.
    # El reinicio archiva este CSV antes de llegar aquí; no lee sesiones previas.
    # Los registros admitidos existentes tienen prioridad sobre la auditoría.
    pendientes_reevaluados = set()
    if not data.reiniciar and destino_no_admitidos.exists():
        with destino_no_admitidos.open("r", encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                if str(fila.get("consulta") or "").strip().casefold() != texto.casefold():
                    continue
                identidad = identidad_url(fila.get("url"))
                if not identidad or identidad in inventario:
                    continue
                # Reutilizar exclusivamente evidencia original, sin copiar estados EMM.
                inventario[identidad] = {k: fila.get(k, "") for k in campos}
                pendientes_reevaluados.add(identidad)
    if pendientes_reevaluados:
        print(f"[EMM REEVALUACION] candidatos_previos={len(pendientes_reevaluados)}", flush=True)

    # Migrar CSV anteriores (candidatos_<hash consulta|limite>.csv) de esta consulta.
    # No modificarlos ni eliminarlos: son evidencias históricas.
    for anterior in []:  # Migración histórica deshabilitada: no mezclar sesiones
        with anterior.open("r", encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                if str(fila.get("consulta", "")).strip().casefold() != texto.casefold():
                    continue
                identidad = identidad_url(fila.get("url"))
                if identidad and identidad not in inventario:
                    inventario[identidad] = {k: fila.get(k, "") for k in campos}
    
    # B6.23.12.5: recuperar descubrimientos de la cache historica.
    # Solo se aceptan registros de la misma consulta completa.
    # No se modifican ni eliminan los archivos de cache.
    carpeta_cache = (
        Path(__file__).resolve().parents[3]
        / "storage" / "cache_busqueda_digital" / "busquedas"
    )

    historicos_cache = 0
    archivos_revisados = 0

    if False and carpeta_cache.is_dir():  # Cachés históricas excluidas de la sesión operativa
        for archivo_cache in carpeta_cache.glob("*.json"):
            try:
                with archivo_cache.open("r", encoding="utf-8") as archivo:
                    registro = json.load(archivo)

                contenido = registro.get("contenido", {})
                if not isinstance(contenido, dict):
                    continue

                if (
                    str(contenido.get("consulta", "")).strip().casefold()
                    != texto.casefold()
                ):
                    continue

                resultados_cache = contenido.get("resultados", [])
                if not isinstance(resultados_cache, list):
                    continue

                archivos_revisados += 1
                fecha_historica = registro.get("guardado_en") or ""

                for item in resultados_cache:
                    if not isinstance(item, dict):
                        continue

                    url = str(item.get("url") or "").strip()
                    parsed = urlparse(url)

                    if (
                        parsed.scheme not in ("http", "https")
                        or not parsed.hostname
                    ):
                        continue

                    identidad = identidad_url(url)
                    if (
                        not identidad
                        or identidad in inventario
                    ):
                        continue

                    host = parsed.hostname.lower()
                    plataforma = next(
                        (
                            nombre
                            for dominio, nombre in (
                                ("instagram.com", "INSTAGRAM"),
                                ("facebook.com", "FACEBOOK"),
                                ("youtube.com", "YOUTUBE"),
                                ("youtu.be", "YOUTUBE"),
                                ("x.com", "X"),
                                ("twitter.com", "X"),
                            )
                            if host == dominio
                            or host.endswith("." + dominio)
                        ),
                        "WEB",
                    )

                    inventario[identidad] = {
                        "consulta": texto,
                        "url": url,
                        "plataforma": plataforma,
                        "titulo": item.get("titulo") or "",
                        "descripcion": item.get("descripcion") or "",
                        "descubierto_en": fecha_historica,
                        "ultima_aparicion_en": "",
                        "metodo_descubrimiento": "CACHE_HISTORICA",
                        "fuente_hallazgo": "",
                        "consulta_origen": item.get("consulta_origen") or "",
                        "eje_origen": item.get("eje_origen") or "",
                        "pregunta_origen": item.get("pregunta_origen") or "",
                    }
                    historicos_cache += 1

            except (OSError, ValueError, TypeError) as exc:
                print(
                    f"[BUSQUEDA CACHE HISTORICA] "
                    f"archivo={archivo_cache.name}; "
                    f"error={type(exc).__name__}",
                    flush=True,
                )

    if data.reiniciar and (historicos_cache or archivos_revisados):
        raise RuntimeError("Reinicio contaminado por caché histórica")

    print(
        f"[BUSQUEDA CACHE HISTORICA] "
        f"archivos_coincidentes={archivos_revisados}; "
        f"enlaces_incorporados={historicos_cache}",
        flush=True,
    )
    consultas_por_url = {}

    for item in actuales:
        identidad = identidad_url(item.get("url"))
        consulta_origen = str(item.get("consulta_origen") or "").strip()

        if identidad and consulta_origen:
            consultas_por_url.setdefault(identidad, set()).add(consulta_origen)

    for item in actuales:
        identidad = identidad_url(item["url"])
        host = (urlparse(item["url"]).hostname or "").lower()
        plataforma = next((nombre for dominio, nombre in (("instagram.com", "INSTAGRAM"), ("facebook.com", "FACEBOOK"), ("youtube.com", "YOUTUBE"), ("youtu.be", "YOUTUBE"), ("x.com", "X"), ("twitter.com", "X")) if host == dominio or host.endswith("." + dominio)), "WEB")
        if identidad not in inventario:
            inventario[identidad] = {"consulta": texto, "url": item["url"], "plataforma": plataforma, "titulo": item.get("titulo") or "", "descripcion": item.get("descripcion") or "", "descubierto_en": momento, "ultima_aparicion_en": momento, "metodo_descubrimiento": item.get("metodo_descubrimiento") or "DIRECTO", "fuente_hallazgo": (
            item.get("fuente_hallazgo")
                or ("DuckDuckGo" if not item.get("metodo_descubrimiento") else "")
                ), "consulta_origen": item.get("consulta_origen") or "", "eje_origen": item.get("eje_origen") or "", "pregunta_origen": item.get("pregunta_origen") or ""}
        else:
            fila = inventario[identidad]
            if (
                fila.get("metodo_descubrimiento") == "DIRECTO"
                and not fila.get("fuente_hallazgo")
            ):
                fila["fuente_hallazgo"] = "DuckDuckGo"            

            fila["ultima_aparicion_en"] = momento
            if item.get("fuente_hallazgo") and not fila.get("fuente_hallazgo"):
                fila["fuente_hallazgo"] = item["fuente_hallazgo"]
                if not fila.get("metodo_descubrimiento"):
                    fila["metodo_descubrimiento"] = (
                        item.get("metodo_descubrimiento") or "INDIRECTO_DOCUMENTO"
                    )
            for campo in ("consulta_origen", "eje_origen", "pregunta_origen"):
                if item.get(campo) and not fila.get(campo):
                    fila[campo] = item[campo]
            for campo in ("titulo", "descripcion"):
                if item.get(campo) and not fila.get("procedencia_documental"):
                    fila[campo] = item[campo]

    for identidad, fila in inventario.items():
        try:
            anteriores = json.loads(fila.get("consultas_origen") or "[]")
            if not isinstance(anteriores, list):
                anteriores = []
        except (ValueError, TypeError):
            anteriores = []

        consultas = {
            str(consulta).strip()
            for consulta in anteriores
            if isinstance(consulta, str) and consulta.strip()
        }

        consulta_original = str(fila.get("consulta_origen") or "").strip()
        if consulta_original:
            consultas.add(consulta_original)

        consultas.update(consultas_por_url.get(identidad, set()))

        fila["consultas_origen"] = json.dumps(
            sorted(consultas),
            ensure_ascii=False,
        )

    # Acreditaciones documentales persistidas por el coordinador, solo sesión vigente.
    emm_vigentes = {} if data.reiniciar else _emm_leer_vigentes(texto)

    # Inventario documental completo, independiente de la acreditación preliminar.
    # El CSV admitido sigue intacto como contrato del coordinador/Informe Flash.
    _emm_escribir_csv_atomico(destino_candidatos, list(inventario.values()), campos)

    # EMM: entidad sola = búsqueda abierta. Con relaciones, entidad +
    # contexto O territorio de al menos una faceta; auditoría separada.
    admitidos = {}
    no_admitidos = {}
    rechazados_por_motivo = Counter()
    for identidad, fila in inventario.items():
        permitido, motivo, relacion = evaluar_admision(
            fila.get("titulo"), fila.get("descripcion"), marco
        )
        decision_previa = emm_vigentes.get(identidad)
        if decision_previa and decision_previa.get("estado") == "ADMITIDO_CONTEXTUAL":
            permitido = True
        if permitido:
            admitidos[identidad] = fila
        else:
            rechazados_por_motivo[motivo] += 1
            no_admitidos[identidad] = {
                **fila,
                "estado_emm": "NO_ACREDITADO",
                "motivo_emm": motivo,
                "relacion_emm": relacion,
                "encontrado_ahora": str(identidad in urls_actuales).lower(),
            }

    # Bitácora histórica independiente de las proyecciones mutables.
    # Registrar TODAS las evaluaciones (incluidas las negativas y las reiteradas).
    from app.services.historial_evaluaciones_digitales import registrar_evaluaciones
    estados_previos = {}
    for ruta_previa, estado_previo in (
        (destino_csv, "ADMITIDO_CONTEXTUAL"),
        (destino_no_admitidos, "NO_ACREDITADO"),
    ):
        if ruta_previa.is_file():
            with ruta_previa.open("r", encoding="utf-8-sig", newline="") as archivo:
                for fila_previa in csv.DictReader(archivo):
                    clave_previa = identidad_url(fila_previa.get("url"))
                    if clave_previa:
                        estados_previos[clave_previa] = estado_previo
    eventos = []
    for clave_evidencia, fila_evidencia in inventario.items():
        es_admitido = clave_evidencia in admitidos
        _, motivo_evaluacion, relacion_evaluacion = evaluar_admision(
            fila_evidencia.get("titulo"), fila_evidencia.get("descripcion"), marco
        )
        eventos.append({
            "url": fila_evidencia.get("url"),
            "estado_anterior": estados_previos.get(clave_evidencia),
            "estado_nuevo": "ADMITIDO_CONTEXTUAL" if es_admitido else "NO_ACREDITADO",
            "motivo": motivo_evaluacion,
            "relacion": relacion_evaluacion,
            "fuente_hallazgo": fila_evidencia.get("fuente_hallazgo"),
            "titulo_observado": fila_evidencia.get("titulo"),
            "descripcion_observada": fila_evidencia.get("descripcion"),
            "encontrado_ahora": clave_evidencia in urls_actuales,
            "acreditacion_previa_reutilizada": clave_evidencia in emm_vigentes and es_admitido,
        })
    registrar_evaluaciones(texto, marco, eventos)

    # Conservar las versiones anteriores antes de reemplazar las proyecciones CSV.
    import shutil
    for anterior in (destino_csv, destino_no_admitidos):
        if anterior.is_file():
            shutil.copy2(anterior, anterior.with_name(f"{anterior.name}.snapshot_{uuid4().hex}.bak"))

    # Dos archivos independientes: la auditoría nunca alimenta el informe.
    # No confundir falta de evidencia textual con identidad definitivamente ajena.
    campos_no_admitidos = [*campos, "estado_emm", "motivo_emm", "relacion_emm", "encontrado_ahora"]
    temporal_no_admitidos = carpeta_csv / f".{identificador}.no_admitidos.{uuid4().hex}.tmp"
    try:
        with temporal_no_admitidos.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=campos_no_admitidos)
            escritor.writeheader()
            escritor.writerows(no_admitidos.values())
        os.replace(temporal_no_admitidos, destino_no_admitidos)
    finally:
        temporal_no_admitidos.unlink(missing_ok=True)

    recuperados_reevaluacion = len(pendientes_reevaluados.intersection(admitidos))
    if pendientes_reevaluados:
        print(
            f"[EMM REEVALUACION] admitidos_recuperados={recuperados_reevaluacion}; "
            f"permanecen_no_admitidos={len(pendientes_reevaluados) - recuperados_reevaluacion}",
            flush=True,
        )
    candidatos_completos = dict(inventario)
    inventario = admitidos
    urls_actuales_admitidos = urls_actuales.intersection(inventario)

    print(f"[EMM CSV] admitidos={len(inventario)} no_admitidos={dict(rechazados_por_motivo)} archivo_auditoria={destino_no_admitidos.name}", flush=True)

    # Escritura atómica. Un fallo de escritura no destruye el inventario anterior.
    temporal_csv = carpeta_csv / f".{identificador}.{uuid4().hex}.tmp"
    try:
        with temporal_csv.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(inventario.values())
        os.replace(temporal_csv, destino_csv)
    finally:
        temporal_csv.unlink(missing_ok=True)

    combinados = []
    for identidad, fila in candidatos_completos.items():
        combinados.append({"url": fila["url"], "titulo": fila["titulo"], "descripcion": fila["descripcion"], "encontrado_ahora": identidad in urls_actuales, "descubierto_en": fila["descubierto_en"], "metodo_descubrimiento": fila.get("metodo_descubrimiento", ""), "fuente_hallazgo": fila.get("fuente_hallazgo", ""), "consulta_origen": fila.get("consulta_origen", ""), "eje_origen": fila.get("eje_origen", ""), "pregunta_origen": fila.get("pregunta_origen", ""), "consultas_origen": fila.get("consultas_origen", "[]")})
    # Evaluación textual preliminar. NO equivale a verificación de identidad,
    # territorio ni relación personal; tampoco descarta enlaces del inventario.
    evaluador = EvaluadorPertinenciaConsulta()
    for item in combinados:
        resultado = evaluador.evaluar(
            item.get("titulo") or "", item.get("descripcion") or "", texto
        )
        # Una sola puerta de admisión: el segundo evaluador queda como diagnóstico.
        permitido, motivo, relacion = evaluar_admision(
            item.get("titulo"), item.get("descripcion"), marco
        )
        decision_persistida = emm_vigentes.get(identidad_url(item.get("url")))
        if decision_persistida and decision_persistida.get("estado") == "ADMITIDO_CONTEXTUAL":
            permitido, motivo, relacion = True, decision_persistida.get("motivo") or "RELACION_COMPLETA_ACREDITADA", decision_persistida.get("relacion") or ""
        item["admitido_analisis"] = permitido
        item["estado_evaluacion"] = "ADMITIDO_PRELIMINAR" if permitido else "REVISION_DOCUMENTAL_PENDIENTE"
        item["admision_contextual"] = {"motivo": motivo, "relacion": relacion}
        item["pertinencia_preliminar"] = {
            "estado": resultado.estado,
            "score": resultado.score,
            "motivo": resultado.motivo,
            "relaciones_matcheadas": resultado.relaciones_matcheadas,
            "metodo": "COINCIDENCIA_TEXTUAL_NO_VERIFICADA",
        }
    # Primero los actuales, luego históricos, sin alterar el inventario guardado.
    combinados.sort(key=lambda r: not r["encontrado_ahora"])
    temas_calientes = _extraer_temas_calientes([r for r in combinados if r["encontrado_ahora"] and r["admitido_analisis"]])
    print(f"[PERTINENCIA] admitidos={sum(r['admitido_analisis'] for r in combinados)} excluidos={sum(not r['admitido_analisis'] for r in combinados)}", flush=True)
    total_historicos = len(combinados) - len(urls_actuales)
    print(f"[BUSQUEDA INVENTARIO] actuales={len(urls_actuales)} historicos={total_historicos} acumulados={len(combinados)}", flush=True)

    # Una sola acción: descubrimiento + enriquecimiento + acreditación + Flash.
    # Las fechas desconocidas permanecen en auditoría, nunca se convierten en cero.
    from app.services.coordinador_recuperacion_digital import CoordinadorRecuperacionDigital
    coordinacion = CoordinadorRecuperacionDigital().ejecutar(texto, marco=marco)
    coordinacion["persistencia_emm"] = _emm_persistir_coordinacion(texto, coordinacion)

    _emm_sincronizar_flash(coordinacion, texto)
    # Reconciliar también la respuesta de búsqueda y sus indicadores.
    decisiones_finales = _emm_leer_vigentes(texto)
    for item in combinados:
        url = identidad_url(item.get("url"))
        # Una revocación documental prevalece sobre el cribado textual anterior.
        decision = coordinacion["persistencia_emm"]["estados_vigentes"].get(url)
        if decision == "NO_ACREDITADO":
            item["admitido_analisis"] = False
            item["estado_evaluacion"] = "NO_ACREDITADO"
            item["admision_contextual"] = {"motivo": "REVALIDACION_DOCUMENTAL_NO_ACREDITADA", "relacion": ""}
        elif url in decisiones_finales:
            item["admitido_analisis"] = True
            item["estado_evaluacion"] = "ADMITIDO_CONTEXTUAL"
            item["admision_contextual"] = {"motivo": decisiones_finales[url].get("motivo"),
                                           "relacion": decisiones_finales[url].get("relacion")}

    if data.desde or data.hasta:
        flash = []
        pendientes_fecha = []
        fuera_periodo = []
        for evidencia in coordinacion.get("evidencias_informe_flash", []):
            bruto = (evidencia.get("datos") or {}).get("publicado_en") if isinstance(evidencia.get("datos"), dict) else None
            bruto = bruto or evidencia.get("publicado_en")
            try:
                publicada = date.fromisoformat(str(bruto)[:10])
            except (ValueError, TypeError):
                pendientes_fecha.append(evidencia)
                evidencia["estado_temporal"] = "FECHA_NO_ACREDITADA"
                continue
            if (data.desde and publicada < data.desde) or (data.hasta and publicada > data.hasta):
                fuera_periodo.append(evidencia)
                evidencia["estado_temporal"] = "FUERA_PERIODO"
            else:
                evidencia["estado_temporal"] = "DENTRO_PERIODO"
                flash.append(evidencia)
        coordinacion["evidencias_informe_flash"] = flash
        coordinacion["conteo_informe_flash"] = len(flash)
        coordinacion["informe_flash"]["evidencias"] = flash
        _emm_actualizar_contadores_flash(coordinacion)
        coordinacion["cobertura_temporal"] = {
            "desde": data.desde.isoformat() if data.desde else None,
            "hasta": data.hasta.isoformat() if data.hasta else None,
            "dentro": len(flash), "sin_fecha_acreditada": len(pendientes_fecha),
            "fuera": len(fuera_periodo),
        }
    # Temas del informe: exclusivamente evidencias acreditadas y dentro del
    # período, nunca títulos del inventario no admitido.
    urls_flash = {str(e.get("url") or "").strip().rstrip("/").casefold()
                  for e in coordinacion.get("evidencias_informe_flash", [])}
    documentos_flash = []
    for evidencia in coordinacion.get("evidencias_informe_flash", []):
        documento = evidencia.get("documento_acreditacion") or {}
        if isinstance(documento, dict):
            documentos_flash.append({"titulo": documento.get("titulo") or evidencia.get("titulo_inventario"),
                                     "descripcion": documento.get("descripcion") or evidencia.get("descripcion_inventario")})
    temas_calientes = _extraer_temas_calientes(documentos_flash)
    # Diagnóstico explícito: no confundir corpus descubierto con Flash acreditado.
    coordinacion["cobertura_flash"] = {
        "descubiertos": len(combinados),
        "acreditados_en_periodo": len(urls_flash),
        "pendientes_o_no_acreditados": len(combinados) - len(urls_flash),
        "operaciones_pendientes": len((diagnostico_web or {}).get("operaciones_pendientes") or []),
    }
    informe_final = _construir_informe_final_desde_coordinacion(
        texto, marco, coordinacion
    )    
    return {
        **respuesta,
        "coordinacion": coordinacion,
        "informe_final": informe_final,        
        "resultados": combinados,
        "total": len(combinados),
        "estado": "CON_RESULTADOS" if combinados else "SIN_RESULTADOS",
        "origen_datos": origen_web,
        "guardado_en": guardado_en_web,
        "cobertura_youtube": estado_youtube,
        "diagnostico_youtube": diagnostico_youtube,
        "diagnostico_web": diagnostico_web,
        "temas_calientes": temas_calientes,
        "cobertura_inventario": {"actuales": len(urls_actuales), "historicos": total_historicos, "acumulados": len(combinados)},
        "marco_operativo": marco,
        "control_marco": {"admitidos": sum(bool(r.get("admitido_analisis")) for r in combinados), "candidatos_totales": len(candidatos_completos), "archivo_candidatos": destino_candidatos.name, "no_admitidos_por_motivo": dict(rechazados_por_motivo), "archivo_no_admitidos": destino_no_admitidos.name, "reiniciado": data.reiniciar},
    }

class RecuperacionInventarioInput(BaseModel):
    consulta: str = Field(min_length=2, max_length=2000)
    actualizar: bool = False
    solo_documental: bool = False
    presupuesto_documental: int = Field(default=10, ge=0, le=30)


@router.post("/recuperar-inventario")
def recuperar_inventario_coordinado(
    data: RecuperacionInventarioInput,
    usuario: Usuario = Depends(get_current_user),
):
    """Coordina inventario multifuente ya persistido; no redescubre ni atribuye identidad.

    Facebook permanece pausado; otras fuentes sin adaptador quedan pendientes.
    No incorpora evidencias a cortes ni ejecuta análisis semántico.
    """
    from app.services.coordinador_recuperacion_digital import CoordinadorRecuperacionDigital
    try:
        if data.solo_documental:
            if not settings.documental_laboratorio_habilitado:
                raise HTTPException(status_code=403, detail="Modo documental de laboratorio deshabilitado")
            try:
                return CoordinadorRecuperacionDigital().recuperar_documentacion_pendiente(
                    data.consulta, titular=str(usuario.id),
                    vigentes=_emm_leer_vigentes(data.consulta),
                    presupuesto=data.presupuesto_documental, identidad_url=identidad_url,
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        resultado = CoordinadorRecuperacionDigital().ejecutar(
            data.consulta, actualizar=data.actualizar,
        )
        # Compatibilidad con el contrato previo: una coordinación sin decisiones
        # EMM estructuradas se devuelve intacta (incluidas pruebas con adaptadores
        # simulados). No se intenta persistir ni crear un inventario ficticio.
        # Una ejecución real con decisiones EMM conserva la validación estricta
        # del inventario en _emm_persistir_coordinacion.
        evidencias = resultado.get("evidencias", [])
        tiene_evaluacion_emm = any(
            isinstance(e, dict)
            and isinstance(e.get("verificacion_marco"), dict)
            and bool(e["verificacion_marco"].get("estado"))
            for e in evidencias
        )
        if tiene_evaluacion_emm:
            resultado["persistencia_emm"] = _emm_persistir_coordinacion(
                data.consulta, resultado
            )

            _emm_sincronizar_flash(resultado, data.consulta)

            resultado["informe_final"] = (
                _construir_informe_final_desde_coordinacion(
                    data.consulta,
                    marco_operativo(data.consulta),
                    resultado,
                )
            )

        return resultado
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/recuperar-inventario/youtube")
def recuperar_inventario_youtube(
    data: RecuperacionInventarioInput,
    usuario: Usuario = Depends(get_current_user),
):
    from app.services.coordinador_recuperacion_digital import recuperar_youtube_inventario
    try:
        return recuperar_youtube_inventario(data.consulta, actualizar=data.actualizar)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

class MetricasDigitalInput(BaseModel):
    url: str = Field(min_length=15, max_length=500)
    actualizar: bool = False  # Solo una acción explícita omite la caché.


@router.post("/metricas/evolucion")
def consultar_evolucion_metricas_digitales(
    data: MetricasDigitalInput,
    usuario: Usuario = Depends(get_current_user),
):
    """Consulta histórica de solo lectura por publicación."""
    from app.services.evolucion_metricas_digitales_service import (
        evolucion_publicacion,
    )

    try:
        return evolucion_publicacion(data.url.strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

class EvolucionRedesInput(BaseModel):
    urls: list[str] = Field(min_length=1, max_length=1000)
    inventario_id: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{24}$",
    )

@router.post("/metricas/evolucion-redes")
def consultar_evolucion_redes(
    data: EvolucionRedesInput,
    usuario: Usuario = Depends(get_current_user),
):
    """Series longitudinales del informe. Solo lectura."""
    from app.services.evolucion_metricas_digitales_service import (
        evolucion_publicacion,
    )

    publicaciones = []
    errores = []

    urls = list(
        dict.fromkeys(
            u.strip()
            for u in data.urls
            if u.strip()
        )
    )

    for url in urls:
        try:
            resultado = evolucion_publicacion(url)
        except (ValueError, TypeError) as exc:
            errores.append({
                "url": url,
                "motivo": str(exc),
            })
            continue

        publicaciones.append(resultado)

    respuesta = {
        "publicaciones": publicaciones,
        "total_publicaciones": len(publicaciones),
        "errores": errores,
    }

    if data.inventario_id is not None:
        from app.services.evolucion_metricas_inventario_service import (
            leer_evolucion_inventario,
        )

        try:
            evolucion_inventario = leer_evolucion_inventario(
                data.inventario_id,
                urls,
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail=str(exc),
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc

        respuesta["evolucion_inventario"] = evolucion_inventario

    return respuesta
        
@router.post("/metricas/historico")
def consultar_historico_metricas_digitales(
    data: MetricasDigitalInput,
    usuario: Usuario = Depends(get_current_user),
):
    from app.services.cache_adquisicion_digital import historial_metricas
    clave = data.url.strip()
    facebook_id = ExtractorFacebookPublico.identificar_publicacion(clave)
    clave_cache = f"facebook-dom-b6236-v1|{facebook_id}" if facebook_id else clave
    observaciones = historial_metricas(clave_cache)
    return {
        "url": clave,
        "total_observaciones": len(observaciones),
        "observaciones": [
            {"guardado_en": r["guardado_en"], **r["contenido"]}
            for r in observaciones
        ],
    }


@router.post("/metricas")
def consultar_metricas_digitales(
    data: MetricasDigitalInput,
    usuario: Usuario = Depends(get_current_user),
):
    # ... (Este bloque queda exactamente igual, no lo toqué)
    clave = data.url.strip()
    parsed = urlparse(clave)
    video_id = (
        ExtractorYoutubePublico.identificar_video(clave)
        if parsed.scheme == "https" else None
    )
    es_instagram = (
        parsed.scheme == "https"
        and parsed.hostname in {"instagram.com", "www.instagram.com"}
        and parsed.path.startswith(("/p/", "/reel/"))
    )
    facebook_id = ExtractorFacebookPublico.identificar_publicacion(clave)
    from app.services.web.extractor_metricas_sociales import identificar_perfil_instagram
    usuario_perfil = identificar_perfil_instagram(clave)
    if usuario_perfil:
        from app.services.coordinador_recuperacion_digital import recuperar_perfil_instagram_publico
        perfil = recuperar_perfil_instagram_publico({"url": clave}, actualizar=data.actualizar)
        return {"plataforma": "INSTAGRAM", "tipo": "PERFIL", **perfil,
                "identidad_verificada": False, "metricas_atribuibles": False}
    if not video_id and not es_instagram and not facebook_id:
        raise HTTPException(status_code=400, detail="URL social no admitida.")

    clave_cache = f"facebook-dom-b6236-v1|{facebook_id}" if facebook_id else clave
    # Identificador estable de diagnóstico; no imprimir URLs completas ni tokens.
    diag_id = hashlib.sha256(clave.encode("utf-8")).hexdigest()[:12]
    diag_plataforma = "FACEBOOK" if facebook_id else ("YOUTUBE" if video_id else "INSTAGRAM")
    print(f"[METRICAS INICIO] plataforma={diag_plataforma} id={diag_id} actualizar={data.actualizar}", flush=True)
    previo = leer_cache("metricas", clave_cache)
    if previo is not None and not data.actualizar:
        print(f"[METRICAS OK] plataforma={diag_plataforma} id={diag_id} origen=CACHE", flush=True)
        return {**previo["contenido"], "origen_datos": "GUARDADOS",
                "guardado_en": previo["guardado_en"]}


    if facebook_id:
        resultado = recuperar_facebook_publico(
            {"url": clave},
            actualizar=data.actualizar,
        )

        if resultado["estado"] in {
            "NUEVOS",
            "GUARDADOS",
            "GUARDADOS_CON_ERROR_ACTUALIZACION",
        } and isinstance(resultado.get("datos"), dict):
            return {
                **resultado["datos"],
                "origen_datos": resultado["estado"],
                "guardado_en": resultado.get("guardado_en"),
            }

        raise HTTPException(
            status_code=503,
            detail={
                "codigo": resultado.get(
                    "error_tipo", resultado["estado"]
                ),
                "mensaje": (
                    "No se pudieron recuperar contadores "
                    "públicos de Facebook."
                ),
            },
        )

    if parsed.scheme == "https":
        if video_id:
            try:
                videos = ExtractorYoutubePublico().obtener_videos([video_id])
            except (ErrorYoutubePublico, ValueError) as exc:
                print(
                    f"[METRICAS ERROR] plataforma=YOUTUBE id={diag_id} "
                    f"codigo=EXTRACTOR tipo={type(exc).__name__} "
                    f"detalle={str(exc)[:250]!r}",
                    flush=True,
                )
                raise HTTPException(
                    status_code=503,
                    detail="No se pudo recuperar las métricas públicas de YouTube.",
                ) from exc
            if not videos:
                print(f"[METRICAS SIN_DATOS] plataforma=YOUTUBE id={diag_id} codigo=VIDEO_NO_DISPONIBLE", flush=True)
                raise HTTPException(status_code=404, detail="Video no disponible en YouTube.")
            video = videos[0]
            respuesta = {
                "plataforma": "YOUTUBE",
                "autor": video["canal"],
                "publicado_en": video["publicado_en"],
                "me_gusta": video["me_gusta"],
                "me_gusta_aproximado": False,
                "comentarios": video["comentarios_informados"],
                "visualizaciones": video["visualizaciones"],
                "recuperado_en": video["recuperado_en"],
                "fuente": video["fuente"],
            }
            print(f"[METRICAS OK] plataforma=YOUTUBE id={diag_id} origen=API", flush=True)
            registro = guardar_cache("metricas", clave, respuesta)
            return {**respuesta, "origen_datos": "NUEVOS",
                    "guardado_en": registro["guardado_en"]}

    if (
        parsed.scheme != "https"
        or parsed.hostname not in {
            "instagram.com",
            "www.instagram.com",
        }
        or not parsed.path.startswith(("/p/", "/reel/"))
    ):
        raise HTTPException(
            status_code=400,
            detail="Solo se admiten publicaciones públicas de Instagram o videos de YouTube.",
        )

    try:
        with httpx.Client(
            timeout=20,
            follow_redirects=False,
            headers={"User-Agent": "Mozilla/5.0"},
        ) as client:
            response = client.get(data.url.strip())
            response.raise_for_status()

        if "text/html" not in response.headers.get(
            "content-type", ""
        ).lower():
            raise ValueError("La respuesta no es HTML.")

        datos = ExtractorMetricasSociales().extraer(
            url=data.url.strip(),
            html=response.text,
        )

    except (httpx.HTTPError, ValueError) as exc:
        codigo = (f"HTTP_{exc.response.status_code}" if isinstance(exc, httpx.HTTPStatusError)
                  else ("RED_O_TIMEOUT" if isinstance(exc, httpx.RequestError)
                        else "HTML_O_EXTRACCION"))
        print(f"[METRICAS ERROR] plataforma=INSTAGRAM id={diag_id} codigo={codigo} "
              f"tipo={type(exc).__name__}", flush=True)
        raise HTTPException(
            status_code=503,
            detail="No se pudo recuperar las métricas públicas.",
        ) from exc

    respuesta = {
        "plataforma": datos.plataforma,
        "autor": datos.autor,
        "publicado_en": (
            datos.publicado_en.date().isoformat()
            if datos.publicado_en else None
        ),
        "me_gusta": datos.me_gusta,
        "me_gusta_aproximado": datos.me_gusta_aproximado,
        "comentarios": datos.comentarios,
        "recuperado_en": (
            datos.recuperado_en.isoformat()
            if datos.recuperado_en else None
        ),
        "fuente": datos.fuente,
    }
    print(f"[METRICAS OK] plataforma=INSTAGRAM id={diag_id} origen=HTML", flush=True)
    registro = guardar_cache("metricas", clave, respuesta)
    return {**respuesta, "origen_datos": "NUEVOS",
            "guardado_en": registro["guardado_en"]}


# L4.9.2.9 — Importación dirigida desde índice externo Meta AI.
# No utiliza el descubrimiento web de entidades.

from fastapi import File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool

_LIMITE_ARCHIVO_EXTERNO = 10 * 1024 * 1024


async def _leer_archivo_externo(
    archivo: UploadFile,
    etiqueta: str,
) -> bytes:
    contenido = await archivo.read(
        _LIMITE_ARCHIVO_EXTERNO + 1
    )

    if (
        not contenido
        or len(contenido) > _LIMITE_ARCHIVO_EXTERNO
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                f"{etiqueta}: vacío o superior a 10 MB"
            ),
        )

    return contenido


# Archivo histórico de importaciones: separado de la caché de últimas lecturas.
# No se eliminan ni sobrescriben ejecuciones anteriores.
_ARCHIVO_INDICES = Path(__file__).resolve().parents[3] / "storage" / "importaciones_externas"


def _archivar_ejecucion_indice_externo(respuesta: dict) -> dict:
    from fastapi.encoders import jsonable_encoder

    inventario_id = respuesta["inventario_id"]
    if not re.fullmatch(r"[0-9a-f]{24}", inventario_id):
        raise ValueError("Identificador de inventario inválido")
    ejecucion_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid4().hex
    guardado_en = datetime.now(timezone.utc).isoformat()
    carpeta = _ARCHIVO_INDICES / inventario_id / "ejecuciones"
    carpeta.mkdir(parents=True, exist_ok=True)
    registro = jsonable_encoder({
        "version": 1,
        "inventario_id": inventario_id,
        "ejecucion_id": ejecucion_id,
        "guardado_en": guardado_en,
        "respuesta": respuesta,
    })
    destino = carpeta / f"{ejecucion_id}.json"
    # Creación exclusiva: nunca reemplaza un informe anterior.
    with destino.open("x", encoding="utf-8") as archivo:
        json.dump(registro, archivo, ensure_ascii=False, indent=2)
        archivo.flush()
        os.fsync(archivo.fileno())
    return {"ejecucion_id": ejecucion_id, "guardado_en": guardado_en}



def _listar_ejecuciones_indice_externo() -> list[dict]:
    registros = []

    for ruta in _ARCHIVO_INDICES.glob("*/ejecuciones/*.json"):
        try:
            dato = json.loads(ruta.read_text(encoding="utf-8"))
            if dato.get("version") != 1:
                continue

            informe = dato["respuesta"]["informe_flash_indice"]
            total_indice = informe["total_indice"]
            consolidacion = informe.get("consolidacion")

            complementarios = informe.get(
                "evidencias_youtube_complementarias"
            ) or []

            urls_indice = {
                str(e.get("url") or "").strip().rstrip("/").casefold()
                for e in informe.get("evidencias", [])
                if isinstance(e, dict) and e.get("url")
            }

            urls_complementarias = {
                url
                for e in complementarios
                if isinstance(e, dict)
                and e.get("origen_evidencia")
                    == "DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO"
                and e.get("clasificacion_documental")
                    == "CANDIDATO_DOCUMENTAL"
                and e.get("estado_temporal") == "DENTRO_PERIODO"
                if (url := str(e.get("url") or "").strip().rstrip("/").casefold())
                and url not in urls_indice
            }

            total_youtube = len(urls_complementarias)

            registros.append({
                "inventario_id": dato["inventario_id"],
                "ejecucion_id": dato["ejecucion_id"],
                "guardado_en": dato["guardado_en"],
                "marco": informe["marco"],
                "total_indice": total_indice,
                "total_youtube_complementarios": total_youtube,
                "total_publicaciones_flash": total_indice + total_youtube,
                "consolidacion": consolidacion,
            })

        except (OSError, ValueError, KeyError, TypeError):
            continue

    return sorted(
        registros,
        key=lambda r: r["guardado_en"],
        reverse=True,
    )



@router.get("/inventarios-externos/historial")
def listar_inventarios_externos(usuario: Usuario = Depends(get_current_user)):
    return {"ejecuciones": _listar_ejecuciones_indice_externo()}


@router.get("/inventarios-externos/{inventario_id}/ejecuciones/{ejecucion_id}")
def abrir_ejecucion_indice_externo(
    inventario_id: str,
    ejecucion_id: str,
    usuario: Usuario = Depends(get_current_user),
):
    if not re.fullmatch(r"[0-9a-f]{24}", inventario_id) or not re.fullmatch(
        r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}", ejecucion_id
    ):
        raise HTTPException(status_code=422, detail="Identificador inválido")
    ruta = _ARCHIVO_INDICES / inventario_id / "ejecuciones" / f"{ejecucion_id}.json"
    try:
        dato = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Informe no encontrado") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Informe archivado ilegible") from exc
    if dato.get("inventario_id") != inventario_id or dato.get("ejecucion_id") != ejecucion_id:
        raise HTTPException(status_code=500, detail="Integridad del archivo histórico inválida")
    from copy import deepcopy
    from datetime import datetime
    from app.services.coordinador_recuperacion_digital import (
        CoordinadorRecuperacionDigital,
    )

    respuesta = deepcopy(dato["respuesta"])
    flash = respuesta.get("informe_flash_indice") or {}

    corte = datetime.fromisoformat(
        dato["guardado_en"].replace("Z", "+00:00")
    )

    # Conciliar las representaciones equivalentes de Facebook
    # utilizando exclusivamente las lecturas del informe archivado.
    for evidencia in flash.get("evidencias") or []:

        if evidencia.get("plataforma") != "FACEBOOK":
            continue

        datos = evidencia.get("datos")

        if not isinstance(datos, dict):
            continue

        if datos.get("reacciones") is None:
            continue

        if datos.get("me_gusta") is None:
            continue

        lecturas = (
            CoordinadorRecuperacionDigital
            .preparar_lecturas_metricas(
                datos,
                indicadores=("me_gusta",),
                exigir_atribucion=False,
            )
        )

        lectura = lecturas.get("me_gusta")

        if not isinstance(lectura, dict):
            continue

        fecha = lectura.get("recuperado_en")

        if not fecha:
            continue

        try:
            fecha_lectura = datetime.fromisoformat(
                fecha.replace("Z", "+00:00")
            )

            if fecha_lectura > corte:
                continue

        except (ValueError, TypeError, AttributeError):
            continue

        if lectura.get("decision_equivalencia") not in (
            "LECTURA_RECIENTE",
            "LECTURA_CONSERVADA",
            "LECTURA_YA_REGISTRADA",
        ):
            continue

        valor = lectura.get("valor")

        if (
            not isinstance(valor, (int, float))
            or isinstance(valor, bool)
            or not 0 <= valor < float("inf")
        ):
            continue

        # Conservar las lecturas originales y sus procedencias.
        datos["conciliacion_reacciones_flash"] = deepcopy(
            lectura
        )

        # Exponer un único contador para contabilización.
        # No modificar los estados de atribución técnica.
        datos["reacciones"] = valor

    return {
        **respuesta,
        "ejecucion_id": ejecucion_id,
        "guardado_en": dato["guardado_en"],
    }


def _procesar_indice_externo(
    evidencias: bytes,
    incidencias: bytes,
    manifiesto: bytes,
    consulta_confirmada: str | None,
    actualizar: bool,
) -> dict:

    from app.services.adaptador_inventario_externo import (
        preparar,
        exportar,
    )

    # 1. Interpretar y validar los archivos Meta AI.
    preparado = preparar(
        evidencias,
        manifiesto,
        incidencias,
    )

    consulta = preparado["marco"]["consulta"]

    if consulta_confirmada is not None and consulta_confirmada.strip() != consulta:
        raise ValueError(
            "El Marco confirmado no coincide "
            "con el manifiesto"
        )

    # 2. Identificar el inventario sin depender
    # de nombres de entidades o territorios.
    carpeta = (
        Path("storage/importaciones_externas")
        / preparado["inventario_id"]
    )

    exportacion = exportar(
        preparado,
        carpeta,
        consulta_confirmada=consulta,
        persistir=True,
        archivos_originales={
            "Evidencias.csv": evidencias,
            "Incidencias.csv": incidencias,
            "Manifiesto.json": manifiesto,
        },
    )

    return _ejecutar_indice_preparado(preparado, exportacion, actualizar)


# Las ejecuciones archivadas son inmutables. Los valores ausentes en una
# recuperación nueva se completan desde la última observación válida del mismo
# inventario, sin presentar esos valores como recién verificados.
_METRICAS_INDICE = ("me_gusta", "comentarios", "compartidos", "visualizaciones")


def _conservar_metricas_historicas_indice(inventario_id: str, indice: list[dict]) -> None:
    carpeta = _ARCHIVO_INDICES / inventario_id / "ejecuciones"
    pendientes = {
        str(e.get("unidad_id")): e
        for e in indice
        if e.get("unidad_id") is not None
    }
    if not pendientes:
        return
    # Orden por ID de ejecución (timestamp UTC); no se modifica ningún JSON.
    for ruta in sorted(carpeta.glob("*.json"), reverse=True):
        try:
            registro = json.loads(ruta.read_text(encoding="utf-8"))
            if registro.get("inventario_id") != inventario_id or registro.get("version") != 1:
                continue
            anteriores = registro["respuesta"]["informe_flash_indice"]["evidencias"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for anterior in anteriores:
            unidad_id = str(anterior.get("unidad_id"))
            actual = pendientes.get(unidad_id)
            if actual is None or actual.get("url") != anterior.get("url"):
                continue
            previos = anterior.get("datos")
            if not isinstance(previos, dict):
                continue
            datos = actual.get("datos")
            if not isinstance(datos, dict):
                datos = {}
                actual["datos"] = datos
            historicas = actual.setdefault("metricas_historicas_conservadas", {})
            # Mantener el origen de cada contador: una fecha reciente de
            # recuperación documental no acredita una métrica heredada.
            for clave in _METRICAS_INDICE:
                valor = previos.get(clave)
                if (not isinstance(valor, (int, float)) or isinstance(valor, bool)
                        or not 0 <= valor < float("inf")):
                    continue
                vigente = datos.get(clave)
                if isinstance(vigente, (int, float)) and not isinstance(vigente, bool) and 0 <= vigente < float("inf"):
                    continue
                datos[clave] = valor
                origen_previo = (anterior.get("metricas_historicas_conservadas") or {}).get(clave)
                historicas[clave] = origen_previo or {
                    "recuperado_en": previos.get("recuperado_en"),
                    "fuente": previos.get("fuente"),
                    "ejecucion_id": registro["ejecucion_id"],
                }
            if not historicas:
                actual.pop("metricas_historicas_conservadas", None)
            elif not any(isinstance(previos.get(k), (int, float)) for k in _METRICAS_INDICE):
                actual.pop("metricas_historicas_conservadas", None)


def _evaluar_complemento_youtube_documental(complemento: list[dict], marco: dict) -> list[dict]:
    """Evalúa solo YouTube complementario; no modifica el índice Meta AI.

    Una coincidencia documental es candidata, no acreditación de identidad o métricas.
    """
    from app.services.acreditacion_documental import evaluar_documento, validar_marco

    validar_marco(marco)  # Nunca inventar dimensiones ausentes.
    admitidas = []
    for evidencia in complemento:
        if evidencia.get("origen_evidencia") != "DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO":
            continue
        documento = evidencia.get("documento_evaluado") or {}
        if not isinstance(documento, dict):
            documento = {}
        # No usar canal, comentarios ni metadatos de búsqueda como prueba contextual.
        titulo = documento.get("titulo") or evidencia.get("titulo") or evidencia.get("titulo_inventario") or ""
        descripcion = documento.get("descripcion") or evidencia.get("descripcion") or evidencia.get("descripcion_inventario") or ""
        resultado = evaluar_documento({
            "titulo": titulo,
            "descripcion": descripcion,
            "canal": evidencia.get("canal") or "",
            "url": evidencia.get("url") or "",
        }, marco)
        evidencia["evaluacion_documental_v3"] = resultado
        evidencia["clasificacion_documental"] = resultado["clasificacion"]
        # No revocar ni reinterpretar el estado temporal de otra etapa.
        if (resultado["clasificacion"] == "CANDIDATO_DOCUMENTAL"
                and evidencia.get("estado_temporal") == "DENTRO_PERIODO"):
            admitidas.append(evidencia)
    return admitidas


def _ejecutar_indice_preparado(
    preparado: dict, exportacion: dict, actualizar: bool,
    *, youtube_previas: list[dict] | None = None,
    metadata_busqueda: dict | None = None,
) -> dict:
    """Procesa un inventario preparado, sin repetir descubrimiento ni importación."""
    from app.services.coordinador_recuperacion_digital import CoordinadorRecuperacionDigital
    from collections import Counter as _Counter
    consulta = preparado["marco"]["consulta"]

    # 3. Ejecutar el coordinador existente.
    # No se llama al buscador web de entidades.
    coordinacion = (
        CoordinadorRecuperacionDigital().ejecutar(
            consulta,
            actualizar=actualizar,
            ruta=Path(
                exportacion["csv_coordinador"]
            ),
            auditoria_externa=Path(
                exportacion["json_auditoria"]
            ),
            periodo=preparado["marco"]["periodo"],
            persistir_evidencias_externas=False,
        )
    )

    # 4. Conservar todas las fichas del índice.
    indice = (
        coordinacion.get("evidencias_indice_flash")
        or coordinacion.get("evidencias")
        or []
    )

    if len(indice) != len(preparado["unidades"]):
        raise RuntimeError(
            "La coordinación no conservó todas "
            "las unidades del índice"
        )

    # Recuperar contadores faltantes de ejecuciones anteriores del MISMO índice.
    # El estado de recuperación nuevo y la fecha de su lectura no se alteran.
    _conservar_metricas_historicas_indice(preparado["inventario_id"], indice)

    # 5. Construir el informe de cobertura.
    estados_recuperacion = _Counter(
        e.get("estado_recuperacion") or "SIN_ESTADO"
        for e in indice
    )

    estados_cribado = _Counter(
        (
            e.get("evaluacion_contextual") or {}
        ).get("estado") or "SIN_EVALUACION"
        for e in indice
    )

    documentos = sum(
        bool(
            any(
                (
                    e.get("documento_evaluado") or {}
                ).get(campo)
                for campo in (
                    "titulo",
                    "descripcion",
                    "contenido",
                )
            )
        )
        for e in indice
    )

    informe_indice = {
        "tipo": "INFORME_FLASH_INDICE_EXTERNO",
        "inventario_id": preparado["inventario_id"],
        "marco": preparado["marco"],
        "total_indice": len(indice),
        "documentos_con_texto": documentos,
        "estados_recuperacion": dict(
            estados_recuperacion
        ),
        "estados_cribado": dict(
            estados_cribado
        ),
        "incidencias": preparado["incidencias"],
        "evidencias": indice,
        "nota": (
            "El índice es pertinente por origen. "
            "Los textos, fechas y métricas conservan "
            "su procedencia y acreditación."
        ),
    }

    # Ampliación exclusiva de actualizaciones: nunca altera las unidades del índice.
    if youtube_previas is not None:
        try:
            from app.services.integracion_youtube_indice import complementar_youtube
            ampliacion = complementar_youtube(
                consulta, preparado["marco"]["periodo"], youtube_previas,
                [e.get("url") or "" for e in indice],
            )
        except (ValueError, OSError, RuntimeError) as exc:
            ampliacion = {
                "evidencias": youtube_previas,
                "diagnostico": {"estado": "ERROR_COMPLEMENTO", "error_tipo": type(exc).__name__},
            }
        complemento = ampliacion["evidencias"]
        informe_indice["evidencias_youtube_complementarias"] = complemento
        informe_indice["diagnostico_youtube_complementario"] = ampliacion["diagnostico"]
        coordinacion["evidencias_youtube_complementarias"] = complemento
        # El Marco operativo es el que utilizó el coordinador para esta ejecución.
        # El índice importado no se reevalúa con V3.
        admitidas = _evaluar_complemento_youtube_documental(
            complemento, coordinacion["marco_operativo"]
        )
        informe_indice["diagnostico_acreditacion_documental"] = {
            "evaluadas": sum(
                e.get("origen_evidencia") == "DESCUBRIMIENTO_YOUTUBE_COMPLEMENTARIO"
                for e in complemento
            ),
            "candidatas_en_periodo": len(admitidas),
            "en_revision": sum(e.get("clasificacion_documental") == "REVISION" for e in complemento),
        }
        existentes = coordinacion.setdefault("evidencias_informe_flash", [])
        urls_existentes = {e.get("url") for e in existentes if e.get("url")}
        for evidencia in admitidas:
            url = evidencia.get("url")
            if url and url not in urls_existentes:
                existentes.append(evidencia)
                urls_existentes.add(url)
        # Actualizar el Flash únicamente con las evidencias seleccionadas.
        # Los complementarios REVISION permanecen en auditoría.
        evidencias_flash = coordinacion["evidencias_informe_flash"]
        informe_flash = coordinacion.setdefault("informe_flash", {})

        coordinacion["conteo_informe_flash"] = len(evidencias_flash)
        informe_flash["evidencias"] = evidencias_flash
        informe_flash["total_candidatas"] = len(evidencias_flash)

        # Contar publicaciones con métricas, no sumar interacciones.
        # Una publicación cuenta una sola vez, aunque tenga varias métricas.
        informe_flash["publicaciones_con_metricas"] = sum(
            1
            for evidencia in evidencias_flash
            if isinstance(evidencia.get("metricas_disponibles"), dict)
            and bool(evidencia["metricas_disponibles"])
        )

    # 6. Registrar una ejecución inmutable, con el informe completo.
    # El inventario identifica los bytes importados; la ejecución es única.
    respuesta = {
        "consulta": consulta,
        "inventario_id": preparado["inventario_id"],
        "importacion": exportacion,
        "coordinacion": coordinacion,
        "informe_flash_indice": informe_indice,
        "informe_final": (
            _construir_informe_final_desde_coordinacion(
                consulta,
                marco_operativo(consulta),
                coordinacion,
            )
        ),
    }
    if metadata_busqueda is not None:
        if actualizar:
            metadata_busqueda = dict(metadata_busqueda)
            metadata_busqueda["fecha_actualizacion_metricas"] = datetime.now(timezone.utc).isoformat()
        respuesta["metadata_busqueda"] = metadata_busqueda
    ejecucion = _archivar_ejecucion_indice_externo(respuesta)
    respuesta["ejecucion_id"] = ejecucion["ejecucion_id"]
    respuesta["guardado_en"] = ejecucion["guardado_en"]
    return respuesta


def _actualizar_ejecucion_indice_externo(
    inventario_id: str, ejecucion_id: str,
    metadata_busqueda: dict | None = None,
) -> dict:
    # La ejecución archivada identifica el inventario; nunca se vuelve a descubrir.
    ruta_ejecucion = _ARCHIVO_INDICES / inventario_id / "ejecuciones" / f"{ejecucion_id}.json"
    try:
        registro = json.loads(ruta_ejecucion.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Informe no encontrado") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Informe archivado ilegible") from exc
    if (registro.get("version") != 1 or registro.get("inventario_id") != inventario_id
            or registro.get("ejecucion_id") != ejecucion_id):
        raise HTTPException(status_code=500, detail="Integridad del informe histórico inválida")

    # Usar los archivos de inventario/auditoría ya exportados por el adaptador.
    carpeta = _ARCHIVO_INDICES / inventario_id
    ruta_csv = carpeta / f"inventario_externo_{inventario_id}.csv"
    ruta_json = carpeta / f"inventario_externo_{inventario_id}.json"
    try:
        preparado = json.loads(ruta_json.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail="Inventario original no disponible") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Auditoría del inventario ilegible") from exc
    if not ruta_csv.is_file():
        raise HTTPException(status_code=409, detail="CSV del inventario original no disponible")
    if (preparado.get("inventario_id") != inventario_id
            or preparado.get("marco_confirmado") is not True
            or preparado.get("marco") != registro["respuesta"]["informe_flash_indice"]["marco"]):
        raise HTTPException(status_code=409, detail="El inventario no coincide con el informe archivado")

    exportacion = {
        "inventario_id": inventario_id,
        "csv_coordinador": str(ruta_csv),
        "json_auditoria": str(ruta_json),
        "total": len(preparado["unidades"]),
        "marco_confirmado": True,
    }
    anteriores_youtube = registro["respuesta"].get("informe_flash_indice", {}).get(
        "evidencias_youtube_complementarias") or []
    return _ejecutar_indice_preparado(
        preparado, exportacion, actualizar=True, youtube_previas=anteriores_youtube,
        metadata_busqueda=metadata_busqueda)


@router.post("/inventarios-externos/{inventario_id}/ejecuciones/{ejecucion_id}/actualizar")
async def actualizar_ejecucion_indice_externo(
    inventario_id: str,
    ejecucion_id: str,
    data: MetadataActualizacionBusqueda | None = None,
    usuario: Usuario = Depends(get_current_user),
):
    if not re.fullmatch(r"[0-9a-f]{24}", inventario_id) or not re.fullmatch(
        r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}", ejecucion_id
    ):
        raise HTTPException(status_code=422, detail="Identificador inválido")
    return await run_in_threadpool(
        _actualizar_ejecucion_indice_externo, inventario_id, ejecucion_id,
        data.metadata_busqueda if data else None,
    )


@router.post("/importar-indice-externo")
async def importar_indice_externo(
    evidencias: UploadFile = File(...),
    incidencias: UploadFile = File(...),
    manifiesto: UploadFile = File(...),
    consulta_confirmada: str | None = Form(None),
    actualizar: bool = Form(False),
    usuario: Usuario = Depends(get_current_user),
):
    """
    Recibe los tres archivos Meta AI.

    No ejecuta descubrimiento web de entidades.
    No modifica los históricos EMM.
    """

    import asyncio

    archivos = await asyncio.gather(
        _leer_archivo_externo(
            evidencias,
            "Evidencias.csv",
        ),
        _leer_archivo_externo(
            incidencias,
            "Incidencias.csv",
        ),
        _leer_archivo_externo(
            manifiesto,
            "Manifiesto.json",
        ),
    )

    try:
        return await run_in_threadpool(
            _procesar_indice_externo,
            archivos[0],
            archivos[1],
            archivos[2],
            consulta_confirmada,
            actualizar,
        )

    except (ValueError, FileExistsError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

class NubePalabrasInput(BaseModel):
    inventario_id: str = Field(pattern=r"^[0-9a-f]{24}$")
    ejecucion_id: str = Field(pattern=r"^[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}$")
    limite: int = Field(default=100, ge=10, le=300)


@router.post("/nube-palabras")
def consultar_nube_palabras(
    data: NubePalabrasInput,
    usuario: Usuario = Depends(get_current_user),
):
    """Nube textual del Flash externo archivado. Solo lectura."""
    from app.services.nube_palabras_digital_service import construir_nube_palabras

    ruta = (
        _ARCHIVO_INDICES / data.inventario_id / "ejecuciones"
        / f"{data.ejecucion_id}.json"
    )
    try:
        registro = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Ejecución no encontrada") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Ejecución ilegible") from exc

    if (
        registro.get("version") != 1
        or registro.get("inventario_id") != data.inventario_id
        or registro.get("ejecucion_id") != data.ejecucion_id
    ):
        raise HTTPException(status_code=409, detail="Identidad de ejecución inconsistente")

    try:
        resultado = construir_nube_palabras(
            registro["respuesta"]["informe_flash_indice"], limite=data.limite
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        **resultado,
        "inventario_id": data.inventario_id,
        "ejecucion_id": data.ejecucion_id,
        "guardado_en": registro.get("guardado_en"),
    }


# ------------------------------------------------------------
# Informe Flash — Interpretación mediante Gemini
# Ejecución explícita, con resultado persistido por ejecución.
# ------------------------------------------------------------

@router.post(
    "/inventarios-externos/{inventario_id}/ejecuciones/"
    "{ejecucion_id}/interpretar"
)
async def interpretar_ejecucion_indice_externo(
    inventario_id: str,
    ejecucion_id: str,
    usuario: Usuario = Depends(get_current_user),
):
    from app.services.interpretacion_flash_digital_service import (
        GeminiInterpretacionFlashDigitalService,
        InterpretacionFlashNoDisponibleError,
        InterpretacionFlashInvalidaError,
    )

    if (
        not re.fullmatch(r"[0-9a-f]{24}", inventario_id)
        or not re.fullmatch(
            r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}",
            ejecucion_id,
        )
    ):
        raise HTTPException(
            status_code=422,
            detail="Identificador inválido",
        )

    carpeta = (
        _ARCHIVO_INDICES
        / inventario_id
        / "interpretaciones"
    )
    ruta_informe = (
        _ARCHIVO_INDICES
        / inventario_id
        / "ejecuciones"
        / f"{ejecucion_id}.json"
    )
    # Ruta histórica compatible con la interpretación V3.
    ruta_interpretacion_historica = carpeta / f"{ejecucion_id}.json"

    def ejecutar():
        try:
            registro = json.loads(
                ruta_informe.read_text(encoding="utf-8")
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail="Informe no encontrado",
            ) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(
                status_code=500,
                detail="Informe archivado ilegible",
            ) from exc

        if (
            registro.get("version") != 1
            or registro.get("inventario_id") != inventario_id
            or registro.get("ejecucion_id") != ejecucion_id
        ):
            raise HTTPException(
                status_code=409,
                detail="Identidad de ejecución inconsistente",
            )

        informe = registro.get("respuesta", {}).get(
            "informe_flash_indice"
        )
        if not isinstance(informe, dict):
            raise HTTPException(
                status_code=422,
                detail="Informe Flash no disponible",
            )

        from app.services.corpus_interpretacion_flash_service import (
            construir_corpus_interpretacion_flash,
        )

        corpus = construir_corpus_interpretacion_flash(informe)

        # Una interpretación guardada solo se reutiliza
        # si corresponde exactamente al corpus actual.
        import hashlib

        # Calcular la huella del corpus sin llamar a Gemini.
        # Debe utilizar la misma serialización que el servicio.
        from app.services.interpretacion_flash_digital_service import (
            _json_estable,
        )

        from app.services.interpretacion_flash_digital_service import (
            preparar_entrada_interpretacion_flash,
        )

        _, _, _, huella_actual = preparar_entrada_interpretacion_flash(corpus)
        # Cada huella documental conserva su propia interpretación.
        ruta_interpretacion = carpeta / (
            f"{ejecucion_id}.{huella_actual}.json"
        )

        # Compatibilidad con la caché V3 previamente registrada.
        rutas_cache = [
            ruta_interpretacion,
            ruta_interpretacion_historica,
        ]        
        for ruta_cache in rutas_cache:
            if not ruta_cache.is_file():
                continue

            try:
                anterior = json.loads(
                    ruta_cache.read_text(encoding="utf-8")
                )
            except (OSError, ValueError) as exc:
                raise HTTPException(
                    status_code=500,
                    detail="La interpretación archivada no puede leerse",
                ) from exc

            if (
                isinstance(anterior, dict)
                and anterior.get("inventario_id") == inventario_id
                and anterior.get("ejecucion_id") == ejecucion_id
                and anterior.get("version_corpus") == corpus.get(
                    "version_corpus", 1
                )
                and anterior.get("huella_corpus_sha256") == huella_actual
                and anterior.get("interpretacion")
            ):
                return {
                    **anterior,
                    "origen_datos": "GUARDADOS",
                }
        servicio = GeminiInterpretacionFlashDigitalService()

        if not servicio.esta_configurado():
            raise HTTPException(
                status_code=503,
                detail="Gemini no está configurado",
            )

        try:
            resultado = servicio.interpretar_corpus(corpus)

        except ServerError as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "DATOS AI está temporalmente ocupado. "
                    "Gemini no pudo procesar la solicitud. "
                    "La investigación y sus métricas permanecen guardadas. "
                    "Intentá generar el Informe Flash nuevamente más tarde."
                ),
            ) from exc

        except (
            InterpretacionFlashNoDisponibleError,
            InterpretacionFlashInvalidaError,
        ) as exc:
            raise HTTPException(
                status_code=503,
                detail=str(exc),
            ) from exc

        resultado["ejecucion_id"] = ejecucion_id
        resultado["generado_en"] = datetime.now(
            timezone.utc
        ).isoformat()

        carpeta.mkdir(parents=True, exist_ok=True)

        temporal = carpeta / (
            f".{ejecucion_id}.{uuid4().hex}.tmp"
        )

        try:
            temporal.write_text(
                json.dumps(
                    resultado,
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            os.replace(temporal, ruta_interpretacion)
        finally:
            temporal.unlink(missing_ok=True)

        return {
            **resultado,
            "origen_datos": "NUEVOS",
        }

    return await run_in_threadpool(ejecutar)
