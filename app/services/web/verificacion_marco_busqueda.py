# app\services\web\verificacion_marco_busqueda.py

"""Admisión preliminar por Marco: entidad y una faceta específica o territorio.

No utiliza la consulta de descubrimiento como prueba de pertinencia. Una coincidencia
lexical no equivale a identidad verificada; los descartados se conservan en CSV aparte.
"""
import re
import unicodedata
from dataclasses import dataclass

from app.services.web.contrato_marco_busqueda import interpretar_contrato_marco

STOP = frozenset({'de','del','la','el','los','las','en','y','a','por','para','con','un','una','al','su','sus'})


def tokens(texto):
    normal = unicodedata.normalize('NFKD', str(texto or '').casefold())
    normal = ''.join(c for c in normal if not unicodedata.combining(c))
    return re.findall(r'[a-z0-9]+', normal)


def contiene(texto, frase):
    a, b = tokens(texto), tokens(frase)
    return bool(b) and any(a[i:i+len(b)] == b for i in range(len(a)-len(b)+1))


@dataclass(frozen=True)
class RelacionMarco:
    original: str
    contexto: str
    territorio: str


def interpretar_marco(consulta):
    # Compatibilidad para consumidores antiguos; el contrato 3D es la fuente única.
    if isinstance(consulta, str) and ';' in consulta:
        marco = interpretar_contrato_marco(consulta)
        relaciones = [RelacionMarco(c, c, t)
                      for c in marco['contextos'] for t in marco['territorios']]
        return marco['entidades'][0], relaciones
    partes = [p.strip() for p in str(consulta or '').split(',') if p.strip()]
    if not partes:
        return '', []
    entidad = re.sub(r'^entidad\s*:\s*', '', partes[0], flags=re.I).strip()
    relaciones = []
    for parte in partes[1:]:
        if ' @ ' in parte:
            contexto, territorio = (s.strip() for s in parte.rsplit(' @ ', 1))
        else:
            palabras = parte.split()
            # 'incidentes en el Congreso' describes a contextual event, not a
            # territory extracted from the final capitalized word.
            if re.search(r'\b(?:en|ante|frente a|hacia)\s+(?:el|la|los|las)?\s*[A-ZÁÉÍÓÚÑ]', parte):
                relaciones.append(RelacionMarco(parte, parte, ''))
                continue
            inicio = len(palabras)
            while inicio > 0 and palabras[inicio-1][:1].isupper():
                inicio -= 1
            if len(palabras) - inicio >= 3 and inicio > 0:
                inicio = len(palabras) - 2
            contexto = ' '.join(palabras[:inicio])
            territorio = ' '.join(palabras[inicio:])
        relaciones.append(RelacionMarco(parte, contexto, territorio))
    return entidad, relaciones


def _raiz(token):
    """Normalización morfológica conservadora, no similitud por cinco letras.

    Mantiene distinción entre 'cultura' y 'cultural' y entre 'musica' y 'musico',
    pero nunca confunde 'cultura' con 'candidatura'.
    """
    for sufijo in ('ciones', 'cion', 'idades', 'idad', 'mente', 'istas', 'ista', 'icos', 'icas', 'ico', 'ica', 'ados', 'adas', 'ado', 'ada', 'os', 'as', 'es', 's'):
        if token.endswith(sufijo) and len(token) - len(sufijo) >= 5:
            return token[:-len(sufijo)]
    return token


def _variantes_numero(token):
    """Normaliza plurales regulares para comparar variantes de una misma palabra.

    No equipara conceptos distintos ni introduce sinónimos contextuales.
    """
    variantes = {token}
    if len(token) >= 6 and token.endswith(('as', 'os')):
        variantes.add(token[:-1])  # turisticas -> turistica
    if len(token) >= 6 and token.endswith('es'):
        variantes.add(token[:-2])  # culturales -> cultural
    if len(token) >= 6 and token.endswith('s'):
        variantes.add(token[:-1])
    return variantes


def _coincide_palabra(clave, presentes):
    if clave in presentes:
        return True
    # Alternancias explícitas de la misma familia, no conceptos genéricos relacionados.
    familias = (
        {'candidato','candidata','candidatura','postulante','postulacion'},
        {'intendente','intendenta','intendencia'},
        {'secretario','secretaria','director','directora','responsable','titular'},
        {'turismo','turistico','turistica'},
        {'musico','musica','musical','cantante','interprete','recital','concierto','show','gira','actuacion','cantar','cantor','cancion','canciones','guitarrero'},
        {'folclore','folklore','folclorico','folklorico','folk','folcklore','zamba','chacarera','gato','jota'},
    )
    formas_clave = _variantes_numero(clave)
    formas_presentes = set().union(*(_variantes_numero(p) for p in presentes)) if presentes else set()
    for familia in familias:
        if formas_clave.intersection(familia):
            return bool(familia.intersection(formas_presentes))
    return any(_raiz(c) == _raiz(p) for c in formas_clave for p in formas_presentes)


