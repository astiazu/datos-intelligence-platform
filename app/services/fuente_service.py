# app/services/fuente_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.cliente_repository import ClienteRepository
from app.models.fuente import Fuente
from app.repositories.fuente_repository import FuenteRepository
from app.schemas.fuente import FuenteCreate, FuenteUpdate


class FuenteService:

    def __init__(self):
        self.repository = FuenteRepository()
        self.cliente_repository = ClienteRepository()

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Fuente]:

        return self.repository.listar_por_cliente(
            db,
            cliente_id,
        )

    def obtener(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> Fuente:

        fuente = self.repository.obtener_por_id(
            db,
            fuente_id,
        )

        if not fuente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente no encontrada",
            )

        return fuente

    def crear(
        self,
        db: Session,
        data: FuenteCreate,
    ) -> Fuente:
        cliente = self.cliente_repository.obtener_por_id(
            db,
            data.cliente_id,
        )

        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )
        existente = self.repository.obtener_por_nombre_y_cliente(
            db,
            data.cliente_id,
            data.nombre.strip(),
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una fuente con ese nombre para el cliente",
            )

        fuente = Fuente(
            cliente_id=data.cliente_id,
            nombre=data.nombre.strip(),
            descripcion=data.descripcion,
            tipo=data.tipo,
            canal=data.canal,
            configuracion=data.configuracion,
        )

        return self.repository.crear(
            db,
            fuente,
        )

    def actualizar(
        self,
        db: Session,
        fuente_id: UUID,
        data: FuenteUpdate,
    ) -> Fuente:

        fuente = self.obtener(
            db,
            fuente_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if "nombre" in cambios:
            cambios["nombre"] = cambios[
                "nombre"
            ].strip()

        for campo, valor in cambios.items():
            setattr(
                fuente,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            fuente,
        )