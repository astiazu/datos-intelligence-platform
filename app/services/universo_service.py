# app/services/universo_service.py
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import EstadoUniverso
from app.models.universo import UniversoMiembro, UniversoSnapshot
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.universo_repository import UniversoRepository
from app.repositories.contacto_repository import ContactoRepository

from app.schemas.universo import UniversoCreate, UniversoUpdate


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UniversoService:
    def __init__(self) -> None:
        self.repo = UniversoRepository()
        self.investigacion_repo = InvestigacionRepository()
        self.contacto_repo = ContactoRepository()

    # ---------------------------------------------------------
    # VALIDACIONES INTERNAS
    # ---------------------------------------------------------

    def _validar_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ):
        investigacion = self.investigacion_repo.obtener_por_id(
            db,
            investigacion_id,
        )

        if investigacion is None or not investigacion.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigación no encontrada.",
            )

        return investigacion

    def _obtener_universo(
        self,
        db: Session,
        universo_id: UUID,
    ) -> UniversoSnapshot:
        universo = self.repo.obtener_por_id(
            db,
            universo_id,
        )

        if universo is None or not universo.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Universo no encontrado.",
            )

        return universo

    def _validar_editable(
        self,
        universo: UniversoSnapshot,
    ) -> None:
        if universo.estado == EstadoUniverso.CONGELADO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El universo está congelado y no puede modificarse. "
                    "Debe generarse una nueva versión."
                ),
            )

        if universo.estado == EstadoUniverso.ARCHIVADO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El universo está archivado y no puede modificarse.",
            )

    def _construir_atributos_snapshot(
        self,
        contacto,
    ) -> dict:
        """
        Construye una fotografía exclusivamente analítica del contacto.

        Nunca incluir aquí:
        - nombres
        - apellido
        - DNI/documento
        - teléfono
        - email
        - dirección exacta
        """

        campos_analiticos = (
            "sexo",
            "genero",
            "fecha_nacimiento",
            "edad_informada",
            "nivel_educativo",
            "ocupacion",
            "situacion_laboral",
            "provincia",
            "departamento",
            "partido",
            "localidad",
            "barrio",
            "zona",
        )

        snapshot = {}

        for campo in campos_analiticos:
            if hasattr(contacto, campo):
                valor = getattr(contacto, campo)

                if valor is not None:
                    # JSONB necesita valores serializables.
                    if hasattr(valor, "isoformat"):
                        valor = valor.isoformat()
                    elif hasattr(valor, "value"):
                        valor = valor.value

                    snapshot[campo] = valor

        return snapshot
    
    # ---------------------------------------------------------
    # CONSULTAS
    # ---------------------------------------------------------

    def listar(
        self,
        db: Session,
    ) -> list[UniversoSnapshot]:
        return self.repo.listar(db)

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[UniversoSnapshot]:
        self._validar_investigacion(
            db,
            investigacion_id,
        )

        return self.repo.listar_por_investigacion(
            db,
            investigacion_id,
        )

    def obtener_por_id(
        self,
        db: Session,
        universo_id: UUID,
    ) -> UniversoSnapshot:
        return self._obtener_universo(
            db,
            universo_id,
        )

    def listar_miembros(
        self,
        db: Session,
        universo_id: UUID,
    ) -> list[UniversoMiembro]:
        self._obtener_universo(
            db,
            universo_id,
        )

        return self.repo.listar_miembros(
            db,
            universo_id,
        )

    # ---------------------------------------------------------
    # CREACIÓN
    # ---------------------------------------------------------

    def crear(
        self,
        db: Session,
        data: UniversoCreate,
    ) -> UniversoSnapshot:
        self._validar_investigacion(
            db,
            data.investigacion_id,
        )

        if data.estado != EstadoUniverso.BORRADOR:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Un universo nuevo debe crearse en estado BORRADOR."
                ),
            )

        ultima_version = self.repo.obtener_ultima_version(
            db,
            data.investigacion_id,
        )

        nueva_version = (
            1
            if ultima_version is None
            else ultima_version + 1
        )

        universo = UniversoSnapshot(
            investigacion_id=data.investigacion_id,
            nombre=data.nombre,
            version=nueva_version,
            estado=EstadoUniverso.BORRADOR,
            criterios_aplicados=data.criterios_aplicados,
            fuentes_utilizadas=data.fuentes_utilizadas,
            cobertura_variables=data.cobertura_variables,
            advertencias=data.advertencias,
            observaciones=data.observaciones,
        )

        return self.repo.crear(
            db,
            universo,
        )

    # ---------------------------------------------------------
    # ACTUALIZACIÓN
    # ---------------------------------------------------------

    def actualizar(
        self,
        db: Session,
        universo_id: UUID,
        data: UniversoUpdate,
    ) -> UniversoSnapshot:
        universo = self._obtener_universo(
            db,
            universo_id,
        )

        self._validar_editable(universo)

        cambios = data.model_dump(
            exclude_unset=True,
        )

        # Los cambios de estado importantes deben realizarse
        # mediante acciones específicas del service.
        if "estado" in cambios:
            nuevo_estado = cambios.pop("estado")

            if nuevo_estado != EstadoUniverso.BORRADOR:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "El estado del universo no puede cambiarse "
                        "directamente. Utilice la operación correspondiente."
                    ),
                )

        for campo, valor in cambios.items():
            setattr(
                universo,
                campo,
                valor,
            )

        return self.repo.guardar(
            db,
            universo,
        )

    # MIEMBROS DEL UNIVERSO
    def agregar_miembro(
        self,
        db: Session,
        universo_id: UUID,
        contacto_id: UUID,
        elegible: bool,
        motivo_exclusion: str | None = None,
    ) -> UniversoMiembro:
        universo = self._obtener_universo(
            db,
            universo_id,
        )

        self._validar_editable(universo)

        contacto = self.contacto_repo.obtener_por_id(
            db,
            contacto_id,
        )

        if contacto is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contacto no encontrado.",
            )

        existente = self.repo.obtener_miembro(
            db,
            universo_id,
            contacto_id,
        )

        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El contacto ya fue evaluado "
                    "dentro de este universo."
                ),
            )

        if elegible and motivo_exclusion:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Un contacto elegible no debe tener "
                    "motivo de exclusión."
                ),
            )

        if not elegible and not motivo_exclusion:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Debe indicar el motivo de exclusión "
                    "para un contacto no elegible."
                ),
            )

        atributos_snapshot = self._construir_atributos_snapshot(
            contacto
        )

        miembro = UniversoMiembro(
            universo_id=universo.id,
            contacto_id=contacto.id,
            elegible=elegible,
            motivo_exclusion=(
                None
                if elegible
                else motivo_exclusion
            ),
            atributos_snapshot=atributos_snapshot,
        )

        return self.repo.agregar_miembro(
            db,
            miembro,
        )

    # ---------------------------------------------------------
    # CONGELADO DEL SNAPSHOT
    # ---------------------------------------------------------

    def congelar(
        self,
        db: Session,
        universo_id: UUID,
    ) -> UniversoSnapshot:
        universo = self._obtener_universo(
            db,
            universo_id,
        )

        self._validar_editable(universo)

        miembros = self.repo.listar_miembros(
            db,
            universo.id,
        )

        if not miembros:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El universo no puede congelarse porque "
                    "no contiene miembros evaluados."
                ),
            )

        total_evaluados = len(miembros)

        total_elegibles = sum(
            1
            for miembro in miembros
            if miembro.elegible
        )

        total_excluidos = (
            total_evaluados
            - total_elegibles
        )

        if total_elegibles == 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "El universo no puede congelarse porque "
                    "no contiene contactos elegibles."
                ),
            )

        universo.total_evaluados = total_evaluados
        universo.total_elegibles = total_elegibles
        universo.total_excluidos = total_excluidos

        universo.estado = EstadoUniverso.CONGELADO
        universo.congelado_en = utc_now()

        return self.repo.guardar(
            db,
            universo,
        )

    # ---------------------------------------------------------
    # ARCHIVADO
    # ---------------------------------------------------------

    def archivar(
        self,
        db: Session,
        universo_id: UUID,
    ) -> UniversoSnapshot:
        universo = self._obtener_universo(
            db,
            universo_id,
        )

        if universo.estado == EstadoUniverso.ARCHIVADO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El universo ya está archivado.",
            )

        universo.estado = EstadoUniverso.ARCHIVADO

        return self.repo.guardar(
            db,
            universo,
        )

