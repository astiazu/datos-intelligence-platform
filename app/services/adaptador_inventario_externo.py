"""Adaptador de evidencias externas -> inventario dirigido de DATOS.

No hace consultas de red, no acredita EMM ni modifica inventarios históricos.
Usar desde el repositorio como app/services/adaptador_inventario_externo.py.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

CAMPOS_REQUERIDOS = {"id_registro", "plataforma", "tipo_contenido", "url_directa", "texto_estado", "estado_verificacion"}
COLUMNAS_COORDINADOR = ["url", "titulo", "descripcion", "contenido", "publicado_en", "fuente_fecha_publicacion", "estado_temporal", "consulta_origen", "eje_origen", "pregunta_origen", "fuente_hallazgo", "metodo_descubrimiento", "unidad_id", "id_registro_externo", "plataforma_origen", "tipo_contenido", "autor_importado", "texto_importado_estado", "estado_verificacion_importado", "archivo_sha256", "fila_origen"]


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _leer_csv(data: bytes, nombre: str) -> tuple[list[dict], list[str]]:
    try:
        texto = data.decode("utf-8-sig")
        lector = csv.DictReader(io.StringIO(texto, newline=""))
        if not lector.fieldnames or len(set(lector.fieldnames)) != len(lector.fieldnames):
            raise ValueError(f"{nombre}: encabezado ausente o duplicado")
        filas = list(lector)
    except UnicodeError as exc:
        raise ValueError(f"{nombre}: se requiere UTF-8") from exc
    if any(None in fila for fila in filas):
        raise ValueError(f"{nombre}: filas con más columnas que el encabezado")
    return filas, lector.fieldnames


def _marco(manifiesto: dict) -> dict:
    m = manifiesto.get("marco")
    if not isinstance(m, dict):
        raise ValueError("Manifiesto sin marco válido")
    valores = [m.get(c) for c in ("entidad", "contexto", "territorio")]
    if any(not isinstance(v, str) or not v.strip() or ";" in v for v in valores):
        raise ValueError("Marco incompleto o ambiguo; requiere entidad, contexto y territorio")
    # El usuario confirma literalmente el marco; las comas dentro de cada dimensión se conservan.
    consulta = " ; ".join(v.strip() for v in valores)
    p = manifiesto.get("periodo", {})
    if not isinstance(p, dict):
        raise ValueError("Período inválido")
    inicio, fin = p.get("inicio"), p.get("fin")
    try:
        if date.fromisoformat(inicio) > date.fromisoformat(fin):
            raise ValueError("Período invertido")
    except (TypeError, ValueError) as exc:
        raise ValueError("Período del manifiesto inválido") from exc
    return {"consulta": consulta, "marco_original": m, "periodo": {"desde": inicio, "hasta": fin}, "zona_horaria": p.get("zona_horaria_referencia")}


def _fecha(valor: str) -> str:
    # Una fecha de origen con hora se conserva íntegra en el registro original.
    encontrado = re.match(r"^(\d{4}-\d{2}-\d{2})(?:$|[ T])", (valor or "").strip())
    if not encontrado:
        return ""
    try:
        return date.fromisoformat(encontrado.group(1)).isoformat()
    except ValueError:
        return ""


def _url_valida(url: str) -> bool:
    try:
        p = urlsplit(url)
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password and p.port in (None, 443)
    except ValueError:
        return False


def _url_especifica(url: str) -> bool:
    if not _url_valida(url):
        return False
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    if host in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}:
        from urllib.parse import parse_qs
        partes = [x for x in p.path.split("/") if x]
        candidato = (parse_qs(p.query).get("v", [None])[0] if p.path == "/watch"
                     else partes[-1] if partes and (host.endswith("youtu.be") or partes[0] in {"shorts", "live", "embed"}) else None)
        return bool(candidato and re.fullmatch(r"[A-Za-z0-9_-]{11}", candidato))
    return bool(p.path.strip("/"))


def preparar(evidencias: bytes, manifiesto: bytes, incidencias: bytes | None = None) -> dict:
    """Análisis sin escrituras. Conserva todos los campos, filas e incidencias."""
    try:
        meta = json.loads(manifiesto.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Manifiesto.json inválido") from exc
    if not isinstance(meta, dict):
        raise ValueError("Manifiesto debe ser un objeto JSON")
    contrato = _marco(meta)
    filas, columnas = _leer_csv(evidencias, "Evidencias.csv")
    faltantes = CAMPOS_REQUERIDOS - set(columnas)
    if faltantes:
        raise ValueError("Evidencias.csv sin columnas: " + ", ".join(sorted(faltantes)))
    incidentes, columnas_inc = _leer_csv(incidencias, "Incidencias.csv") if incidencias is not None else ([], [])
    huellas = {"evidencias": _hash(evidencias), "manifiesto": _hash(manifiesto), "incidencias": _hash(incidencias) if incidencias is not None else None}
    inventario_id = _hash(json.dumps(huellas, sort_keys=True).encode())[:24]
    periodo = contrato["periodo"]
    unidades, coordinador = [], []
    ids = Counter()
    for numero, original in enumerate(filas, 1):
        id_externo = (original.get("id_registro") or "").strip()
        ids[id_externo] += 1
        # No se colapsan filas repetidas ni URLs repetidas.
        unidad_id = f"externo:{inventario_id}:{numero:06d}"
        url = (original.get("url_directa") or "").strip()
        fecha = _fecha(original.get("fecha_publicacion") or "")
        estado_temporal = ("FECHA_IMPORTADA_DENTRO_PERIODO_NO_VERIFICADA" if periodo["desde"] <= fecha <= periodo["hasta"] else "FECHA_IMPORTADA_FUERA_PERIODO_NO_VERIFICADA") if fecha else "FECHA_NO_ACREDITADA"
        texto_estado = (original.get("texto_estado") or "").strip().lower()
        verificacion = (original.get("estado_verificacion") or "").strip().lower()
        integridad = (original.get("estado_integridad") or "").strip().lower()
        # Nunca convertir resúmenes derivados en textos literales acreditados.
        literal = texto_estado in {"literal_verificado", "texto_literal_verificado", "original_verificado"} and verificacion in {"verificado", "verificado_exhaustivo"} and integridad == "completo"
        contenido_evaluable = (original.get("texto_original") or "") if literal else ""
        unidad = {"unidad_id": unidad_id, "numero_fila": numero, "id_externo": id_externo,
                  "url_origen": url, "url_recuperable": _url_especifica(url), "fecha_normalizada": fecha,
                  "estado_temporal_importado": estado_temporal, "texto_evaluable_importado": literal,
                  "estado": "PENDIENTE_RECUPERACION" if _url_especifica(url) else "REFERENCIA_SIN_URL_RECUPERABLE",
                  "original": original.copy(), "procedencia": {"archivo_sha256": huellas["evidencias"], "fila_csv": numero}}
        unidades.append(unidad)
        coordinador.append({"url": url if _url_especifica(url) else "", "titulo": "", "descripcion": "", "contenido": contenido_evaluable,
                            "publicado_en": fecha, "fuente_fecha_publicacion": "ARCHIVO_EXTERNO_NO_VERIFICADO" if fecha else "",
                            "estado_temporal": estado_temporal, "consulta_origen": "", "eje_origen": "", "pregunta_origen": "",
                            "fuente_hallazgo": "IMPORTACION_EXTERNA", "metodo_descubrimiento": original.get("metodo_recuperacion") or "",
                            "unidad_id": unidad_id, "id_registro_externo": id_externo, "plataforma_origen": original.get("plataforma") or "",
                            "tipo_contenido": original.get("tipo_contenido") or "", "autor_importado": original.get("autor_publico") or "",
                            "texto_importado_estado": original.get("texto_estado") or "", "estado_verificacion_importado": original.get("estado_verificacion") or "",
                            "archivo_sha256": huellas["evidencias"], "fila_origen": str(numero)})
    return {"version": 1, "inventario_id": inventario_id, "marco": contrato, "marco_confirmado": False,
            "archivos": huellas, "manifiesto_original": meta, "columnas_evidencias": columnas,
            "columnas_incidencias": columnas_inc, "incidencias": incidentes, "unidades": unidades,
            "filas_coordinador": coordinador, "resumen": {"total": len(unidades), "incidencias": len(incidentes),
            "plataformas": dict(Counter(u["original"].get("plataforma") for u in unidades)),
            "urls_no_recuperables": sum(not u["url_recuperable"] for u in unidades),
            "ids_externos_repetidos": sum(n - 1 for n in ids.values() if n > 1),
            "urls_repetidas": len(unidades) - len(set(u["url_origen"] for u in unidades))}}


def exportar(preparado: dict, carpeta: Path, *, consulta_confirmada: str, persistir: bool = False,
             archivos_originales: dict[str, bytes] | None = None) -> dict:
    """Exporta inventario para CoordinadorRecuperacionDigital.ejecutar(ruta=...)."""
    esperado = preparado["marco"]["consulta"]
    if consulta_confirmada.strip() != esperado:
        raise ValueError("El Marco confirmado no coincide con el manifiesto; revisar antes de procesar")
    if persistir and archivos_originales is None:
        raise ValueError("Se requieren los bytes originales para persistencia")
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    identificador = preparado["inventario_id"]
    ruta_csv = carpeta / f"inventario_externo_{identificador}.csv"
    ruta_json = carpeta / f"inventario_externo_{identificador}.json"
    documento = {k: v for k, v in preparado.items() if k != "filas_coordinador"}
    documento["marco_confirmado"] = True
    documento["estado"] = "LISTO_PARA_RECUPERACION_DIRIGIDA"
    salida_json = json.dumps(documento, ensure_ascii=False, indent=2).encode("utf-8")
    buffer = io.StringIO(newline="")
    escritor = csv.DictWriter(buffer, fieldnames=COLUMNAS_COORDINADOR)
    escritor.writeheader()
    escritor.writerows(preparado["filas_coordinador"])
    salida_csv = buffer.getvalue().encode("utf-8-sig")
    # No sobrescribir una exportación ya creada con contenido diferente.
    for destino, datos in ((ruta_csv, salida_csv), (ruta_json, salida_json)):
        if destino.exists():
            if destino.read_bytes() != datos:
                raise FileExistsError(f"Exportación existente diferente: {destino}")
        else:
            with destino.open("xb") as archivo:
                archivo.write(datos)
    if persistir:
        from app.services.cache_adquisicion_digital import guardar_archivo_original, guardar_inventario_externo, leer
        if archivos_originales is None:
            raise ValueError("Se requieren los bytes originales para persistencia")
        for nombre, contenido in archivos_originales.items():
            guardar_archivo_original(nombre, contenido)
        if leer("inventarios_externos", identificador) is None:
            guardar_inventario_externo(identificador, documento)
    return {"inventario_id": identificador, "csv_coordinador": str(ruta_csv), "json_auditoria": str(ruta_json),
            "total": len(preparado["unidades"]), "marco_confirmado": True}


def main() -> None:
    p = argparse.ArgumentParser(description="Importa evidencias externas sin realizar consultas web")
    p.add_argument("--evidencias", type=Path, required=True)
    p.add_argument("--manifiesto", type=Path, required=True)
    p.add_argument("--incidencias", type=Path)
    p.add_argument("--salida", type=Path, default=Path("storage/busqueda_digital/importaciones"))
    p.add_argument("--confirmar-marco", help="Copiar exactamente el Marco mostrado para autorizar exportación")
    p.add_argument("--persistir", action="store_true", help="Registrar originales e inventario en la caché DATOS")
    a = p.parse_args()
    originales = {a.evidencias.name: a.evidencias.read_bytes(), a.manifiesto.name: a.manifiesto.read_bytes()}
    if a.incidencias:
        originales[a.incidencias.name] = a.incidencias.read_bytes()
    preparado = preparar(originales[a.evidencias.name], originales[a.manifiesto.name], originales.get(a.incidencias.name) if a.incidencias else None)
    print(json.dumps({"marco_a_confirmar": preparado["marco"]["consulta"], "periodo": preparado["marco"]["periodo"], "resumen": preparado["resumen"]}, ensure_ascii=False, indent=2))
    if a.confirmar_marco is None:
        print("VISTA_PREVIA: sin escrituras. Repetir con --confirmar-marco para exportar.")
        return
    print(json.dumps(exportar(preparado, a.salida, consulta_confirmada=a.confirmar_marco, persistir=a.persistir, archivos_originales=originales), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