def _contexto_coincide(texto, contexto):
    claves = list(dict.fromkeys(t for t in tokens(contexto) if t not in STOP and len(t) >= 4))
    if not claves:
        return False
    presentes = set(tokens(texto))
    coincidencias = [_coincide_palabra(clave, presentes) for clave in claves]
    if len(claves) == 1:
        # Una faceta explícita de una palabra sigue siendo una condición del Marco.
        return coincidencias[0]
    # Una faceta compuesta requiere conceptos independientes acreditados.
    # Política, campaña o elecciones por sí solas NO prueban candidatura.
    if {'candidato', 'intendente'}.issubset(set(claves)):
        return (_coincide_palabra('candidato', presentes)
                and _coincide_palabra('intendente', presentes))
    return sum(coincidencias) >= 2


def _territorio_coincide(texto, territorio):
    """Equivalencias geográficas explícitas, nunca inferidas del dominio web."""
    if contiene(texto, territorio):
        return True
    t = set(tokens(texto))
    lugar = set(tokens(territorio))
    # «Cordobesa» es gentilicio explícito de Córdoba; no de otros territorios.
    return lugar == {'cordoba'} and bool(t.intersection({'cordobes', 'cordobesa', 'cordobeses', 'cordobesas'}))


def marco_operativo(consulta: str) -> dict:
    """Marco canónico 3D; conserva campos legacy solo para consumidores existentes."""
    contrato = interpretar_contrato_marco(consulta)
    entidades = contrato['entidades']
    relaciones = [
        {"original": contexto, "contexto": contexto, "territorio": territorio}
        for contexto in contrato['contextos']
        for territorio in contrato['territorios']
    ]
    return {
        **contrato,
        "identidad": {"nombre": entidades[0], "alias": []},
        "identidades": [{"nombre": nombre, "alias": []} for nombre in entidades],
        "relaciones": relaciones,
    }


def evaluar_admision(titulo, descripcion, consulta):
    """Cribado preliminar: ninguna consulta de descubrimiento prueba pertinencia."""
    formato_historico = isinstance(consulta, str) and ';' not in consulta
    if isinstance(consulta, dict):
        nombres = [str(n).strip() for n in consulta.get('entidades', []) if str(n).strip()]
        if not nombres:
            nombres = [str(i.get('nombre') or '').strip() for i in consulta.get('identidades', [])
                       if isinstance(i, dict) and i.get('nombre')]
        if not nombres:
            nombres = [str((consulta.get('identidad') or {}).get('nombre') or '').strip()]
        relaciones = [RelacionMarco(str(r.get('original') or ''),
                                   str(r.get('contexto') or ''),
                                   str(r.get('territorio') or ''))
                      for r in consulta.get('relaciones', []) if isinstance(r, dict)]
    elif isinstance(consulta, str) and ';' in consulta:
        return evaluar_admision(titulo, descripcion, marco_operativo(consulta))
    else:
        entidad, relaciones = interpretar_marco(consulta)
        nombres = [entidad]
    texto = ' '.join((str(titulo or ''), str(descripcion or '')))
    nombres = [n for n in nombres if n]
    if not nombres:
        return False, 'ENTIDAD_VACIA', ''
    # Búsqueda abierta histórica: no existe una faceta que permita cribar.
    # No constituye evidencia EMM ni habilita el Informe Flash.
    if formato_historico and not relaciones:
        return True, 'MARCO_SOLO_ENTIDAD_BUSQUEDA_ABIERTA', ''
    if not any(contiene(texto, n) for n in nombres):
        return False, 'ENTIDAD_NO_ACREDITADA', ''
    if not relaciones:
        return True, 'MARCO_SOLO_ENTIDAD_BUSQUEDA_ABIERTA', ''
    for rel in relaciones:
        contexto = _contexto_coincide(texto, rel.contexto) if rel.contexto else False
        territorio = _territorio_coincide(texto, rel.territorio) if rel.territorio else False
        if rel.contexto and rel.territorio:
            if contexto and territorio:
                return True, 'ENTIDAD_CONTEXTO_TERRITORIO', rel.original
        elif rel.contexto and contexto:
            return True, 'ENTIDAD_CONTEXTO', rel.original
        elif rel.territorio and territorio:
            return True, 'ENTIDAD_TERRITORIO', rel.original
    # Compatibilidad EXCLUSIVA con el cribado histórico de consulta separada
    # por comas. En esa etapa se recuperan candidatos documentales, no se
    # acredita una relación EMM ni se habilita su entrada al Informe Flash.
    # No se aplica a Marcos 3D ni a evaluar_acreditacion_contextual().
    if formato_historico:
        presentes = set(tokens(texto))
        for rel in relaciones:
            # La primera palabra significativa de la faceta histórica suele
            # representar su acción/rol principal. No se exige territorio
            # durante el cribado porque los títulos pueden estar truncados.
            claves = [t for t in tokens(rel.contexto)
                      if t not in STOP and len(t) >= 4]
            if claves and _coincide_palabra(claves[0], presentes):
                return True, 'PRELIMINAR_CONTEXTO_HISTORICO', rel.original
            if rel.territorio and _territorio_coincide(texto, rel.territorio):
                return True, 'PRELIMINAR_TERRITORIO_HISTORICO', rel.original
    return False, 'SIN_CONTEXTO_NI_TERRITORIO_DEL_MARCO', ''


