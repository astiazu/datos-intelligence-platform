# app\services\buscador_contexto_provider.py

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class BuscadorNoDisponibleError(RuntimeError):
    """
    Indica que un proveedor de búsqueda no puede operar
    temporalmente.

    Debe utilizarse únicamente ante problemas de disponibilidad:
    proveedor no configurado, cuota agotada, rate limit,
    indisponibilidad externa o errores equivalentes.

    No debe utilizarse para ocultar errores de programación,
    validación o incumplimientos del contrato.
    """

    pass

class DocumentoNoRecuperableError(RuntimeError):
    """
    Indica que una fuente candidata concreta no pudo ser
    recuperada.

    No implica que el proveedor de búsqueda completo
    esté indisponible.
    """

    pass

class ConsultaBusquedaContexto(BaseModel):
    """
    Consulta concreta construida por DATOS a partir del
    Plan de Investigación.

    Una consulta no constituye evidencia.
    """

    texto: str = Field(min_length=1)

    eje: str | None = None
    pregunta: str | None = None


class ResultadoBusquedaContexto(BaseModel):
    """
    Resultado candidato descubierto por el buscador.

    Todavía no constituye una FuenteContextoProyecto persistida
    ni implica que el contenido haya sido verificado.
    """

    url: HttpUrl

    titulo: str | None = None
    descripcion: str | None = None

    medio_o_emisor: str | None = None

    publicado_en: datetime | None = None

    consulta: str = Field(min_length=1)

    eje: str | None = None
    pregunta: str | None = None


class DocumentoRecuperadoContexto(BaseModel):
    """
    Documento efectivamente recuperado desde una URL candidata.

    `contenido` representa el material que posteriormente podrá
    recibir el Investigador para extracción y análisis.

    La recuperación no implica que las afirmaciones contenidas
    en el documento sean verdaderas.
    """

    url: HttpUrl

    titulo: str | None = None
    tipo_contenido: str | None = None

    contenido: str = Field(min_length=1)

    recuperado_en: datetime

    publicado_en: datetime | None = None

    medio_o_emisor: str | None = None
    autor: str | None = None
    consulta: str | None = None
    eje: str | None = None
    pregunta: str | None = None


class BuscadorContextoProvider(ABC):
    """
    Contrato común para proveedores de búsqueda y recuperación
    documental utilizados por el Investigador de Contexto.

    Su responsabilidad termina en descubrir candidatos y
    recuperar documentos.

    No interpreta evidencia, no produce hallazgos y no persiste
    información en el Contexto Inicial.
    """

    @property
    @abstractmethod
    def nombre(self) -> str:
        """
        Identificador estable del proveedor de búsqueda.
        """
        ...

    @abstractmethod
    def esta_configurado(self) -> bool:
        """
        Indica si existe la configuración mínima necesaria
        para intentar utilizar el proveedor.

        No garantiza disponibilidad en tiempo real.
        """
        ...

    @abstractmethod
    def buscar(
        self,
        consulta: ConsultaBusquedaContexto,
        limite: int = 10,
    ) -> list[ResultadoBusquedaContexto]:
        """
        Busca documentos candidatos para una consulta.

        Los resultados son referencias de descubrimiento.
        Todavía no constituyen evidencia recuperada.
        """
        ...

    @abstractmethod
    def recuperar(
        self,
        url: str,
    ) -> DocumentoRecuperadoContexto:
        """
        Recupera el contenido correspondiente a una URL.

        Sólo después de una recuperación satisfactoria el
        contenido podrá ingresar al circuito de análisis
        del Investigador.
        """
        ...