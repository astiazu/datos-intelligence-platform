# app\services\busqueda_contexto_service.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.plan_investigacion_contexto_repository import (
    PlanInvestigacionContextoRepository,
)

from app.services.buscador_contexto_provider import (
    DocumentoNoRecuperableError,
    DocumentoRecuperadoContexto,
    ResultadoBusquedaContexto,
)

from app.services.buscador_contexto_web import (
    BuscadorContextoWeb,
)
from app.services.consultas_contexto_service import (
    ConsultasContextoService,
)


class BusquedaContextoService:
    """
    Ejecuta la fase de descubrimiento documental de T0.

    Responsabilidades:
    - cargar Plan y Contexto;
    - construir consultas deterministas;
    - ejecutar búsquedas;
    - eliminar URLs duplicadas.

    No recupera documentos.
    No persiste evidencia.
    No utiliza IA.
    """

    RESULTADOS_POR_CONSULTA = 5

    def __init__(self) -> None:
        self.plan_repo = PlanInvestigacionContextoRepository()
        self.contexto_repo = ContextoInicialProyectoRepository()
        self.consultas_service = ConsultasContextoService()
        self.buscador = BuscadorContextoWeb()

    def buscar(
        self,
        db: Session,
        plan_id: UUID,
    ) -> list[ResultadoBusquedaContexto]:

        plan = self.plan_repo.obtener_por_id(
            db,
            plan_id,
        )

        if plan is None:
            raise ValueError(
                f"No existe el plan de investigación {plan_id}"
            )

        contexto = self.contexto_repo.obtener_por_id(
            db,
            plan.contexto_id,
        )

        if contexto is None:
            raise ValueError(
                f"No existe el contexto {plan.contexto_id}"
            )

        consultas = self.consultas_service.construir(
            contexto=contexto,
            plan=plan,
        )

        resultados: list[ResultadoBusquedaContexto] = []
        urls_vistas: set[str] = set()

        for consulta in consultas:
            encontrados = self.buscador.buscar(
                consulta=consulta,
                limite=self.RESULTADOS_POR_CONSULTA,
            )

            for resultado in encontrados:
                clave = str(resultado.url).strip().lower()

                if clave in urls_vistas:
                    continue

                urls_vistas.add(clave)
                resultados.append(resultado)

        return resultados

    def recuperar_documentos(
        self,
        resultados: list[ResultadoBusquedaContexto],
        limite: int = 10,
    ) -> list[DocumentoRecuperadoContexto]:
        """
        Recupera el contenido documental de URLs candidatas.

        Un documento individual inaccesible no interrumpe
        la investigación completa.

        No persiste evidencia.
        No interpreta contenido.
        No utiliza IA.
        """

        documentos: list[DocumentoRecuperadoContexto] = []

        for resultado in resultados[:limite]:
            try:
                documento = self.buscador.recuperar(
                    str(resultado.url)
                )
            except DocumentoNoRecuperableError:
                continue

            documento = documento.model_copy(
                update={
                    "consulta": resultado.consulta,
                    "eje": resultado.eje,
                    "pregunta": resultado.pregunta,
                }
            )

            documentos.append(documento)

        return documentos    