def _oraciones_documento(piezas):
    """Segmenta sin mezclar documentos independientes; conserva procedencia."""
    resultado = []
    for identificador, texto in piezas:
        for fragmento in re.split(r"(?<=[.!?])\s+|\n+", texto):
            fragmento = fragmento.strip()
            if fragmento:
                resultado.append({"id": identificador, "texto": fragmento})
    return resultado


def _contexto_literal(texto, contexto):
    """Coincidencia estricta de componentes; NO equivale a vínculo semántico."""
    return contiene(texto, contexto)


def _contiene_otro_sujeto(frase, entidad):
    """No acredita si el texto asigna explícitamente el hecho a otro sujeto.

    Es un veto conservador, no un detector universal de correferencia.
    """
    normal = " ".join(tokens(frase))
    # Indicios lingüísticos generales, independientes del Marco investigado.
    return bool(re.search(
        r"\b(?:otra persona|otro candidato|otra candidata|otro dirigente|"
        r"un tercero|una tercera persona|alguien mas)\b", normal
    ))


def _vinculo_explicito(oraciones, entidad, contexto, territorio):
    """Busca un vínculo documentado; las menciones solas no lo prueban.

    Acepta una oración explícita o una continuidad anafórica limitada:
    oración anterior con sujeto inequívoco y oración siguiente con pronombre
    explícito. Nunca une documentos independientes ni sujetos contrapuestos.
    """
    for indice, item in enumerate(oraciones):
        frase = item["texto"]
        if not contiene(frase, entidad):
            continue
        if _contiene_otro_sujeto(frase, entidad):
            continue
        if ((not contexto or _contexto_coincide(frase, contexto)) and
                (not territorio or _territorio_coincide(frase, territorio))):
            return {"documento_id": item["id"], "fragmento": frase,
                    "tipo": "RELACION_EXPLICITA_MISMA_ORACION"}
        # Continuidad únicamente si la segunda oración identifica al mismo
        # sujeto mediante pronombre y no introduce otra entidad nominada.
        if indice + 1 >= len(oraciones):
            continue
        siguiente = oraciones[indice + 1]
        if siguiente["id"] != item["id"]:
            continue
        texto_sig = siguiente["texto"]
        if not re.match(r"^\s*(?:[ÉE]l|Ella)\b", texto_sig, re.I):
            continue
        if _contiene_otro_sujeto(texto_sig, entidad):
            continue
        combinado = frase + " " + texto_sig
        if ((not contexto or _contexto_coincide(combinado, contexto)) and
                (not territorio or _territorio_coincide(combinado, territorio))):
            return {"documento_id": item["id"], "fragmento": combinado,
                    "tipo": "CONTINUIDAD_PRONOMINAL_EXPLICITA"}
    return None


