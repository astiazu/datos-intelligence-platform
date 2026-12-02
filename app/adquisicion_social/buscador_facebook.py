"""B6.23.5: descubrimiento y lectura pública de Facebook (prueba aislada).

No usa sesiones, credenciales, evasión de bloqueos ni modifica servicios DATOS.
Ejemplo:
 python -m app.adquisicion_social.buscador_facebook "Marcha Federal Universitaria 2026" --url https://www.facebook.com/.../posts/123/
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from urllib.parse import parse_qs, urlencode, unquote, urlparse

import httpx
from bs4 import BeautifulSoup


DOM_JS = r'''() => {
 const norm=s=>String(s||'').replace(/[\u00a0\u202f]/g,' ').replace(/\s+/g,' ').trim();
 const visible=e=>{if(!e||!e.isConnected)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'};
 const all=[...document.querySelectorAll('[role="article"]')].filter(visible);
 const commentRx=/^(comentario de|comment by|respuesta de|reply by)/i;
 const isComment=e=>commentRx.test(norm(e.getAttribute('aria-label')));
 const post=all.find(e=>!isComment(e))||null;
 // Fail closed: only collect comments in the contiguous DOM segment following the first post.
 // A subsequent non-comment article closes that segment; no mixing across feed posts.
 let started=false,closed=false;const comments=[];
 for(const e of all){
   if(e===post){started=true;continue;}
   if(!started||closed)continue;
   if(!isComment(e)){closed=true;continue;}
   comments.push(e);
 }
 const extractReaction=e=>{
   const labels=[...e.querySelectorAll('[aria-label]')].filter(visible).map(x=>norm(x.getAttribute('aria-label')));
   const rx=/(\d[\d.,]*(?:\s*(?:mil|millones|k|m))?)\s+(?:reacciones|reactions|reacci[oó]n|reaction)/i;
   const found=labels.map(x=>x.match(rx)).find(Boolean);
   return found?{texto:found[0],valor:found[1],estado:'CANDIDATO_DOM'}:null;
 };
 const out=comments.map((e,i)=>({indice:i+1,etiqueta:norm(e.getAttribute('aria-label')),texto:norm(e.innerText).slice(0,4000),es_respuesta:/^(respuesta de|reply by)/i.test(norm(e.getAttribute('aria-label'))),reacciones:extractReaction(e),reacciones_etiquetas:[...new Set([...e.querySelectorAll('[aria-label]')].filter(visible).map(x=>norm(x.getAttribute('aria-label'))).filter(x=>/reaccion|reaction/i.test(x)))].slice(0,8)}));
 // Restrict publication counters to the post's own text; never parse the full page body.
 const postText=norm(post?.innerText||'');
 const metrics={};
 for(const [key,rx] of Object.entries({
   reacciones:/(?:todas las reacciones|all reactions)[:\s]*(\d[\d.,]*(?:\s*(?:mil|millones|k|m))?)/i,
   comentarios:/(\d[\d.,]*(?:\s*(?:mil|millones|k|m))?)\s+(?:comentarios|comments)/i,
   compartidos:/(\d[\d.,]*(?:\s*(?:mil|millones|k|m))?)\s+(?:veces compartid[oa]s?|compartid[oa]s?|shares?)/i
 })) {const m=postText.match(rx);metrics[key]=m?{texto:m[0],valor_literal:m[1],estado:'CANDIDATO_CONTENEDOR_PUBLICACION'}:null;}
 const meta=q=>document.querySelector(q)?.getAttribute('content')||null;
 return {url:location.href,titulo:document.title,texto_publicacion_candidato:meta('meta[property="og:description"]'),fecha_candidata:document.querySelector('time[datetime]')?.getAttribute('datetime')||null,
 comentarios:out,metricas_candidatas:metrics,articulos_visibles:all.length,publicacion_contenedor_detectado:!!post,
 corte_por_siguiente_articulo:closed,comentarios_sin_atribucion_excluidos:all.filter(e=>isComment(e)).length-comments.length,
 texto_publicacion_contenedor:postText.slice(0,1600),texto_visible_muestra:norm(document.body?.innerText).slice(0,1200)};
}'''


# B6.23.13.3: contadores de Reels por controles accesibles.
# No usa valores fijos ni interpreta el orden de los contadores.
DOM_REEL_JS = r'''() => {
 const norm = s => String(s || "").replace(/\s+/g, " ").trim();
 const visible = e => {
   if (!e || !e.isConnected) return false;
   const r = e.getBoundingClientRect();
   const s = getComputedStyle(e);
   return r.width > 0 && r.height > 0 &&
          s.display !== "none" && s.visibility !== "hidden";
 };

 const ruta = location.pathname.match(/^\/reel\/(\d+)\/?$/i) ||
    location.pathname.match(/\/videos\/(?:[^/]+\/)?(\d+)\/?$/i) ||
    (location.pathname.replace(/\/$/, "") === "/watch"
      ? [null, new URLSearchParams(location.search).get("v")] : null);
 const resultado = {
   formato: "REEL",
   reel_id: ruta ? ruta[1] : null,
   publicacion_contenedor_detectado: false,
   metricas_candidatas: {
     reacciones: null,
     comentarios: null,
     compartidos: null
   },
   controles_detectados: [],
   ambiguos: []
 };

 if (!ruta || !/^\d+$/.test(String(ruta[1] || ""))) return resultado;

 const reglas = [
   ["reacciones", /^(?:me gusta|like)(?:\s*[,：:]\s*\d[\d.,]*(?:\s*(?:mil|millones|k|m))?(?:\s+(?:reactions?|reacciones?|likes?|me gusta))?)?$/i],
   ["comentarios", /^(?:comentar|comment)(?:\s*[,：:]\s*\d[\d.,]*(?:\s*(?:mil|millones|k|m))?(?:\s+(?:comments?|comentarios?))?)?$/i],
   ["compartidos", /^(share|compartir)(?:\b|,)/i]
 ];

 const controles = [...document.querySelectorAll(
   'button[aria-label], [role="button"][aria-label]'
 )].filter(visible);

 const contadores = [...document.querySelectorAll("span")]
   .filter(visible)
   .filter(e => /^\d[\d.,]*(?:\s*(?:mil|millones|k|m))?$/i.test(norm(e.innerText)))
   .filter(e => ![...e.children].some(
     h => norm(h.innerText) === norm(e.innerText)
   ));

 const candidatos = {};

 for (const [campo, rx] of reglas) {
   const encontrados = [];

   for (const boton of controles) {
     const etiqueta = norm(boton.getAttribute("aria-label"));
     if (!rx.test(etiqueta)) continue;

     const b = boton.getBoundingClientRect();
     const centro = b.x + b.width / 2;

     const proximos = contadores.filter(e => {
       const r = e.getBoundingClientRect();
       const cx = r.x + r.width / 2;
       return Math.abs(cx - centro) <= 12 &&
              r.y >= b.bottom &&
              r.y - b.bottom <= 22;
     });

     if (proximos.length !== 1) continue;

     const numero = norm(proximos[0].innerText);
    // Buscar un ancestro común cercano entre el control y su contador.
    // No asociar elementos pertenecientes a regiones DOM independientes.
    let grupo = boton;
    let niveles = 0;

    while (
    grupo &&
    !grupo.contains(proximos[0]) &&
    niveles < 6
    ) {
    grupo = grupo.parentElement;
    niveles++;
    }

    if (!grupo || !grupo.contains(proximos[0])) continue;

     // Si la etiqueta incluye un total, debe coincidir.
     const totalEtiqueta = etiqueta.match(
       /(\d[\d.,]*)\s+(?:shares?|compartid[oa]s?)/i
     );
     if (totalEtiqueta && totalEtiqueta[1] !== numero) {
       resultado.ambiguos.push(campo + ":ETIQUETA_DIFIERE");
       continue;
     }

     encontrados.push({
       valor_literal: numero,
       texto: numero,
       etiqueta_control: etiqueta,
       estado: "CANDIDATO_CONTROL_REEL"
     });
   }

   if (encontrados.length === 1) {
     candidatos[campo] = encontrados[0];
   } else if (encontrados.length > 1) {
     resultado.ambiguos.push(campo + ":MULTIPLES_CONTROLES");
   }

   resultado.controles_detectados.push({
     campo,
     controles: encontrados.length
   });
 }

 // Evitar asociar un mismo número DOM a métricas distintas.
 const valores = Object.values(candidatos);
 if (valores.length !== new Set(
   valores.map(v => v.etiqueta_control + "|" + v.valor_literal)
 ).size) {
   resultado.ambiguos.push("CONTADORES_DUPLICADOS");
 }

 // El ID procede de la URL final, no del texto del feed.
 resultado.publicacion_contenedor_detectado =
   valores.length > 0 && resultado.ambiguos.length === 0;

 if (resultado.publicacion_contenedor_detectado) {
   resultado.metricas_candidatas = {
     ...resultado.metricas_candidatas,
     ...candidatos
   };
 }

 return resultado;
}'''


# L4.9.2.9 — Lectura documental exploratoria de Reels, separada de contadores.
# Los candidatos no se consideran acreditados sin asociación documental.
DOM_REEL_DOCUMENTO_JS = r'''() => {
  const norm = s => String(s || '').replace(/[\u00a0\u202f]/g, ' ').replace(/\s+/g, ' ').trim();
  const visible = e => {
    if (!e || !e.isConnected) return false;
    const r = e.getBoundingClientRect(), st = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && st.display !== 'none' && st.visibility !== 'hidden';
  };
  const meta = key => document.querySelector(`meta[property="${key}"],meta[name="${key}"]`)?.getAttribute('content') || null;
  const ruta = location.pathname.match(/^\/reel\/(\d+)\/?$/i);
  const articulos = [...document.querySelectorAll('[role="article"]')].filter(visible);
  const comentarioRx = /^(comentario de|comment by|respuesta de|reply by)/i;
  const comentarios = articulos.filter(e => comentarioRx.test(norm(e.getAttribute('aria-label'))))
    .map((e,i) => ({indice:i+1, etiqueta:norm(e.getAttribute('aria-label')),
      texto:norm(e.innerText).slice(0,4000),
      es_respuesta:/^(respuesta de|reply by)/i.test(norm(e.getAttribute('aria-label'))),
      asociacion_reel:'NO_VERIFICADA'}));
  const tiempos = [...document.querySelectorAll('time[datetime]')].filter(visible)
    .map(e => ({fecha_literal:e.getAttribute('datetime'),texto_visible:norm(e.innerText)}));
  const candidatosTexto = [...document.querySelectorAll('[role="article"]')].filter(visible)
    .filter(e => !comentarioRx.test(norm(e.getAttribute('aria-label'))))
    .map(e => norm(e.innerText).slice(0,8000)).filter(Boolean).slice(0,5);
  return {
    reel_id:ruta ? ruta[1] : null, url_final:location.href,
    metadatos:{titulo_og:meta('og:title'),descripcion_og:meta('og:description'),
      descripcion_html:meta('description'),autor_og:meta('article:author'),
      fecha_og:meta('article:published_time')},
    textos_contenedor_candidatos:candidatosTexto,
    fechas_dom_candidatas:tiempos.slice(0,15),
    comentarios_candidatos:comentarios.slice(0,100),
    comentarios_detectados:comentarios.length,
    estado:'CANDIDATOS_DOCUMENTALES_NO_ACREDITADOS',
    advertencia:'Metadatos, textos y comentarios no acreditan pertenencia al Reel sin asociación verificable.'
  };
}'''


# B6.23.13.3 — Candidatos de visualizaciones públicas.
# No confundir visualizaciones con reacciones o alcance.
DOM_REEL_VISTAS_JS = r'''() => {
  const norm = s => String(s || "")
    .replace(/[\u00a0\u202f]/g, " ")
    .replace(/\s+/g, " ").trim();

  const patron = /(\d[\d.,]*(?:\s*(?:mil|millones|k|m))?)\s+(visualizaciones|vistas|views|plays|reproducciones)\b/i;

  const elementos = [...document.querySelectorAll(
    '[aria-label], [title], span'
  )].filter(e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });

  const hallazgos = [];

  for (const e of elementos) {
    const textos = [
      e.getAttribute("aria-label"),
      e.getAttribute("title"),
      e.children.length === 0 ? e.innerText : null
    ];

    for (const texto of textos) {
      const m = norm(texto).match(patron);
      if (!m) continue;

      hallazgos.push({
        valor_literal: m[1],
        etiqueta_original: m[2],
        texto: norm(texto).slice(0, 180),
        estado: "CANDIDATO_VISTAS_REEL_DOM"
      });
    }
  }

  const unicos = [...new Map(
    hallazgos.map(x => [
      x.valor_literal + "|" + x.etiqueta_original.toLowerCase(),
      x
    ])
  ).values()];
  // Identificar el reproductor principal visible.
  const reproductores = [...document.querySelectorAll("video")]
    .filter(e => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    })
    .sort((a, b) => {
      const ra = a.getBoundingClientRect();
      const rb = b.getBoundingClientRect();
      return rb.width * rb.height - ra.width * ra.height;
    });

  const principal = reproductores[0] || null;
  const rectVideo = principal?.getBoundingClientRect();

  // Buscar exclusivamente contadores situados inmediatamente
  // debajo del reproductor principal y dentro de su ancho.
  const asociados = rectVideo
    ? [...document.querySelectorAll("span")]
        .filter(e => {
          const r = e.getBoundingClientRect();
          const texto = norm(e.innerText);

          return (
            r.width > 0 &&
            r.height > 0 &&
            r.x >= rectVideo.left &&
            r.right <= rectVideo.right + 12 &&
            r.y >= rectVideo.bottom &&
            r.y - rectVideo.bottom <= 180 &&
            patron.test(texto) &&
            ![...e.children].some(c =>
              patron.test(norm(c.innerText))
            )
          );
        })
        .map(e => {
          const texto = norm(e.innerText);
          const m = texto.match(patron);

          return {
            valor_literal: m[1],
            etiqueta_original: m[2],
            texto: texto.slice(0, 180),
            estado: "CANDIDATO_VISTAS_VIDEO_PRINCIPAL_DOM"
          };
        })
    : [];

  const asociadosUnicos = [...new Map(
    asociados.map(x => [
      x.valor_literal + "|" + x.etiqueta_original.toLowerCase(),
      x
    ])
  ).values()];

  const seleccion = rectVideo ? asociadosUnicos : unicos;

  return {
    candidato: seleccion.length === 1 ? seleccion[0] : null,
    candidatos_detectados: seleccion.slice(0, 30),
    cantidad_candidatos: seleccion.length,
    estado: seleccion.length === 1
      ? "CANDIDATO_DOM"
      : seleccion.length > 1 ? "AMBIGUO" : "NO_VISIBLE"
  };
}'''


DOM_MORE = r'''() => {
 const rx=/\b(?:ver|view|see|mostrar|show)\s+\d[\d.,\s]*\s+(?:respuestas|replies)\b/i;
 for(const e of document.querySelectorAll('button,a,[role="button"]')) {
   const t=(e.innerText||'').replace(/\s+/g,' ').trim();
   if(rx.test(t)&&t.length<100&&e.getBoundingClientRect().width>0&&!e.dataset.datosVisitado){e.dataset.datosVisitado='1';e.dataset.datosObjetivo='1';return t;}
 }
 return null;
}'''


# B6.23.5.2: expansión optativa de conversación; no modifica la lectura original.
DOM_EXPANDIR = r'''() => {
 const norm=s=>String(s||'').replace(/\s+/g,' ').trim();
 const rx=/(?:ver|mostrar|view|see)\s+\d[\d.,\s]*\s+(?:respuestas|replies)|(?:ver|mostrar|view|see)\s+(?:m[aá]s|more)\s+(?:comentarios|comments|respuestas|replies)/i;
 for(const e of document.querySelectorAll('button,a,[role="button"],span')){
  const t=norm(e.innerText),r=e.getBoundingClientRect();
  if(!rx.test(t)||t.length>100||!r.width||!r.height)continue;
  if([...e.children].some(c=>rx.test(norm(c.innerText))&&norm(c.innerText).length<100))continue;
  const target=e.closest('button,a,[role="button"]')||e;
  if(target.dataset.datosIntentado==='1')continue;
  target.dataset.datosIntentado='1';target.setAttribute('data-datos-expandir','1');return t;
 }
 return null;
}'''


def ampliar_conversacion(page, base: dict, max_pasos: int = 35) -> None:
    # La lectura base y sus métricas no se sustituyen nunca.
    inicio=time.monotonic()
    mejor=base
    intentos=[]
    fallos=[]
    sin_avance=0
    for paso in range(max_pasos):
        if time.monotonic()-inicio>150:break
        anterior=len(mejor.get('comentarios',[]))
        control=page.evaluate(DOM_EXPANDIR)
        if control:
            try:
                page.locator('[data-datos-expandir="1"]').first.click(timeout=3500)
                intentos.append(control)
                page.wait_for_timeout(1200)
            except Exception as exc:
                fallos.append(str(exc).splitlines()[0][:150])
            finally:
                try:page.evaluate('document.querySelectorAll("[data-datos-expandir]").forEach(e=>e.removeAttribute("data-datos-expandir"))')
                except Exception:pass
        else:
            page.mouse.wheel(0,650)
            page.wait_for_timeout(1000)
        try:
            actual=page.evaluate(DOM_JS)
        except Exception as exc:
            fallos.append(str(exc).splitlines()[0][:150]);break
        if len(actual.get('comentarios',[]))>len(mejor.get('comentarios',[])):
            mejor=actual
        sin_avance=sin_avance+1 if len(mejor['comentarios'])==anterior else 0
        if sin_avance>=8 and not control:break
    comentarios=mejor.get('comentarios',[])
    base['conversacion_ampliada']={
        'comentarios_visibles_maximos':len(comentarios),
        'comentarios_principales':sum(not c['es_respuesta'] for c in comentarios),
        'respuestas':sum(c['es_respuesta'] for c in comentarios),
        'controles_intentados':intentos,
        'errores':fallos,
        'comentarios':comentarios,
        'asociacion_padre_hijo':'NO_VERIFICADA',
        'estado':'LECTURA_PARCIAL_NO_EQUIVALE_TOTAL_ANUNCIADO',
        'advertencia':'Una respuesta detectada no implica padre identificado. La página puede ocultar o virtualizar comentarios.'
    }


def es_facebook(url: str) -> bool:
    p=urlparse(url)
    return p.scheme=='https' and p.hostname in {'facebook.com','www.facebook.com','m.facebook.com','web.facebook.com'}


def identificar_formato_publicacion(url: str) -> str | None:
    """Reconoce formatos públicos; no implica acceso ni métricas verificadas."""
    p = urlparse(url)
    if not es_facebook(url):
        return None
    ruta = p.path.lower().rstrip("/")
    if re.fullmatch(r"/reel/\d+", ruta):
        return "REEL"
    if ruta == "/watch" and parse_qs(p.query).get("v", [""])[0].isdigit():
        return "VIDEO_WATCH"
    if re.search(r"/videos/(?:[^/]+/)*\d+$", ruta):
        return "VIDEO"
    if re.search(r"/posts/(?:[^/]+/)*(?:\d+|pfbid[a-z0-9]+)$", ruta):
        return "POST"
    if ruta == "/permalink.php" and parse_qs(p.query).get("story_fbid"):
        return "PERMALINK"
    return None


def normalizar_url(url: str) -> str | None:
    p = urlparse(url.strip())
    if p.hostname in {"duckduckgo.com", "www.duckduckgo.com"}:
        url = unquote(parse_qs(p.query).get("uddg", [""])[0])
        p = urlparse(url)
    if not es_facebook(url):
        return None
    if any(s in p.path.lower() for s in ("/login", "/privacy", "/help", "/recover")):
        return None
    # Los identificadores de watch y permalink viven en la query.
    # Eliminarla indiscriminadamente convierte un video en /watch sin identidad.
    ruta = p.path.lower().rstrip("/")
    parametros = parse_qs(p.query)
    if ruta == "/watch":
        video = parametros.get("v", [""])[0]
        if not video.isdigit():
            return None
        query = urlencode({"v": video})
    elif ruta == "/permalink.php":
        valores = {k: parametros[k][0] for k in ("story_fbid", "id") if parametros.get(k)}
        if "story_fbid" not in valores:
            return None
        query = urlencode(valores)
    else:
        query = ""
    return p._replace(query=query, fragment="").geturl().rstrip("/")


def descubrir(consulta: str, max_urls: int=30) -> tuple[list[str],list[dict]]:
    """Mejor esfuerzo con DDG HTML; HTTP 202 queda registrado, no se fuerza."""
    consultas=[f'site:facebook.com {consulta}',f'site:facebook.com/posts {consulta}']
    urls=[];diagnostico=[]
    with httpx.Client(timeout=15,follow_redirects=True,headers={'User-Agent':'Mozilla/5.0 (compatible; DATOS/1.0)'}) as client:
        for q in consultas:
            try:
                resp=client.get('https://html.duckduckgo.com/html/',params={'q':q})
                if resp.status_code!=200:
                    diagnostico.append({'consulta':q,'estado':f'HTTP_{resp.status_code}'});continue
                soup=BeautifulSoup(resp.text,'html.parser'); encontrados=0
                for a in soup.select('.result__a'):
                    u=normalizar_url(a.get('href',''))
                    if u and u not in urls:
                        urls.append(u);encontrados+=1
                    if len(urls)>=max_urls:break
                diagnostico.append({'consulta':q,'estado':'OK','nuevas':encontrados})
            except Exception as exc:
                diagnostico.append({'consulta':q,'estado':'ERROR','detalle':str(exc)[:180]})
            if len(urls)>=max_urls:break
            time.sleep(1)
    return urls,diagnostico




def _preferir_lectura_dom(mejor: dict, actual: dict) -> dict:
    """
    Selecciona una lectura DOM completa, sin fusionar snapshots.

    Para videos y reels prioriza conservar una lectura que
    contiene evidencia candidata de visualizaciones.
    Para otras publicaciones mantiene el criterio anterior.
    """

    def calidad(lectura: dict) -> tuple[int, int, int, int]:
        contenedor = int(
            bool(lectura.get("publicacion_contenedor_detectado"))
        )

        candidatos = lectura.get("metricas_candidatas") or {}

        contadores = sum(
            isinstance(candidatos.get(campo), dict)
            and bool(candidatos[campo].get("valor_literal"))
            for campo in (
                "reacciones",
                "comentarios",
                "compartidos",
            )
        )

        vistas = int(
            isinstance(candidatos.get("visualizaciones"), dict)
            and bool(
                candidatos["visualizaciones"].get("valor_literal")
            )
        )

        comentarios = len(lectura.get("comentarios") or [])

        es_audiovisual = mejor.get("formato") in (
            "REEL",
            "VIDEO",
            "VIDEO_WATCH",
        )

        if es_audiovisual:
            return vistas, contenedor, contadores, comentarios

        return contenedor, contadores, vistas, comentarios

    return actual if calidad(actual) > calidad(mejor) else mejor


def leer_publicacion(page,url: str,scrolls: int=3,respuestas: int=3,ampliar: bool=False,max_pasos: int=35) -> dict:
    try:
        page.goto(url,wait_until='domcontentloaded',timeout=30000)
        page.wait_for_timeout(2500)
        if not es_facebook(page.url):return {'url':url,'estado':'REDIRECCION_NO_FACEBOOK','destino':page.url}
        datos = page.evaluate(DOM_JS)
        formato_solicitado = identificar_formato_publicacion(url)
        formato_actual = identificar_formato_publicacion(page.url)
        es_video = formato_actual in ("REEL", "VIDEO", "VIDEO_WATCH")
        # Una URL /reel/ puede redirigir a /pagina/videos/ID.
        # Mantener ambas identidades, sin atribuir números de otros videos.
        if es_video:

            reel = page.evaluate(DOM_REEL_JS)

            datos["formato"] = formato_actual
            datos["reel_id"] = reel["reel_id"]
            datos["controles_reel"] = reel["controles_detectados"]
            datos["ambiguedades_reel"] = reel["ambiguos"]
            # Diagnóstico documental independiente: nunca modifica los contadores.
            try:
                datos["documento_reel_candidato"] = page.evaluate(DOM_REEL_DOCUMENTO_JS)
            except Exception as exc:
                datos["documento_reel_candidato"] = {
                    "estado": "ERROR_LECTURA_DOCUMENTAL",
                    "error_tipo": type(exc).__name__,
                }

            if reel["publicacion_contenedor_detectado"]:
                datos["publicacion_contenedor_detectado"] = True
                datos.setdefault("metricas_candidatas", {}).update(
                    {k: v for k, v in reel["metricas_candidatas"].items() if v is not None}
                )


            # vistas = page.evaluate(DOM_REEL_VISTAS_JS)
            # datos["estado_visualizaciones"] = vistas["estado"]

            # if vistas["candidato"]:
            #     datos.setdefault("metricas_candidatas", {})[
            #         "visualizaciones"
            #     ] = vistas["candidato"]

        # B6.23.13.3 — Vistas de publicaciones audiovisuales.
        # Mantiene intacta la extracción validada del Reel.
        formato = identificar_formato_publicacion(page.url)

        if formato in ("REEL", "VIDEO_WATCH", "VIDEO"):
            datos["formato"] = formato

            vistas = page.evaluate(DOM_REEL_VISTAS_JS)
            datos["estado_visualizaciones"] = vistas["estado"]
            datos["candidatos_visualizaciones"] = vistas.get(
                "candidatos_detectados", []
            )

            if vistas["candidato"]:
                datos.setdefault(
                    "metricas_candidatas", {}
                )["visualizaciones"] = vistas["candidato"]

        mejor = datos
        for _ in range(0 if es_video else scrolls):
            page.mouse.wheel(0,700);page.wait_for_timeout(1000)
            actual=page.evaluate(DOM_JS)
            mejor = _preferir_lectura_dom(mejor, actual)
        for _ in range(0 if es_video else respuestas):
            if not page.evaluate(DOM_MORE):break
            try:
                page.locator('[data-datos-objetivo="1"]').first.click(timeout=2500)
                page.evaluate('document.querySelectorAll("[data-datos-objetivo]").forEach(e=>e.removeAttribute("data-datos-objetivo"))')
                page.wait_for_timeout(1000)
                actual=page.evaluate(DOM_JS)
                mejor = _preferir_lectura_dom(mejor, actual)
            except Exception:break
        # El formato pertenece a la URL final de la publicación.
        # Las lecturas posteriores del DOM pueden no incluirlo.
        formato_final = identificar_formato_publicacion(page.url)
        if formato_final:
            mejor["formato"] = formato_final        
        mejor["formato_solicitado"] = formato_solicitado
        mejor["url_final"] = page.url
        mejor["diagnostico_contadores"] = {
            "formato_solicitado": formato_solicitado,
            "formato_final": formato_final,
            "contenedor_detectado": bool(mejor.get("publicacion_contenedor_detectado")),
            "candidatos": list((mejor.get("metricas_candidatas") or {}).keys()),
            "ambiguedades": mejor.get("ambiguedades_reel", []),
        }
        mejor['url_solicitada']=url
        mejor['estado']='LECTURA_PARCIAL_DOM'
        mejor['comentarios_visibles']=len(mejor['comentarios'])
        mejor['comentarios_principales_visibles']=sum(not c['es_respuesta'] for c in mejor['comentarios'])
        mejor['respuestas_visibles']=sum(c['es_respuesta'] for c in mejor['comentarios'])
        mejor['metricas_verificadas']={}
        mejor['asociacion_padre_hijo']='NO_VERIFICADA'
        mejor['advertencias']=[
            'Los contadores del DOM son candidatos: requieren validación contra la publicación',
            'El primer contenedor de artículo no garantiza pertenencia; no usar comentarios en análisis hasta validar asociación',
            'Comentarios visibles no equivalen al total publicado',
            'No sumar comentarios anunciados y comentarios visibles: son magnitudes distintas',
            'Las reacciones a comentarios son interacciones de segundo nivel y no se suman a las reacciones principales'
        ]
        if ampliar and mejor['estado']=='LECTURA_PARCIAL_DOM':
            ampliar_conversacion(page,mejor,max_pasos)
        if re.search(r'inicia sesi[oó]n|log in|sign in',mejor.get('titulo',''),re.I):
            mejor['estado']='ACCESO_RESTRINGIDO_O_LOGIN'
        return mejor
    except Exception as exc:
        return {'url':url,'estado':'ERROR_LECTURA','detalle':str(exc).splitlines()[0][:240]}

def ejecutar(consulta: str, urls_semilla: list[str], max_urls: int, salida: Path, solo_semillas: bool=False, ampliar: bool=False, max_pasos: int=35) -> dict:
    urls=[];fuentes={}
    for url in urls_semilla:
        normal=normalizar_url(url)
        if normal and normal not in urls:
            urls.append(normal);fuentes[normal]='SEMILLA'
    diagnostico=[]
    if not solo_semillas:
        encontrados,diagnostico=descubrir(consulta,max_urls)
        for url in encontrados:
            if url not in urls:urls.append(url);fuentes[url]='BUSCADOR_WEB'
    urls=urls[:max_urls]
    resultados=[]
    if urls:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(locale='es-AR',viewport={'width':1360,'height':900})
            for n,url in enumerate(urls,1):
                page=context.new_page()
                try:
                    resultado=leer_publicacion(page,url,ampliar=ampliar,max_pasos=max_pasos)
                    resultado['fuente_descubrimiento']=fuentes[url]
                    resultados.append(resultado)
                    print(f'[{n}/{len(urls)}] {resultado["estado"]}: {url}')
                finally:page.close()
            context.close();browser.close()
    informe={'version':'B6.23.5-PRUEBA','consulta':consulta,'capturado_en':datetime.now(timezone.utc).isoformat(),'urls_candidatas':len(urls),'diagnostico_descubrimiento':diagnostico,'resultados':resultados,'resumen':{'lecturas_dom':sum(r['estado']=='LECTURA_PARCIAL_DOM' for r in resultados),'comentarios_visibles':sum(r.get('comentarios_visibles',0) for r in resultados),'errores_o_restricciones':sum(r['estado']!='LECTURA_PARCIAL_DOM' for r in resultados)}}
    salida.parent.mkdir(parents=True,exist_ok=True)
    salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding='utf-8')
    return informe


def main() -> None:
    parser=argparse.ArgumentParser(description='DATOS: prueba aislada de descubrimiento y DOM público de Facebook')
    parser.add_argument('consulta',help='Objeto de búsqueda')
    parser.add_argument('--url',action='append',default=[],help='URL pública conocida; repetir para varias')
    parser.add_argument('--max-urls',type=int,default=20)
    parser.add_argument('--solo-semillas',action='store_true',help='No consultar DuckDuckGo')
    parser.add_argument('--salida',default='storage/pruebas/b6235_facebook.json')
    parser.add_argument('--ampliar',action='store_true',help='Prueba optativa de expansión de conversación')
    parser.add_argument('--max-pasos',type=int,default=35)
    args=parser.parse_args()
    if not 1<=args.max_urls<=100:parser.error('--max-urls debe estar entre 1 y 100')
    if not 1<=args.max_pasos<=100:parser.error('--max-pasos debe estar entre 1 y 100')
    datos=ejecutar(args.consulta,args.url,args.max_urls,Path(args.salida),args.solo_semillas,args.ampliar,args.max_pasos)
    print(json.dumps({'resumen':datos['resumen'],'urls_candidatas':datos['urls_candidatas'],'diagnostico_descubrimiento':datos['diagnostico_descubrimiento'],'archivo':args.salida},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
