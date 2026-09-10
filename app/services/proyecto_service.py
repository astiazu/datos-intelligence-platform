from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.proyecto import Proyecto
from app.repositories.cliente_repository import ClienteRepository
from app.repositories.proyecto_repository import ProyectoRepository
from app.schemas.proyecto import ProyectoCreate, ProyectoUpdate


class ProyectoService:

    def __init__(self):
        self.repository = ProyectoRepository()
        self.cliente_repository = ClienteRepository()

    def listar(
        self,
        db: Session,
    ) -> list[Proyecto]:

        return self.repository.listar(db)

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Proyecto]:

        cliente = self.cliente_repository.obtener_por_id(
            db,
            cliente_id,
        )

        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )

        return self.repository.listar_por_cliente(
            db,
            cliente_id,
        )

    def obtener(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> Proyecto:

        proyecto = self.repository.obtener_por_id(
            db,
            proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        return proyecto

    def crear(
        self,
        db: Session,
        data: ProyectoCreate,
    ) -> Proyecto:

        cliente = self.cliente_repository.obtener_por_id(
            db,
            data.cliente_id,
        )

        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )

        existente = (
            self.repository.obtener_por_nombre_y_cliente(
                db,
                data.cliente_id,
                data.nombre.strip(),
            )
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya existe un proyecto con ese nombre "
                    "para este cliente"
                ),
            )

        proyecto = Proyecto(
            cliente_id=data.cliente_id,
            nombre=data.nombre.strip(),
            descripcion=data.descripcion,
        )

        return self.repository.crear(
            db,
            proyecto,
        )

    def actualizar(
        self,
        db: Session,
        proyecto_id: UUID,
        data: ProyectoUpdate,
    ) -> Proyecto:

        proyecto = self.obtener(
            db,
            proyecto_id,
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
                proyecto,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            proyecto,
        )