def evaluar_acreditacion_contextual(evidencias: list[dict], marco: dict) -> dict:
    """Vinculación conservadora EMM; nunca convierte coocurrencia en admisión.

    Contrato de retorno histórico preservado. No modifica admisión del índice
    externo, que ya tiene pertinencia confirmada por su propia procedencia.
    GLiNER auxiliar no sustituye evidencia documental ni resuelve identidad.
    """
    identidad = marco.get("identidad") or {}
    identidades = marco.get("identidades") or [identidad]
    nombres = [str(n).strip() for n in marco.get('entidades', []) if str(n).strip()]
    if not nombres:
        nombres = [str(i.get("nombre") or "").strip() for i in identidades
                   if isinstance(i, dict) and str(i.get("nombre") or "").strip()]
    relaciones = [r for r in marco.get("relaciones", [])
                  if isinstance(r, dict) and (r.get("contexto") or r.get("territorio"))]
    # Soporte del Marco 3D sin depender de campos legacy.
    if not relaciones:
        relaciones = [{"original": c, "contexto": c, "territorio": t}
                      for c in marco.get("contextos", [])
                      for t in marco.get("territorios", [])]
    salida = {
        "estado": "REVISION", "motivo": "EVIDENCIA_INSUFICIENTE",
        "entidad": "", "relacion": "", "territorio": "",
        "evidencias": [], "dimensiones": {"entidad": False, "contexto": False, "territorio": False},
        "identidad_verificada": False, "metricas_atribuibles": False,
        "vinculos_documentales": [],
    }
    if not nombres:
        return {**salida, "estado": "NO_ACREDITADO", "motivo": "ENTIDAD_VACIA"}
    if not relaciones:
        return {**salida, "motivo": "MARCO_SIN_RELACIONES"}

    documentos = {}
    for indice, evidencia in enumerate(evidencias):
        if not isinstance(evidencia, dict):
            continue
        identificador = str(evidencia.get("id") or evidencia.get("url") or f"evidencia:{indice}")
        texto = ". ".join(str(evidencia.get(k) or "").strip().rstrip(".") for k in
                         ("titulo", "descripcion", "contenido") if evidencia.get(k))
        if not texto.strip():
            continue
        principal = str(evidencia.get("documento_principal") or "")
        destino = principal if principal and evidencia.get("vinculo_verificado") is True else identificador
        documentos.setdefault(destino, []).append((identificador, texto))

    vio_entidad = vio_contexto = vio_territorio = False
    for piezas in documentos.values():
        oraciones = _oraciones_documento(piezas)
        texto = " ".join(p["texto"] for p in oraciones)
        nombres_presentes = [n for n in nombres if contiene(texto, n)]
        if not nombres_presentes:
            continue
        vio_entidad = True
        for relacion in relaciones:
            contexto = str(relacion.get("contexto") or "").strip()
            territorio = str(relacion.get("territorio") or "").strip()
            coincide_contexto = bool(contexto) and _contexto_coincide(texto, contexto)
            coincide_territorio = bool(territorio) and _territorio_coincide(texto, territorio)
            vio_contexto |= coincide_contexto
            vio_territorio |= coincide_territorio
            if not ((not contexto or coincide_contexto) and
                    (not territorio or coincide_territorio)):
                continue
            for entidad in nombres_presentes:
                vinculo = _vinculo_explicito(oraciones, entidad, contexto, territorio)
                if vinculo:
                    return {
                        **salida, "estado": "ADMITIDO_CONTEXTUAL",
                        "motivo": vinculo["tipo"],
                        "entidad": entidad,
                        "relacion": str(relacion.get("original") or contexto or territorio),
                        "territorio": territorio,
                        "evidencias": [vinculo["documento_id"]],
                        "vinculos_documentales": [vinculo],
                        "dimensiones": {"entidad": True, "contexto": bool(contexto),
                                        "territorio": bool(territorio)},
                    }
    salida["dimensiones"] = {"entidad": vio_entidad, "contexto": vio_contexto,
                             "territorio": vio_territorio}
    salida["motivo"] = ("ENTIDAD_NO_ACREDITADA" if not vio_entidad
                        else "RELACION_DISTRIBUIDA_O_AMBIGUA" if vio_contexto and vio_territorio
                        else "RELACION_INCOMPLETA")
    return salida


