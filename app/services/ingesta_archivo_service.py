# app/services/ingesta_archivo_service.py

import hashlib
import shutil
from datetime import datetime
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models.enums import (
    EstadoExtraccionArchivo,
    EstadoIngesta,
    CompletitudFuente,
    MetodoIngesta,
)
from app.schemas.ingesta import (
    IngestaCreate,
    IngestaUpdate,
)
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService
from app.services.ingesta_service import IngestaService
from app.services.importador_fuente_service import (
    ImportadorFuenteService,
    ResultadoImportacionFuente,
)
from app.services.parsers.fuente_parser import FuenteParser


class IngestaArchivoService:

    def __init__(self):
        self.ingesta_service = IngestaService()
        self.contexto_service = ContextoFuenteService()
        self.fuente_service = FuenteService()
        self.parser = FuenteParser()
        self.importador = ImportadorFuenteService()

    def procesar_pdf(
        self,
        db: Session,
        contexto_id: UUID,
        archivo: UploadFile,
        fecha_captura: datetime,
    ) -> ResultadoImportacionFuente:

        # -------------------------------------------------
        # 1. Validar Contexto y Fuente
        # -------------------------------------------------

        contexto = self.contexto_service.obtener(
            db,
            contexto_id,
        )

        fuente = self.fuente_service.obtener(
            db,
            contexto.fuente_id,
        )
        parser_nombre, parser_version = (
            self.parser.obtener_identidad_parser_pdf(
                fuente.canal
            )
        )
        # -------------------------------------------------
        # 2. Validar archivo recibido
        # -------------------------------------------------

        nombre_original = archivo.filename

        if not nombre_original:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo no tiene nombre",
            )

        extension = Path(nombre_original).suffix.lower()

        if extension != ".pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Por ahora solamente se admite formato PDF",
            )

        # -------------------------------------------------
        # 3. Guardar temporalmente y calcular SHA-256
        # -------------------------------------------------

        temp_dir = Path("storage") / "temp"
        temp_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        temp_path = (
            temp_dir
            / f"{contexto_id}_{nombre_original}"
        )

        sha256 = hashlib.sha256()
        ingesta = None

        try:
            with temp_path.open("wb") as destino:

                while True:
                    bloque = archivo.file.read(
                        1024 * 1024
                    )

                    if not bloque:
                        break

                    sha256.update(bloque)
                    destino.write(bloque)

            archivo_hash = sha256.hexdigest()

            # -------------------------------------------------
            # 4. Crear Ingesta PENDIENTE
            #
            # El Service controla además:
            # contexto_id + archivo_hash
            # -------------------------------------------------

            ingesta = self.ingesta_service.crear(
                db,
                IngestaCreate(
                    contexto_id=contexto_id,
                    metodo=MetodoIngesta.PDF_MANUAL,
                    fecha_captura=fecha_captura,
                    archivo_nombre=nombre_original,
                    archivo_hash=archivo_hash,
                    archivo_referencia=None,
                    parser=parser_nombre,
                    parser_version=parser_version,
                    estado=EstadoIngesta.PENDIENTE,
                    extraccion_archivo=(
                        EstadoExtraccionArchivo.PENDIENTE
                    ),
                    completitud_fuente=(
                        CompletitudFuente.NO_VERIFICADA
                    ),
                    cantidad_registros=0,
                    metadata_ingesta={
                        "extension": extension,
                    },
                ),
            )

            # -------------------------------------------------
            # 5. Guardar original en ubicación definitiva
            # -------------------------------------------------

            destino_dir = (
                Path("storage")
                / "escucha"
                / str(fuente.cliente_id)
                / str(contexto_id)
                / str(ingesta.id)
            )

            destino_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            destino_path = (
                destino_dir / "original.pdf"
            )

            shutil.move(
                str(temp_path),
                str(destino_path),
            )

            # -------------------------------------------------
            # 6. Ingesta → PROCESANDO
            # -------------------------------------------------

            self.ingesta_service.actualizar(
                db,
                ingesta.id,
                IngestaUpdate(
                    estado=EstadoIngesta.PROCESANDO,
                    archivo_referencia=str(destino_path),
                ),
            )

            # -------------------------------------------------
            # 7. Parsear archivo
            # -------------------------------------------------

            resultado_parseo = self.parser.parsear(
                archivo=destino_path,
                canal=fuente.canal,
                metodo=MetodoIngesta.PDF_MANUAL,
            )

            # -------------------------------------------------
            # 8. Si el parser informa errores
            # -------------------------------------------------

            if resultado_parseo.errores:

                self.ingesta_service.actualizar(
                    db,
                    ingesta.id,
                    IngestaUpdate(
                        estado=EstadoIngesta.FALLIDA,
                        extraccion_archivo=(
                            EstadoExtraccionArchivo.FALLIDA
                        ),
                        cantidad_registros=0,
                        metadata_ingesta={
                            "extension": extension,
                            "errores": resultado_parseo.errores,
                            "advertencias": (
                                resultado_parseo.advertencias
                            ),
                            "parser_metadata": (
                                resultado_parseo.metadata
                            ),
                        },
                    ),
                )

                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "mensaje": "No fue posible procesar el PDF",
                        "ingesta_id": str(ingesta.id),
                        "errores": resultado_parseo.errores,
                    },
                )

            # -------------------------------------------------
            # 9. Importar actores + contenidos
            # -------------------------------------------------

            resultado_importacion = (
                self.importador.ejecutar_importacion(
                    db=db,
                    ingesta_id=ingesta.id,
                    resultado_parseo=resultado_parseo,
                )
            )

            # -------------------------------------------------
            # 10. Estado final
            # -------------------------------------------------

            estado_final = EstadoIngesta.COMPLETADA

            if (
                resultado_parseo.advertencias
                or resultado_importacion.advertencias
            ):
                estado_final = (
                    EstadoIngesta.COMPLETADA_CON_ADVERTENCIAS
                )

            self.ingesta_service.actualizar(
                db,
                ingesta.id,
                IngestaUpdate(
                    estado=estado_final,
                    extraccion_archivo=(
                        EstadoExtraccionArchivo.COMPLETA
                    ),
                    completitud_fuente=(
                        CompletitudFuente.NO_VERIFICADA
                    ),
                    cantidad_registros=(
                        resultado_importacion.registros_recibidos
                    ),
                    metadata_ingesta={
                        "extension": extension,
                        "paginas": (
                            resultado_parseo.cantidad_paginas
                        ),
                        "registros_normalizados": (
                            resultado_parseo.cantidad_registros
                        ),
                        "advertencias_parser": (
                            resultado_parseo.advertencias
                        ),
                        "advertencias_importacion": (
                            resultado_importacion.advertencias
                        ),
                        "parser_metadata": (
                            resultado_parseo.metadata
                        ),
                    },
                ),
            )

            return resultado_importacion

        # -------------------------------------------------
        # 11. Error inesperado
        # -------------------------------------------------

        except HTTPException:
            raise

        except Exception as exc:

            db.rollback()

            # -------------------------------------------------
            # Si la Ingesta ya fue creada, dejamos constancia
            # persistente de que el procesamiento falló.
            # -------------------------------------------------

            if ingesta is not None:

                try:
                    self.ingesta_service.actualizar(
                        db,
                        ingesta.id,
                        IngestaUpdate(
                            estado=EstadoIngesta.FALLIDA,
                            extraccion_archivo=(
                                EstadoExtraccionArchivo.FALLIDA
                            ),
                            metadata_ingesta={
                                "extension": extension,
                                "error_procesamiento": str(exc),
                            },
                        ),
                    )

                except Exception:
                    db.rollback()

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error durante la ingesta del archivo: {exc}",
            )
        
        finally:

            # Si el temporal todavía existe, lo eliminamos.
            if temp_path.exists():
                temp_path.unlink()