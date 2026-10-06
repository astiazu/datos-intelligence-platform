from uuid import UUID

from sqlalchemy.orm import Session

from app.models.escucha import Escucha
from app.repositories.cliente_repository import ClienteRepository
from app.repositories.escucha_repository import EscuchaRepository
from app.repositories.proyecto_repository import ProyectoRepository
from app.schemas.escucha import EscuchaCreate, EscuchaUpdate


class EscuchaService:

    def __init__(self):
        self.repository = EscuchaRepository()
        self.cliente_repository = ClienteRepository()
        self.proyecto_repository = ProyectoRepository()

    # ============================================
    # VALIDACIONES
    # ============================================

    def _validar_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ):
        cliente = self.cliente_repository.obtener_por_id(
            db,
            cliente_id,
        )

        if cliente is None:
            raise ValueError("Cliente no encontrado")

        return cliente

    def _validar_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ):
        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            proyecto_id,
        )

        if proyecto is None:
            raise ValueError("Proyecto no encontrado")

        return proyecto

    def _validar_proyecto_del_cliente(
        self,
        db: Session,
        cliente_id: UUID,
        proyecto_id: UUID,
    ):
        proyecto = self._validar_proyecto(
            db,
            proyecto_id,
        )

        if proyecto.cliente_id != cliente_id:
            raise ValueError(
                "El proyecto no pertenece al cliente de la escucha"
            )

        return proyecto

    def _validar_nombre_duplicado(
        self,
        db: Session,
        cliente_id: UUID,
        nombre: str,
        escucha_id: UUID | None = None,
    ) -> None:

        existente = self.repository.obtener_por_nombre(
            db,
            cliente_id,
            nombre,
        )

        if (
            existente is not None
            and existente.id != escucha_id
        ):
            raise ValueError(
                "Ya existe una escucha con ese nombre para el cliente"
            )

    # ============================================
    # LISTADOS
    # ============================================

    def listar(
        self,
        db: Session,
    ) -> list[Escucha]:
        return self.repository.listar(db)

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Escucha]:

        self._validar_cliente(
            db,
            cliente_id,
        )

        return self.repository.listar_por_cliente(
            db,
            cliente_id,
        )

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[Escucha]:

        self._validar_proyecto(
            db,
            proyecto_id,
        )

        return self.repository.listar_por_proyecto(
            db,
            proyecto_id,
        )

    # ============================================
    # OBTENER
    # ============================================

    def obtener(
        self,
        db: Session,
        escucha_id: UUID,
    ) -> Escucha:

        escucha = self.repository.obtener_por_id(
            db,
            escucha_id,
        )

        if escucha is None:
            raise ValueError("Escucha no encontrada")

        return escucha

    # ============================================
    # CREAR
    # ============================================

    def crear(
        self,
        db: Session,
        data: EscuchaCreate,
    ) -> Escucha:

        self._validar_cliente(
            db,
            data.cliente_id,
        )

        if data.proyecto_id is not None:
            self._validar_proyecto_del_cliente(
                db,
                data.cliente_id,
                data.proyecto_id,
            )

        self._validar_nombre_duplicado(
            db,
            data.cliente_id,
            data.nombre,
        )

        escucha = Escucha(
            cliente_id=data.cliente_id,
            proyecto_id=data.proyecto_id,
            nombre=data.nombre,
            descripcion=data.descripcion,
        )

        return self.repository.crear(
            db,
            escucha,
        )

    # ============================================
    # ACTUALIZAR
    # ============================================

    def actualizar(
        self,
        db: Session,
        escucha_id: UUID,
        data: EscuchaUpdate,
    ) -> Escucha:

        escucha = self.obtener(
            db,
            escucha_id,
        )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        if (
            "proyecto_id" in cambios
            and cambios["proyecto_id"] is not None
        ):
            self._validar_proyecto_del_cliente(
                db,
                escucha.cliente_id,
                cambios["proyecto_id"],
            )

        nombre_final = cambios.get(
            "nombre",
            escucha.nombre,
        )

        if "nombre" in cambios:
            self._validar_nombre_duplicado(
                db,
                escucha.cliente_id,
                nombre_final,
                escucha.id,
            )

        for campo, valor in cambios.items():
            setattr(
                escucha,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            escucha,
        )