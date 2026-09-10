from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.cliente import Cliente
from app.repositories.cliente_repository import ClienteRepository
from app.schemas.cliente import ClienteCreate, ClienteUpdate


class ClienteService:

    def __init__(self):
        self.repository = ClienteRepository()

    def listar(
        self,
        db: Session,
    ) -> list[Cliente]:

        return self.repository.listar(db)

    def obtener(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> Cliente:

        cliente = self.repository.obtener_por_id(
            db,
            cliente_id,
        )

        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )

        return cliente

    def crear(
        self,
        db: Session,
        data: ClienteCreate,
    ) -> Cliente:

        existente = self.repository.obtener_por_nombre(
            db,
            data.nombre,
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un cliente con ese nombre",
            )

        cliente = Cliente(
            nombre=data.nombre.strip(),
            descripcion=data.descripcion,
        )

        return self.repository.crear(
            db,
            cliente,
        )

    def actualizar(
        self,
        db: Session,
        cliente_id: UUID,
        data: ClienteUpdate,
    ) -> Cliente:

        cliente = self.obtener(
            db,
            cliente_id,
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
                cliente,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            cliente,
        )