"""
DATOS - Acreditacion documental - evaluador conservador y universal
=================================================================
El Marco se suministra en tiempo de ejecucion; no hay entidades ni territorios de casos concretos.

Uso:
  python acreditacion_documental.py \
    --entrada entrada.json \
    --salida salida/ \
    --marco "Entidad1, Entidad2 ; Contexto1, Contexto2 ; Territorio1, Territorio2"

  python acreditacion_documental.py \
    --entrada entrada.json --salida salida/ --marco-json marco.json

Marco JSON: {"entidades": [...], "contextos": [...], "territorios": [...]}
Entrada JSON: lista de {"numero","titulo","descripcion","canal","url"} o {"videos": [...]}

Principios:
- Sin hardcode: ninguna entidad, contexto, territorio, cargo, etiqueta, URL, fecha, umbral o ruta fija.
  Solo patrones linguisticos genericos (sufijos del espanol, negaciones genericas) y configuracion por parametro.
- Sin IA por defecto: cribado por coincidencias en hasta dos oraciones contiguas.
  Sin GLiNER, PyTorch ni dependencias de modelos externos.
- Universalidad: si cambias el Marco por otro totalmente distinto, el codigo funciona sin tocar una linea.
"""
import argparse, csv, hashlib, json, re, time, unicodedata
from datetime import datetime, timezone
from pathlib import Path

# --- Solo patrones linguisticos genericos del espanol, no datos de un caso ---
# Sufijos para derivar familias morfologicas desde CUALQUIER palabra del Marco.
# Ej: intendente / intendencia / intendencias comparten raiz "intend-"
# No es una lista de cargos, es morfologia del idioma.
SUFIJOS_GENERICOS = ["encias","encia","antes","ante","ados","ada","ado","ables","able","istas","ista","ismo","ismos","cion","ciones","sion","siones","dad","dades","oso","osa","osos","osas","ico","ica","icos","icas","ito","ita","itos","itas","es","as","os","a","o"]

def stem_generico(token: str) -> str:
    t = token.lower()
    for suf in sorted(SUFIJOS_GENERICOS, key=len, reverse=True):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t

def tokens_compatibles(t1: str, t2: str) -> bool:
    """Dos tokens son compatibles si comparten raiz o uno es prefijo del otro."""
    if t1 == t2:
        return True
    s1, s2 = stem_generico(t1), stem_generico(t2)
    if s1 == s2 and len(s1) >= 3:
        return True
    # prefijo largo: intend- vs intendencia
    if len(s1) >= 4 and (s2.startswith(s1) or s1.startswith(s2)):
        return True
    return False

# Negaciones genericas del espanol, configurables por --negaciones-json si se quiere.
NEGACIONES_DEFAULT = [r"\bno\s+(es|fue|era|sera)\b", r"\bnunca\s+(fue|es)\b", r"\bno\s+es\b", r"\bno\s+fue\b", r"\bex\s+", r"\bex-\s*", r"\bdesmiente\b", r"\bniega\b", r"\bfalso\b", r"\bno\s+ocupa\b", r"\bno\s+canta\b"]

