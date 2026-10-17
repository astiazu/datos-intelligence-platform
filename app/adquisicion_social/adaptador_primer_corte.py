"""P4.8.8: puente de una captura social hacia el motor semántico DATOS.

No persiste, no clasifica sentimiento y no inventa ingestas.
El campo ingesta_id del contrato 1.0 se utiliza exclusivamente como alias
TÉCNICO en memoria del identificador real de ejecución del Observatorio.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any
from uuid import UUID, uuid5, NAMESPACE_URL

from app.schemas.entrada_semantica import (
    ContenidoSemantico, ContextoAnalisisSemantico, EntradaSemantica,
)
from app.adquisicion_social.contrato_evidencias import ResultadoAdquisicion


def preparar_primer_corte(
    captura: dict[str, Any],
    comentarios: list[dict[str, Any]],
    *,
    ejecucion_id: UUID,
    observacion_id: UUID,
    identidad: str,
    marco_congelado: str,
    fecha_captura: datetime,
) -> tuple[EntradaSemantica, dict[str, Any]]:
    """Devuelve entrada semántica y cobertura; nunca modifica la captura."""
    if not identidad.strip() or not marco_congelado.strip():
        raise ValueError('Se requieren identidad y Marco congelado reales.')
    if fecha_captura.tzinfo is None:
        raise ValueError('fecha_captura debe incluir zona horaria.')
    url = captura.get('url_origen')
    if not url:
        raise ValueError('La captura no contiene url_origen.')
    contenidos: list[ContenidoSemantico] = []
    excluidos: list[dict[str, Any]] = []
    referencias: dict[str, dict[str, Any]] = {}
    publicacion_id = uuid5(NAMESPACE_URL, f'FACEBOOK|{url}')

    for comentario in comentarios:
        posicion = comentario.get('posicion_captura')
        autor = comentario.get('autor')
        fecha = comentario.get('fecha_comentario')
        texto = (comentario.get('texto') or '').strip()
        multimedia = comentario.get('multimedia') or []
        # Los GIF/imágenes sin transcripción no son afirmaciones textuales.
        # Los emojis explícitos sí pueden conservarse como señales, sin clasificarlos.
        emojis = [str(m.get('descripcion') or '').strip()
                  for m in multimedia if m.get('tipo') == 'EMOJI'
                  and str(m.get('descripcion') or '').strip()]
        expresion = '\n'.join(part for part in [texto, ' '.join(emojis)] if part)
        if not expresion:
            excluidos.append({'posicion': posicion, 'motivo': 'SIN_TEXTO_INTERPRETABLE',
                              'multimedia': multimedia})
            continue
        clave = comentario.get('id_estable') or f'{url}|{posicion}|{autor}|{fecha}'
        contenido_id = uuid5(NAMESPACE_URL, f'FACEBOOK_COMENTARIO|{clave}')
        fecha_origen = (datetime.combine(date.fromisoformat(fecha), time.min,
                                         tzinfo=timezone.utc) if fecha else None)
        contenidos.append(ContenidoSemantico(
            contenido_id=contenido_id,
            contenido_padre_id=publicacion_id,
            tipo='COMENTARIO_RED_SOCIAL',
            texto=expresion,
            fecha_origen=fecha_origen,
            confianza_extraccion='PARCIAL_NO_VERIFICADA',
        ))
        referencias[str(contenido_id)] = {
            'autor_publico': autor,
            'fecha_comentario': fecha,
            'posicion_captura': posicion,
            'editado_visible': comentario.get('editado_visible', False),
            'multimedia': multimedia,
            'tipo_intervencion': comentario.get(
                'tipo_intervencion', 'COMENTARIO'
            ),
            'referencia_respuesta': comentario.get(
                'referencia_respuesta'
            ),
            'etiqueta_origen': comentario.get(
                'etiqueta_origen'
            ),
        }

    if not contenidos:
        raise ValueError('No hay comentarios con texto interpretable.')
    entrada = EntradaSemantica(
        # Alias de compatibilidad del contrato 1.0, NO es una ingesta persistida.
        ingesta_id=ejecucion_id,
        fecha_captura=fecha_captura,
        contexto=ContextoAnalisisSemantico(
            contexto_id=observacion_id,
            titulo=f'Observatorio Digital: {identidad}',
            descripcion='Primer corte de evidencia social, cobertura parcial.',
            tipo_contexto='OBSERVATORIO_DIGITAL',
            contenido_original=(
                captura.get('contenido_publicacion', {}).get('texto')
            ),
            marco_analisis=marco_congelado,
            metadata={
                'modo_analisis': 'OBSERVATORIO_DIGITAL',
                'identidad_observada': identidad,
                'plataforma': 'FACEBOOK',
                'url_publicacion': url,
                'ejecucion_observatorio_id': str(ejecucion_id),
                'cobertura': captura.get('cobertura', 'NO_VERIFICADA'),
                'estructura_conversacional': {
                    contenido_id: {
                        'tipo_intervencion': referencia.get(
                            'tipo_intervencion', 'COMENTARIO'
                        ),
                        'referencia_respuesta': referencia.get(
                            'referencia_respuesta'
                        ),
                    }
                    for contenido_id, referencia in referencias.items()
                },                
            },
        ),
        contenidos=contenidos,
    )
    cobertura = {
        'comentarios_recuperados': len(comentarios),
        'comentarios_enviados_al_motor': len(contenidos),
        'comentarios_no_interpretables': len(excluidos),
        'excluidos': excluidos,
        'referencias_por_contenido_id': referencias,
        'advertencia': 'Cobertura parcial. Sin extrapolación a población ni seguidores.',
    }
    return entrada, cobertura

def preparar_corte_multifuente(
    adquisicion: ResultadoAdquisicion,
    *,
    ejecucion_id: UUID,
    observacion_id: UUID,
    identidad: str,
    marco_congelado: str,
    fecha_captura: datetime,
) -> tuple[EntradaSemantica, dict[str, Any]]:
    """Prepara evidencias normalizadas para el motor semántico común."""

    if not identidad.strip() or not marco_congelado.strip():
        raise ValueError("Se requieren identidad y Marco congelado reales.")

    if fecha_captura.tzinfo is None:
        raise ValueError("fecha_captura debe incluir zona horaria.")

    if not adquisicion.url_origen:
        raise ValueError("La adquisición no contiene URL de origen.")

    plataforma = adquisicion.plataforma.strip().upper()
    if not plataforma:
        raise ValueError("La adquisición no identifica la plataforma.")

    publicacion_id = uuid5(
        NAMESPACE_URL,
        f"{plataforma}|{adquisicion.url_origen}",
    )

    contenidos: list[ContenidoSemantico] = []
    excluidos: list[dict[str, Any]] = []
    referencias: dict[str, dict[str, Any]] = {}

    for posicion, evidencia in enumerate(adquisicion.evidencias, start=1):
        if evidencia.formato != "COMENTARIO":
            excluidos.append({
                "posicion": posicion,
                "motivo": "FORMATO_NO_PREPARADO",
                "formato": evidencia.formato,
            })
            continue

        texto = (evidencia.contenido or "").strip()
        multimedia = evidencia.multimedia or []

        emojis = [
            str(m.get("descripcion") or "").strip()
            for m in multimedia
            if m.get("tipo") == "EMOJI"
            and str(m.get("descripcion") or "").strip()
        ]

        expresion = "\n".join(
            parte for parte in [texto, " ".join(emojis)] if parte
        )

        if not expresion:
            excluidos.append({
                "posicion": posicion,
                "motivo": "SIN_TEXTO_INTERPRETABLE",
                "multimedia": multimedia,
            })
            continue

        clave = (
            evidencia.identificador_origen
            or (
                f"{adquisicion.url_origen}|{posicion}|"
                f"{evidencia.autor}|{evidencia.fecha}"
            )
        )

        contenido_id = uuid5(
            NAMESPACE_URL,
            f"{plataforma}_COMENTARIO|{clave}",
        )

        fecha_origen = None
        instante_original = evidencia.atributos.get("fecha_hora_original")

        if isinstance(instante_original, str):
            try:
                fecha_origen = datetime.fromisoformat(
                    instante_original.replace("Z", "+00:00")
                )
                if fecha_origen.tzinfo is None:
                    fecha_origen = None
            except ValueError:
                fecha_origen = None

        if fecha_origen is None and evidencia.fecha:
            fecha_origen = datetime.combine(
                date.fromisoformat(evidencia.fecha),
                time.min,
                tzinfo=timezone.utc,
            )

        contenidos.append(
            ContenidoSemantico(
                contenido_id=contenido_id,
                contenido_padre_id=publicacion_id,
                tipo="COMENTARIO_RED_SOCIAL",
                texto=expresion,
                fecha_origen=fecha_origen,
                confianza_extraccion=adquisicion.cobertura,
            )
        )

        referencias[str(contenido_id)] = {
            "plataforma": plataforma,
            "autor_publico": evidencia.autor,
            "fecha_comentario": evidencia.fecha,
            "posicion_captura": posicion,
            "identificador_origen": evidencia.identificador_origen,
            "multimedia": multimedia,
            "atributos": evidencia.atributos,
        }

    if not contenidos:
        raise ValueError("No hay comentarios con texto interpretable.")

    entrada = EntradaSemantica(
        # Alias técnico de compatibilidad; no representa una ingesta persistida.
        ingesta_id=ejecucion_id,
        fecha_captura=fecha_captura,
        contexto=ContextoAnalisisSemantico(
            contexto_id=observacion_id,
            titulo=f"Observatorio Digital: {identidad}",
            descripcion="Evidencia social adquirida con cobertura parcial.",
            tipo_contexto="OBSERVATORIO_DIGITAL",
            marco_analisis=marco_congelado,
            metadata={
                "modo_analisis": "OBSERVATORIO_DIGITAL",
                "identidad_observada": identidad,
                "plataforma": plataforma,
                "url_publicacion": adquisicion.url_origen,
                "ejecucion_observatorio_id": str(ejecucion_id),
                "cobertura": adquisicion.cobertura,
            },
        ),
        contenidos=contenidos,
    )

    cobertura = {
        "plataforma": plataforma,
        "comentarios_recuperados": len(adquisicion.evidencias),
        "comentarios_enviados_al_motor": len(contenidos),
        "comentarios_no_interpretables": len(excluidos),
        "excluidos": excluidos,
        "referencias_por_contenido_id": referencias,
        "advertencias": [
            *adquisicion.advertencias,
            "Cobertura parcial. Sin extrapolación a población ni seguidores.",
        ],
    }

    return entrada, cobertura