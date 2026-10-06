# app\services\evidencia_contexto_web_service.py

from __future__ import annotations

import hashlib
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models.enums import (
    CanalFuente,
    CompletitudFuente,
    ConfianzaExtraccion,
    EstadoExtraccionArchivo,
    EstadoIngesta,
    MetodoIngesta,
    TipoContenidoFuente,
    TipoContextoFuente,
    TipoFuente,
)
from app.models.proyecto import Proyecto
from app.repositories.contexto_fuente_repository import (
    ContextoFuenteRepository,
)
from app.repositories.fuente_repository import FuenteRepository
from app.repositories.ingesta_repository import IngestaRepository
from app.schemas.contenido import ContenidoCreate
from app.schemas.contexto_fuente import ContextoFuenteCreate
from app.schemas.fuente import FuenteCreate
from app.schemas.ingesta import IngestaCreate
from app.services.buscador_contexto_provider import (
    DocumentoRecuperadoContexto,
)
from app.services.contenido_service import ContenidoService
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService
from app.services.ingesta_service import IngestaService


class EvidenciaContextoWebService:
    """
    Persiste documentos web recuperados dentro del motor
    canónico de evidencia:

    Fuente -> ContextoFuente -> Ingesta -> Contenido

    No interpreta.
    No genera hallazgos.
    No utiliza IA.
    """

    PARSER = "buscador_contexto_web"
    PARSER_VERSION = "1.0"

    def __init__(self):
        self.fuente_repository = FuenteRepository()
        self.contexto_repository = ContextoFuenteRepository()
        self.ingesta_repository = IngestaRepository()

        self.fuente_service = FuenteService()
        self.contexto_service = ContextoFuenteService()
        self.ingesta_service = IngestaService()
        self.contenido_service = ContenidoService()

    def persistir_documento(
        self,
        db,
        proyecto,
        documento,
        contexto_inicial_id=None,
        plan_id=None,
        consulta=None,
    ):
        texto = documento.contenido.strip()

        if not texto:
            return None

        url = str(documento.url)
        nombre_fuente = self._nombre_fuente(
            url=url,
            medio_o_emisor=documento.medio_o_emisor,
        )

        # -------------------------------------------------
        # 1. FUENTE
        # -------------------------------------------------
        fuente = self.fuente_repository.obtener_por_nombre_y_cliente(
            db,
            proyecto.cliente_id,
            nombre_fuente,
        )

        if not fuente:
            fuente = self.fuente_service.crear(
                db,
                FuenteCreate(
                    cliente_id=proyecto.cliente_id,
                    nombre=nombre_fuente,
                    descripcion="Fuente web pública",
                    tipo=TipoFuente.WEB,
                    canal=CanalFuente.WEB,
                    configuracion={
                        "dominio": self._dominio(url),
                    },
                ),
            )

        # -------------------------------------------------
        # 2. CONTEXTO FUENTE = URL/PÁGINA
        # -------------------------------------------------
        contexto = self.contexto_repository.obtener_por_url(
            db,
            fuente.id,
            url,
        )

        if not contexto:
            contexto = self.contexto_service.crear(
                db,
                ContextoFuenteCreate(
                    fuente_id=fuente.id,
                    tipo=TipoContextoFuente.PUBLICACION,
                    titulo=(
                        documento.titulo[:300]
                        if documento.titulo
                        else None
                    ),
                    descripcion=None,
                    contenido_original=None,
                    url_origen=url,
                    id_externo=None,
                    fecha_origen=documento.publicado_en,
                    metadata_original={
                        "medio_o_emisor": documento.medio_o_emisor,
                        "autor": documento.autor,
                    },
                ),
            )

        # -------------------------------------------------
        # 3. INGESTA = SNAPSHOT FÍSICO
        # -------------------------------------------------
        archivo_hash = self._hash_texto(texto)

        ingesta = self.ingesta_repository.obtener_por_hash(
            db,
            contexto.id,
            archivo_hash,
        )

        if ingesta:
            return {
                "fuente": fuente,
                "contexto": contexto,
                "ingesta": ingesta,
                "contenido": None,
                "creado": False,
            }

        ingesta = self.ingesta_service.crear(
            db,
            IngestaCreate(
                contexto_id=contexto.id,
                metodo=MetodoIngesta.INTERNA,
                fecha_captura=documento.recuperado_en,
                archivo_nombre=None,
                archivo_hash=archivo_hash,
                archivo_referencia=None,
                parser=self.PARSER,
                parser_version=self.PARSER_VERSION,
                estado=EstadoIngesta.COMPLETADA,
                extraccion_archivo=EstadoExtraccionArchivo.NO_APLICA,
                completitud_fuente=CompletitudFuente.NO_VERIFICADA,
                cantidad_registros=1,
                metadata_ingesta={
                    "url": url,
                    "consulta": consulta or documento.consulta,
                    "eje": documento.eje,
                    "pregunta": documento.pregunta,
                    "origen": "contexto_inicial_proyecto",
                    "proyecto_id": str(proyecto.id),
                    "contexto_inicial_id": (
                        str(contexto_inicial_id)
                        if contexto_inicial_id
                        else None
                    ),
                    "plan_id": (
                        str(plan_id)
                        if plan_id
                        else None
                    ),
                },
            ),
        )

        # -------------------------------------------------
        # 4. CONTENIDO = TEXTO ORIGINAL EXTRAÍDO
        # -------------------------------------------------
        contenido = self.contenido_service.crear(
            db,
            ContenidoCreate(
                ingesta_id=ingesta.id,
                contexto_id=contexto.id,
                actor_fuente_id=None,
                contenido_padre_id=None,
                id_externo=None,
                tipo=TipoContenidoFuente.PUBLICACION,
                autor_visible_original=documento.autor,
                responde_a_visible=None,
                texto_original=texto,
                fecha_origen=documento.publicado_en,
                fecha_visible_original=None,
                interacciones=None,
                editado=False,
                truncado=False,
                confianza_extraccion=ConfianzaExtraccion.NO_DETERMINADA,
                metadata_original={
                    "url": url,
                    "titulo": documento.titulo,
                    "medio_o_emisor": documento.medio_o_emisor,
                },
            ),
        )

        return {
            "fuente": fuente,
            "contexto": contexto,
            "ingesta": ingesta,
            "contenido": contenido,
            "creado": True,
        }

    @staticmethod
    def _hash_texto(texto: str) -> str:
        normalizado = "\n".join(
            linea.strip()
            for linea in texto.splitlines()
            if linea.strip()
        )

        return hashlib.sha256(
            normalizado.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _dominio(url: str) -> str:
        return (
            urlparse(url)
            .netloc
            .lower()
            .removeprefix("www.")
        )

    def _nombre_fuente(
        self,
        url: str,
        medio_o_emisor: str | None,
    ) -> str:
        if medio_o_emisor and medio_o_emisor.strip():
            return medio_o_emisor.strip()[:200]

        return self._dominio(url)[:200]