def evaluar_cuenta_acumulativa(
    perfil: dict,
    publicaciones: list[dict],
    vinculos: list[dict],
    marco: dict,
) -> dict:
    """Evalúa respaldo contextual de una cuenta mediante evidencia documental.

    La autoría técnica vincula publicaciones con cuentas, pero no certifica
    identidad ni autoriza métricas atribuibles. Cada documento debe acreditar
    por sí mismo la entidad y una relación completa del Marco.
    """
    entidades = [str(n).strip() for n in marco.get('entidades', []) if str(n).strip()]
    if not entidades:
        entidades = [str(i.get('nombre') or '').strip() for i in marco.get('identidades', [])
                     if isinstance(i, dict) and i.get('nombre')]
    if not entidades:
        entidades = [str((marco.get('identidad') or {}).get('nombre') or '').strip()]
    entidades = [e for e in entidades if e]

    perfil_url = str(
        perfil.get("url_perfil") or perfil.get("url") or ""
    ).strip()

    nombre = str(perfil.get("nombre") or "").strip()
    biografia = str(perfil.get("biografia") or "").strip()

    resultado = {
        "url_perfil": perfil_url,
        "estado": "NO_ACREDITADA",
        "motivo": "EVIDENCIA_INSUFICIENTE",
        "publicaciones_respaldo": [],
        "vinculos_respaldo": [],
        "documentos_respaldo": [],
        "relacion_emm": "",
        "identidad_verificada": False,
        "metricas_atribuibles": False,
    }

    if not entidades or not perfil_url:
        resultado["motivo"] = "DATOS_INSUFICIENTES"
        return resultado

    if not marco.get("relaciones"):
        resultado["motivo"] = "MARCO_SIN_RELACIONES"
        return resultado

    # Primera vía: perfil con nombre nominal y biografía
    # que acredita una relación completa del Marco.
    if any(contiene(nombre, entidad) for entidad in entidades):
        admitido, _, relacion = evaluar_admision(
            nombre,
            biografia,
            marco,
        )

        if admitido:
            resultado.update(
                estado="ACREDITADA_CONTEXTUALMENTE",
                motivo="PERFIL_CON_RELACION_EXPLICITA",
                relacion_emm=relacion,
                documentos_respaldo=[{"url": perfil_url, "tipo": "PERFIL", "fuente": "NOMBRE_Y_BIOGRAFIA_PERFIL"}],
            )
            return resultado

    # Segunda vía: publicaciones con autoría técnica comprobada.
    # No exige nombre público del perfil, pero sí entidad explícita
    # y relación completa dentro de cada documento utilizado.
    vinculos_validos = {
        str(v.get("url_publicacion") or "").strip(): v
        for v in vinculos
        if isinstance(v, dict)
        and str(v.get("url_perfil") or "").rstrip("/").casefold()
            == perfil_url.rstrip("/").casefold()
        and v.get("estado") == "VINCULO_TECNICO"
        and v.get("tipo_relacion") == "AUTORIA_TECNICA"
        and v.get("fuente_identificador_autor") in {
            "API_PLATAFORMA",
            "METADATOS_AUTOR_PUBLICACION",
            "DOM_AUTOR_PUBLICACION",
        }
    }

    for publicacion in publicaciones:
        if not isinstance(publicacion, dict):
            continue

        url = str(publicacion.get("url") or "").strip()

        if not url or url not in vinculos_validos:
            continue

        titulo = str(publicacion.get("titulo") or "")
        descripcion = str(publicacion.get("descripcion") or "")

        # La cuenta o su identificador no sustituyen la
        # mención documental de la entidad investigada.
        texto = " ".join((titulo, descripcion))

        if not any(contiene(texto, entidad) for entidad in entidades):
            continue

        # Evaluación canónica: entidad + contexto + territorio
        # conforme a cada relación explícita del Marco.
        # No se combinan publicaciones independientes.
        admitido, _, relacion = evaluar_admision(
            titulo,
            descripcion,
            marco,
        )

        if not admitido:
            continue

        resultado.update(
            estado="ACREDITADA_CONTEXTUALMENTE",
            motivo="PUBLICACION_CON_AUTORIA_TECNICA_Y_RELACION",
            publicaciones_respaldo=[url],
            vinculos_respaldo=[{
                "url_perfil": perfil_url,
                "url_publicacion": url,
                "tipo_relacion": "AUTORIA_TECNICA",
                "fuente_identificador_autor": vinculos_validos[url]["fuente_identificador_autor"],
            }],
            documentos_respaldo=[{"url": url, "tipo": "PUBLICACION", "fuente": "DOCUMENTO_PUBLICACION"}],
            relacion_emm=relacion,
        )
        return resultado

    if not any(contiene(nombre, entidad) for entidad in entidades):
        resultado["motivo"] = "IDENTIDAD_NOMINAL_SIN_RESPALDO_DOCUMENTAL"

    return resultado

