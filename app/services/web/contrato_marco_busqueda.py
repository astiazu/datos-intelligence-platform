"""Contrato explícito del Marco de Búsqueda Digital (EMM).

Entrada: ENTIDAD(ES) ; CONTEXTO(S) ; TERRITORIO(S).
Las comas separan elementos de cada dimensión. No se infieren relaciones.
"""
from __future__ import annotations


def interpretar_contrato_marco(texto: str) -> dict:
    original = str(texto or '').strip()
    partes = original.split(';')
    if len(partes) != 3:
        raise ValueError('El Marco requiere exactamente tres segmentos: entidades ; contextos ; territorios')
    nombres = ('entidades', 'contextos', 'territorios')
    dimensiones = {}
    for nombre, segmento in zip(nombres, partes):
        valores = [v.strip() for v in segmento.split(',')]
        if not all(valores):
            raise ValueError(f'La dimensión {nombre} contiene un elemento vacío')
        # Dedupe sin cambiar orden ni el texto original
        vistos = set()
        unicos = []
        for valor in valores:
            clave = valor.casefold()
            if clave not in vistos:
                vistos.add(clave)
                unicos.append(valor)
        dimensiones[nombre] = unicos
    return {
        'version': 'EMM-3D-1',
        'consulta_original': original,
        **dimensiones,
        'regla_contextos': 'ALTERNATIVOS_POR_ENTIDAD',
        'origen': 'INPUT_BUSQUEDA_DIGITAL',
    }
