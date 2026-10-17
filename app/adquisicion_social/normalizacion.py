# app\adquisicion_social\normalizacion.py

from __future__ import annotations

from datetime import date
from typing import Any


def normalizar_comentarios_facebook(
    captura: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Prepara comentarios para análisis contextual.
    No asigna sentimiento ni persiste información.
    """
    url = captura.get("url_origen")
    if not url:
        raise ValueError("Falta la URL de la publicación.")

    resultado = []

    for posicion, comentario in enumerate(
        captura.get("comentarios_visibles", []), start=1
    ):
        fecha = comentario.get("fecha")
        if fecha:
            date.fromisoformat(fecha)

        texto = comentario.get("texto")
        multimedia = comentario.get("multimedia") or []

        contenido_disponible = bool(texto or multimedia)

        resultado.append({
            "plataforma": "FACEBOOK",
            "url_publicacion": url,
            "posicion_captura": posicion,
            "tipo_intervencion": comentario.get(
                "tipo_intervencion", "COMENTARIO"
            ),
            "referencia_respuesta": comentario.get(
                "referencia_respuesta"
            ),
            "etiqueta_origen": comentario.get(
                "etiqueta_origen"
            ),            
            "autor": comentario.get("autor"),
            "fecha_comentario": fecha,
            "texto": texto,
            "multimedia": multimedia,
            "editado_visible": comentario.get(
                "editado_visible", False
            ),
            "id_estable": comentario.get("id_estable"),
            "contenido_disponible": contenido_disponible,
            "estado_analisis": (
                "PENDIENTE"
                if contenido_disponible
                else "CONTENIDO_INSUFICIENTE"
            ),
        })

    return resultado
