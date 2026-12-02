
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def recuperar_instagram_dom(url: str) -> dict:
    parsed = urlsplit(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"instagram.com", "www.instagram.com"}
    ):
        raise ValueError("URL de Instagram no válida")

    coincidencia = re.fullmatch(
        r"/(p|reel)/([A-Za-z0-9_-]+)/?",
        parsed.path,
    )

    if not coincidencia:
        raise ValueError("URL de publicación no válida")

    tipo, codigo = coincidencia.groups()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            context = browser.new_context(
                locale="es-AR",
                viewport={"width": 1360, "height": 900},
            )

            try:
                page = context.new_page()

                respuesta = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=30000,
                )

                page.wait_for_timeout(3000)

                if not respuesta or respuesta.status != 200:
                    raise RuntimeError("Instagram no devolvió HTTP 200")

                final = urlsplit(page.url)

                if (
                    final.hostname not in {"instagram.com", "www.instagram.com"}
                    or not re.fullmatch(
                        rf"/(?:p|reel)/{re.escape(codigo)}/?",
                        final.path,
                    )
                ):
                    raise RuntimeError(
                        "La URL final no corresponde a la publicación"
                    )

                texto_visible = page.locator("body").inner_text()

                comentarios_dom = page.locator(
                    'a[href*="/c/"]'
                ).evaluate_all("""
                enlaces => enlaces.map(a => {
                    const bloque = a.parentElement
                        ?.parentElement
                        ?.parentElement;

                    if (!bloque) return null;

                    const href = a.getAttribute("href") || "";

                    const perfiles = Array.from(
                        bloque.querySelectorAll('a[href^="/"]')
                    ).filter(x => {
                        const ruta = x.getAttribute("href") || "";
                        return /^\\/[A-Za-z0-9._]+\\/$/.test(ruta);
                    });

                    const perfil = perfiles[0] || null;
                    const autor = perfil
                        ? (perfil.innerText || "").trim()
                        : null;

                    const fecha = a.querySelector(
                        "time[datetime]"
                    )?.getAttribute("datetime") || null;

                    const candidatos = Array.from(
                        bloque.querySelectorAll("span")
                    ).filter(span => {
                        return !span.querySelector("span");
                    }).map(span => (
                        span.innerText || ""
                    ).trim()).filter(Boolean);

                    const textos = candidatos.filter(t => (
                        t !== autor &&
                        t.length > 2 &&
                        !/^\\d+\\s*[dhms]$/.test(t)
                    ));

                    const texto = textos.length
                        ? textos.reduce(
                            (a, b) => b.length > a.length ? b : a,
                            ""
                        )
                        : null;

                    return {href, autor, fecha, texto};
                }).filter(Boolean)
                """)

                comentarios = []
                identificadores = set()

                for item in comentarios_dom:
                    href = item.get("href") or ""

                    match = re.fullmatch(
                        rf"/(?:p|reel)/{re.escape(codigo)}/c/(\d+)/",
                        href,
                    )

                    if not match:
                        continue

                    identificador = match.group(1)

                    if identificador in identificadores:
                        continue

                    autor = item.get("autor")
                    texto = item.get("texto")

                    if not autor or not texto:
                        continue

                    identificadores.add(identificador)

                    comentarios.append({
                        "identificador": identificador,
                        "autor": autor,
                        "texto": texto,
                        "fecha_hora_original": item.get("fecha"),
                        "url": (
                            f"https://www.instagram.com/"
                            f"{tipo}/{codigo}/c/{identificador}/"
                        ),
                        "procedencia": "INSTAGRAM_DOM_PUBLICO",
                    })

                return {
                    "plataforma": "INSTAGRAM",
                    "url_origen": url,
                    "url_final": page.url,
                    "identificador_publicacion": codigo,
                    "tipo_publicacion": tipo.upper(),
                    "texto_visible": texto_visible,
                    "comentarios": comentarios,
                    "comentarios_recuperados": len(comentarios),
                    "comentarios_totales": None,
                    "recuperado_en": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "cobertura": "PARCIAL_DOM_PUBLICO",
                    "procedencia": "PLAYWRIGHT_INSTAGRAM",
                }

            finally:
                context.close()

        finally:
            browser.close()
