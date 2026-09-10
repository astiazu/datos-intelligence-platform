# app\services\investigacion_service.py 
from datetime import date
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import EstadoInvestigacion
from app.models.investigacion import Investigacion
from app.repositories.investigacion_repository import InvestigacionRepository
from app.repositories.proyecto_repository import ProyectoRepository
from app.schemas.investigacion import (
    InvestigacionCreate,
    InvestigacionUpdate,
)


class InvestigacionService:
    def __init__(self):
        self.repository = InvestigacionRepository()
        self.proyecto_repository = ProyectoRepository()

    # =========================================================
    # VALIDACIONES INTERNAS
    # =========================================================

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
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        return proyecto

    def _validar_nombre_duplicado(
        self,
        db: Session,
        proyecto_id: UUID,
        nombre: str,
        excluir_id: UUID | None = None,
    ) -> None:

        existente = self.repository.obtener_por_nombre(
            db,
            proyecto_id,
            nombre,
        )

        if existente is None:
            return

        if excluir_id is not None and existente.id == excluir_id:
            return

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Ya existe una investigación con ese nombre "
                "para este proyecto"
            ),
        )

    def _validar_fechas(
        self,
        fecha_inicio: date | None,
        fecha_fin: date | None,
    ) -> None:

        if (
            fecha_inicio is not None
            and fecha_fin is not None
            and fecha_fin < fecha_inicio
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La fecha de fin prevista no puede ser anterior "
                    "a la fecha de inicio prevista"
                ),
            )

    def _validar_lista_para_campo(
        self,
        investigacion: Investigacion,
    ) -> None:

        faltantes: list[str] = []

        if not investigacion.objetivo_general:
            faltantes.append("objetivo_general")

        if not investigacion.universo_descripcion:
            faltantes.append("universo_descripcion")

        if investigacion.universo_estimado is None:
            faltantes.append("universo_estimado")

        if investigacion.tipo_muestreo is None:
            faltantes.append("tipo_muestreo")

        if investigacion.tamano_muestra_objetivo is None:
            faltantes.append("tamano_muestra_objetivo")

        if not investigacion.alcance_territorial:
            faltantes.append("alcance_territorial")

        if faltantes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "mensaje": (
                        "La investigación no está completa "
                        "para pasar a LISTA_PARA_CAMPO"
                    ),
                    "faltantes": faltantes,
                },
            )

    def _cambio_diseno(
        self,
        cambios: dict,
    ) -> bool:

        campos_diseno = {
            "objetivo_general",
            "objetivos_especificos",
            "preguntas_investigacion",
            "hipotesis",
            "variables_clave",
            "universo_descripcion",
            "universo_estimado",
            "unidad_analisis",
            "criterios_inclusion",
            "criterios_exclusion",
            "fuente_universo",
            "marco_muestral_descripcion",
            "alcance_territorial",
            "variables_segmentacion",
            "cuotas_objetivo",
            "tipo_muestreo",
            "tamano_muestra_objetivo",
            "margen_error_objetivo",
            "nivel_confianza",
            "supuesto_p",
            "estratos",
            "ponderacion_prevista",
            "variables_ponderacion",
            "fuente_contactos",
            "cobertura_variables",
            "fecha_inicio_prevista",
            "fecha_fin_prevista",
            "notas_metodologicas",
            "advertencias_metodologicas",
        }

        return any(
            campo in campos_diseno
            for campo in cambios
        )

    # =========================================================
    # LISTADOS
    # =========================================================

    def listar(
        self,
        db: Session,
    ) -> list[Investigacion]:

        return self.repository.listar(db)

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[Investigacion]:

        self._validar_proyecto(
            db,
            proyecto_id,
        )

        return self.repository.listar_por_proyecto(
            db,
            proyecto_id,
        )

    def listar_por_estado(
        self,
        db: Session,
        estado: EstadoInvestigacion,
    ) -> list[Investigacion]:

        return self.repository.listar_por_estado(
            db,
            estado,
        )

    # =========================================================
    # OBTENER
    # =========================================================

    def obtener(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> Investigacion:

        investigacion = self.repository.obtener_por_id(
            db,
            investigacion_id,
        )

        if investigacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigación no encontrada",
            )

        return investigacion

    # =========================================================
    # CREAR
    # =========================================================

    def crear(
        self,
        db: Session,
        data: InvestigacionCreate,
    ) -> Investigacion:

        self._validar_proyecto(
            db,
            data.proyecto_id,
        )

        self._validar_nombre_duplicado(
            db,
            data.proyecto_id,
            data.nombre,
        )

        investigacion = Investigacion(
            **data.model_dump()
        )

        if investigacion.estado == EstadoInvestigacion.LISTA_PARA_CAMPO:
            self._validar_lista_para_campo(
                investigacion
            )

        return self.repository.crear(
            db,
            investigacion,
        )

    # =========================================================
    # ACTUALIZAR
    # =========================================================

    def actualizar(
        self,
        db: Session,
        investigacion_id: UUID,
        data: InvestigacionUpdate,
    ) -> Investigacion:

        investigacion = self.obtener(
            db,
            investigacion_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if not cambios:
            return investigacion

        nuevo_proyecto_id = cambios.get(
            "proyecto_id",
            investigacion.proyecto_id,
        )

        nuevo_nombre = cambios.get(
            "nombre",
            investigacion.nombre,
        )

        if "proyecto_id" in cambios:
            self._validar_proyecto(
                db,
                nuevo_proyecto_id,
            )

        if (
            "proyecto_id" in cambios
            or "nombre" in cambios
        ):
            self._validar_nombre_duplicado(
                db,
                nuevo_proyecto_id,
                nuevo_nombre,
                excluir_id=investigacion.id,
            )

        fecha_inicio = cambios.get(
            "fecha_inicio_prevista",
            investigacion.fecha_inicio_prevista,
        )

        fecha_fin = cambios.get(
            "fecha_fin_prevista",
            investigacion.fecha_fin_prevista,
        )

        self._validar_fechas(
            fecha_inicio,
            fecha_fin,
        )

        incrementar_version = self._cambio_diseno(
            cambios
        )

        for campo, valor in cambios.items():
            setattr(
                investigacion,
                campo,
                valor,
            )

        if (
            investigacion.estado
            == EstadoInvestigacion.LISTA_PARA_CAMPO
        ):
            self._validar_lista_para_campo(
                investigacion
            )

        if incrementar_version:
            investigacion.version_diseno += 1

        return self.repository.guardar(
            db,
            investigacion,
        )