def normalizar(texto) -> str:
    t = unicodedata.normalize("NFKD", str(texto or ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t.casefold()

def normalizar_espacios(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()

def menciona(texto, expresion) -> bool:
    """Menciona exacta con bordes, tolera espacios/saltos."""
    exp = normalizar_espacios(normalizar(expresion))
    if not exp:
        return False
    patron = r"(?<!\w)" + re.escape(exp).replace(r"\ ", r"\s+") + r"(?!\w)"
    return bool(re.search(patron, normalizar(texto)))

def menciona_flexible(oracion_norm: str, expresion) -> bool:
    """Deriva variantes DESDE la expresion del Marco, sin listas externas.
    1) literal exacto
    2) tokens en orden, con compatibilidad morfologica (intendente ~ intendencia)
    """
    if menciona(oracion_norm, expresion):
        return True
    tokens_marco = re.findall(r"[a-z0-9]+", normalizar(expresion))
    if not tokens_marco:
        return False
    # No admitir coincidencias vacias cuando la expresion solo tiene conectores.
    conectores = {"a", "de", "del", "la", "el", "en", "y", "con", "para", "por"}
    if not any(tok not in conectores for tok in tokens_marco):
        return False
    tokens_oracion = re.findall(r"[a-z0-9]+", oracion_norm)
    # Buscar tokens del Marco en orden en la oracion, con compatibilidad de raiz
    idx = 0
    for tok_m in tokens_marco:
        if tok_m in conectores:
            continue  # palabras funcionales, no exigen match
        encontrado = False
        while idx < len(tokens_oracion):
            tok_o = tokens_oracion[idx]
            idx += 1
            if tokens_compatibles(tok_m, tok_o):
                encontrado = True
                break
        if not encontrado:
            return False
    return True

def tiene_negacion(oracion_norm: str, negaciones) -> bool:
    return any(re.search(p, oracion_norm) for p in negaciones)

def partir_oraciones(texto):
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", str(texto or "")) if p.strip()]

def parse_marco_texto(texto: str):
    partes = texto.split(";")
    if len(partes) != 3:
        raise ValueError("Marco debe ser 'ENTIDADES ; CONTEXTOS ; TERRITORIOS' con exactamente 2 punto y coma")
    def limpiar(p):
        seen, out = set(), []
        for x in p.split(","):
            x = x.strip()
            if not x: continue
            k = normalizar(x)
            if k in seen: continue
            seen.add(k); out.append(x)
        return out
    ent, ctx, terr = map(limpiar, partes)
    if not ent or not ctx or not terr:
        raise ValueError("Marco debe tener al menos una entidad, un contexto y un territorio")
    return {"entidades": ent, "contextos": ctx, "territorios": terr}

def cargar_marco(args):
    if args.marco_json:
        data = json.loads(Path(args.marco_json).read_text(encoding="utf-8-sig"))
        ent = data.get("entidades") or ([data["entidad"]] if data.get("entidad") else [])
        ctx = data.get("contextos") or data.get("actividades") or []
        terr = data.get("territorios") or []
        if not ent or not ctx or not terr:
            raise ValueError("marco-json debe tener entidades, contextos y territorios")
        return {"entidades": [str(x).strip() for x in ent if str(x).strip()],
                "contextos": [str(x).strip() for x in ctx if str(x).strip()],
                "territorios": [str(x).strip() for x in terr if str(x).strip()]}
    if args.marco:
        return parse_marco_texto(args.marco)
    raise ValueError("Debes pasar --marco 'ENTIDADES ; CONTEXTOS ; TERRITORIOS' o --marco-json archivo.json")

def cargar_negaciones(args):
    if args.negaciones_json:
        return json.loads(Path(args.negaciones_json).read_text(encoding="utf-8"))
    return NEGACIONES_DEFAULT

def evaluar_texto(texto, marco, negaciones):
    """Contraste documental conservador: evidencia literal y ventanas contiguas.

    Las coincidencias distribuidas solo se admiten en la misma oración o en
    dos oraciones consecutivas de una misma sección. La coocurrencia no prueba
    identidad: se registra como candidato documental, no como acreditación semántica.
    """
    oraciones = partir_oraciones(texto)
    hallazgos = []
    for i, oracion in enumerate(oraciones):
        hallazgos.append({
            "indice": i,
            "entidades": [x for x in marco["entidades"] if menciona(oracion, x)],
            "contextos": [x for x in marco["contextos"] if menciona_flexible(normalizar(oracion), x)],
            "territorios": [x for x in marco["territorios"] if menciona(oracion, x)],
            "negacion": tiene_negacion(normalizar(oracion), negaciones),
        })
    globales = {k: sorted({v for h in hallazgos for v in h[k]})
                for k in ("entidades", "contextos", "territorios")}
    detalle = {
        "oraciones": len(oraciones),
        "entidad_global": bool(globales["entidades"]),
        "contexto_global": bool(globales["contextos"]),
        "territorio_global": bool(globales["territorios"]),
        "coincidencias": globales,
        "ventanas_candidatas": [],
        "advertencia": "Coocurrencia textual; no verifica identidad ni relación semántica", 
    }
    for i in range(len(oraciones)):
        # Como máximo dos oraciones contiguas: evita mezclar menciones remotas.
        for fin in (i + 1, i + 2):
            if fin > len(oraciones):
                continue
            segmento = hallazgos[i:fin]
            if not all(any(h[k] for h in segmento)
                       for k in ("entidades", "contextos", "territorios")):
                continue
            evidencia = " ".join(oraciones[i:fin])
            candidato = {
                "desde": i, "hasta": fin - 1,
                "evidencia": evidencia,
                "negacion_detectada": any(h["negacion"] for h in segmento),
                "entidades": sorted({v for h in segmento for v in h["entidades"]}),
                "contextos": sorted({v for h in segmento for v in h["contextos"]}),
                "territorios": sorted({v for h in segmento for v in h["territorios"]}),
            }
            detalle["ventanas_candidatas"].append(candidato)
    candidatas = [c for c in detalle["ventanas_candidatas"]
                  if not c["negacion_detectada"]]
    if candidatas:
        elegida = min(candidatas, key=lambda c: (c["hasta"] - c["desde"], c["desde"]))
        detalle["ventana_elegida"] = elegida
        return True, True, True, elegida["evidencia"], detalle
    if detalle["ventanas_candidatas"]:
        detalle["bloqueado_por_negacion"] = True
    return (detalle["entidad_global"], detalle["contexto_global"],
            detalle["territorio_global"], "", detalle)

def validar_marco(marco):
    """Exige dimensiones explicitas sin sustituirlas por valores de casos."""
    if not isinstance(marco, dict):
        raise ValueError("Marco debe ser un diccionario")
    for dimension in ("entidades", "contextos", "territorios"):
        valores = marco.get(dimension)
        if not isinstance(valores, list) or not valores or not all(
            isinstance(valor, str) and valor.strip() for valor in valores
        ):
            raise ValueError(f"Marco requiere lista no vacia de {dimension}")


def evaluar_documento(documento, marco, *, negaciones=None, valores_ausentes=None):
    """API reutilizable: devuelve CANDIDATO_DOCUMENTAL o REVISION.

    No equivale a acreditacion semantica ni autoriza por si sola metricas.
    Acepta titulo/descripcion/canal/url y preserva el documento original.
    """
    if not isinstance(documento, dict):
        raise TypeError("documento debe ser un diccionario")
    return evaluar_video(documento, marco, negaciones=negaciones,
                         valores_ausentes=valores_ausentes)


def evaluar_video(video, marco, negaciones=None, valores_ausentes=None):
    """Evalua un registro documental con Marco explicito; no acredita identidad."""
    validar_marco(marco)
    if negaciones is None:
        negaciones = NEGACIONES_DEFAULT
    titulo = str(video.get("titulo") or "")
    descripcion = str(video.get("descripcion") or "")
    canal = str(video.get("canal") or "")
    url = str(video.get("url") or "")
    valores_ausentes = valores_ausentes or []
    if normalizar(descripcion) in [normalizar(v) for v in valores_ausentes] or normalizar(descripcion) == "":
        descripcion = ""
    texto = f"{titulo}\n{descripcion}".strip()  # Canal es metadato, no prueba de la relacion
    ent, ctx, terr, evidencia, detalle = evaluar_texto(texto, marco, negaciones)
    if ent and ctx and terr and evidencia:
        estado, motivo = "CANDIDATO_DOCUMENTAL", "Coocurrencia contextual en ventana contigua; requiere validacion de relacion e identidad"
    elif not ent:
        estado, motivo = "REVISION", "Entidad no mencionada literalmente; identidad no descartada"
    elif detalle.get("bloqueado_por_negacion"):
        estado, motivo = "REVISION", "Negacion en ventana candidata; alcance no resuelto"
    else:
        estado, motivo = "REVISION", "No se encontro ventana contextual suficiente; revisar evidencia global"
    return {"numero": video.get("numero"), "titulo": titulo, "canal": canal, "url": url,
        "clasificacion": estado, "motivo": motivo,
        "entidad_textual": bool(ent), "contexto_textual": bool(ctx), "territorio_textual": bool(terr),
        "oracion_evidencia": evidencia, "detalle": detalle,
        "hash_texto": hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16],
        "decision_por": "cribado_documental_conservador"}

def main():
    ap = argparse.ArgumentParser(description="DATOS - Contraste Marco vs registros, sin hardcode")
    ap.add_argument("--entrada", required=True, help="JSON lista de videos o dict con 'videos'")
    ap.add_argument("--salida", required=True, help="Carpeta de salida")
    ap.add_argument("--marco", default=None, help="Marco 'ENTIDADES ; CONTEXTOS ; TERRITORIOS'")
    ap.add_argument("--marco-json", default=None, help="Archivo JSON con entidades/contextos/territorios")
    ap.add_argument("--negaciones-json", default=None, help="Archivo JSON con lista de regex de negacion (opcional)")
    ap.add_argument("--valores-ausentes", default="", help="Valores que significan descripcion ausente, separados por | (opcional)")
    args = ap.parse_args()

    marco = cargar_marco(args)
    validar_marco(marco)
    negaciones = cargar_negaciones(args)
    valores_ausentes = [v.strip() for v in args.valores_ausentes.split("|") if v.strip()] if args.valores_ausentes else []
    salida = Path(args.salida); salida.mkdir(parents=True, exist_ok=True)
    raw = Path(args.entrada).read_bytes()
    hash_entrada = hashlib.sha256(raw).hexdigest()[:16]
    videos = json.loads(raw.decode("utf-8-sig"))
    if isinstance(videos, dict):
        videos = videos.get("videos") or videos.get("resultados") or []
    if not isinstance(videos, list):
        raise ValueError("Entrada debe ser lista de videos")
    print(f"Registros: {len(videos)} | Marco: {marco} | hash_entrada={hash_entrada}", flush=True)

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    ruta_jsonl = salida / f"auditoria_{ts}.jsonl"
    resultados = []
    with ruta_jsonl.open("w", encoding="utf-8") as f:
        for i, video in enumerate(videos, 1):
            t0 = time.perf_counter()
            try:
                r = evaluar_video(video, marco, negaciones, valores_ausentes=valores_ausentes)
            except Exception as exc:
                r = {"numero": video.get("numero") if isinstance(video, dict) else None, "titulo": video.get("titulo") if isinstance(video, dict) else "", "canal": video.get("canal") if isinstance(video, dict) else "", "url": video.get("url") if isinstance(video, dict) else "", "clasificacion": "ERROR", "motivo": f"{type(exc).__name__}: {exc}", "entidad_textual": False, "contexto_textual": False, "territorio_textual": False, "oracion_evidencia": "", "detalle": {}, "hash_texto": "", "decision_por": "cribado_documental_conservador"}
            r["segundos"] = round(time.perf_counter() - t0, 2)
            r["marco"] = marco; r["hash_entrada"] = hash_entrada; r["fecha_iso"] = datetime.now(timezone.utc).isoformat()
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n"); f.flush(); resultados.append(r)
            print(f'{i:02d}/{len(videos)} | {r["clasificacion"]} | {r["segundos"]}s | {str(video.get("titulo",""))[:55]}', flush=True)

    campos = ["numero","titulo","canal","url","clasificacion","motivo","entidad_textual","contexto_textual","territorio_textual","oracion_evidencia","hash_texto","segundos"]
    pertinentes = [r for r in resultados if r["clasificacion"] == "CANDIDATO_DOCUMENTAL"]
    no_pert = [r for r in resultados if r["clasificacion"] == "NO PERTINENTE"]  # Estado reservado; este cribado no descarta automaticamente.
    for nombre, filas in [("candidatos_documentales.csv", pertinentes), ("no_pertinentes.csv", no_pert)]:
        with (salida / nombre).open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=campos); w.writeheader()
            for r in filas: w.writerow({c: r.get(c, "") for c in campos})
        print(f"{nombre}: {len(filas)}")
    revision = [r for r in resultados if r["clasificacion"] == "REVISION"]
    with (salida / "revision.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=campos); w.writeheader()
        for r in revision: w.writerow({c: r.get(c, "") for c in campos})
    print(f"CANDIDATOS DOCUMENTALES: {len(pertinentes)} | NO PERTINENTES: {len(no_pert)} | REVISION: {len(revision)}")
    print(f"Auditoria: {ruta_jsonl.resolve()}")

if __name__ == "__main__":
    main()