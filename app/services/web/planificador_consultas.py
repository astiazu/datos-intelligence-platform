"""Planificador EMM: descubrimiento, nunca decisión de admisión."""
from __future__ import annotations

from app.services.buscador_contexto_provider import ConsultaBusquedaContexto
from app.services.web.contrato_marco_busqueda import interpretar_contrato_marco


def planificar_consultas(texto: str, marco: dict | None = None) -> list[ConsultaBusquedaContexto]:
    marco = marco if marco is not None else interpretar_contrato_marco(texto)
    entidades = marco['entidades']
    contextos = marco['contextos']
    territorios = marco['territorios']
    consultas = []
    vistos = set()

    def agregar(busqueda: str, eje: str, pregunta: str) -> None:
        busqueda = ' '.join(busqueda.split())
        clave = busqueda.casefold()
        if clave and clave not in vistos:
            vistos.add(clave)
            consultas.append(ConsultaBusquedaContexto(texto=busqueda, eje=eje, pregunta=pregunta))

    # Ronda 1: cubrir todas las entidades antes de profundizar.
    for entidad in entidades:
        agregar(entidad, 'entidad', entidad)

    # Ronda 2: cubrir todas las relaciones, sin exigir contextos simultáneos.
    for entidad in entidades:
        for contexto in contextos:
            agregar(f'{entidad} {contexto}', 'contexto', contexto)

    # Ronda 3: precisar territorio sin sustituir la acreditación documental.
    # El producto completo se deja explícito y auditable para la continuidad;
    # la ejecución existente aplica su presupuesto de operaciones por lote.
    for entidad in entidades:
        for contexto in contextos:
            for territorio in territorios:
                agregar(f'{entidad} {contexto} {territorio}', 'territorio', contexto)

    # Ronda 4: vías sociales de descubrimiento por entidad.
    for entidad in entidades:
        for plataforma in ('instagram', 'facebook', 'youtube', 'x twitter'):
            agregar(f'{entidad} {plataforma}', 'social', entidad)

    print(f'[PLANIFICADOR EMM] entidades={len(entidades)} '
          f'contextos={len(contextos)} territorios={len(territorios)} '
          f'operaciones={len(consultas)}', flush=True)
    return consultas
