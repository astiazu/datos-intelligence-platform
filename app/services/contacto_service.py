# app\services\contacto_service.py
import re
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.contacto import Contacto
from app.repositories.cliente_repository import ClienteRepository
from app.repositories.contacto_repository import ContactoRepository
from app.schemas.contacto import ContactoCreate, ContactoUpdate


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ContactoService:

    def __init__(self):
        self.repository = ContactoRepository()
        self.cliente_repository = ClienteRepository()

    # =========================================================
    # NORMALIZACIÓN
    # =========================================================

    def _normalizar_documento(
        self,
        documento: str | None,
    ) -> str | None:
        if not documento:
            return None

        normalizado = re.sub(r"[^A-Za-z0-9]", "", documento)
        normalizado = normalizado.upper().strip()

        return normalizado or None

    def _normalizar_telefono(
        self,
        telefono: str | None,
    ) -> str | None:
        if not telefono:
            return None

        normalizado = re.sub(r"\D", "", telefono)

        return normalizado or None

    def _normalizar_email(
        self,
        email: str | None,
    ) -> str | None:
        if not email:
            return None

        normalizado = email.strip().lower()

        return normalizado or None

    # =========================================================
    # VALIDACIÓN CLIENTE
    # =========================================================

    def _validar_cliente(
        self,
        db: Session,
        cliente_id: UUID | None,
    ) -> None:
        if cliente_id is None:
            return

        cliente = self.cliente_repository.obtener_por_id(
            db,
            cliente_id,
        )

        if cliente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado",
            )

    # =========================================================
    # DETECCIÓN DE POSIBLES DUPLICADOS
    # =========================================================

    def _detectar_posible_duplicado(
        self,
        db: Session,
        documento_normalizado: str | None,
        telefono_normalizado: str | None,
        email_normalizado: str | None,
        cliente_id: UUID | None,
        excluir_contacto_id: UUID | None = None,
    ) -> bool:

        candidatos: list[Contacto] = []

        if documento_normalizado:
            candidatos.extend(
                self.repository.obtener_por_documento_normalizado(
                    db,
                    documento_normalizado,
                    cliente_id,
                )
            )

        if telefono_normalizado:
            candidatos.extend(
                self.repository.obtener_por_telefono_normalizado(
                    db,
                    telefono_normalizado,
                    cliente_id,
                )
            )

        if email_normalizado:
            candidatos.extend(
                self.repository.obtener_por_email_normalizado(
                    db,
                    email_normalizado,
                    cliente_id,
                )
            )

        if excluir_contacto_id is not None:
            candidatos = [
                contacto
                for contacto in candidatos
                if contacto.id != excluir_contacto_id
            ]

        return len(candidatos) > 0

    # =========================================================
    # COMPLETITUD DEL DATO
    # =========================================================

    def _calcular_completitud(
        self,
        contacto: Contacto,
    ) -> float:

        campos = [
            contacto.nombres,
            contacto.apellido,
            contacto.numero_documento,
            contacto.telefono,
            contacto.email,
            contacto.fecha_nacimiento,
            contacto.edad_informada,
            contacto.sexo,
            contacto.nivel_educativo,
            contacto.ocupacion,
            contacto.situacion_laboral,
            contacto.provincia,
            contacto.departamento,
            contacto.localidad,
            contacto.barrio,
        ]

        completos = sum(
            1
            for valor in campos
            if valor is not None and valor != ""
        )

        return round(
            completos / len(campos) * 100,
            2,
        )

    # =========================================================
    # LISTADOS
    # =========================================================

    def listar(
        self,
        db: Session,
    ) -> list[Contacto]:
        return self.repository.listar(db)

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Contacto]:
        self._validar_cliente(
            db,
            cliente_id,
        )

        return self.repository.listar_por_cliente(
            db,
            cliente_id,
        )

    def listar_panel(
        self,
        db: Session,
    ) -> list[Contacto]:
        return self.repository.listar_panel(db)

    # =========================================================
    # OBTENER
    # =========================================================

    def obtener(
        self,
        db: Session,
        contacto_id: UUID,
    ) -> Contacto:

        contacto = self.repository.obtener_por_id(
            db,
            contacto_id,
        )

        if contacto is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contacto no encontrado",
            )

        return contacto

    # =========================================================
    # CREAR
    # =========================================================

    def crear(
        self,
        db: Session,
        data: ContactoCreate,
    ) -> Contacto:

        self._validar_cliente(
            db,
            data.cliente_id,
        )

        valores = data.model_dump()

        contacto = Contacto(**valores)

        contacto.documento_normalizado = (
            self._normalizar_documento(
                contacto.numero_documento
            )
        )

        contacto.telefono_normalizado = (
            self._normalizar_telefono(
                contacto.telefono
            )
        )

        contacto.email_normalizado = (
            self._normalizar_email(
                contacto.email
            )
        )

        contacto.posible_duplicado = (
            self._detectar_posible_duplicado(
                db=db,
                documento_normalizado=contacto.documento_normalizado,
                telefono_normalizado=contacto.telefono_normalizado,
                email_normalizado=contacto.email_normalizado,
                cliente_id=contacto.cliente_id,
            )
        )

        if contacto.habilitado_panel:
            contacto.fecha_habilitacion_panel = utc_now()

        if contacto.consentimiento_contacto:
            contacto.fecha_consentimiento = utc_now()

        contacto.datos_completos_pct = (
            self._calcular_completitud(
                contacto
            )
        )

        return self.repository.crear(
            db,
            contacto,
        )

    # =========================================================
    # ACTUALIZAR
    # =========================================================

    def actualizar(
        self,
        db: Session,
        contacto_id: UUID,
        data: ContactoUpdate,
    ) -> Contacto:

        contacto = self.obtener(
            db,
            contacto_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if "cliente_id" in cambios:
            self._validar_cliente(
                db,
                cambios["cliente_id"],
            )

        habilitado_panel_anterior = (
            contacto.habilitado_panel
        )

        consentimiento_anterior = (
            contacto.consentimiento_contacto
        )

        baja_global_anterior = (
            contacto.baja_global
        )

        for campo, valor in cambios.items():
            setattr(
                contacto,
                campo,
                valor,
            )

        # -----------------------------------------------------
        # Normalización
        # -----------------------------------------------------

        if "numero_documento" in cambios:
            contacto.documento_normalizado = (
                self._normalizar_documento(
                    contacto.numero_documento
                )
            )

        if "telefono" in cambios:
            contacto.telefono_normalizado = (
                self._normalizar_telefono(
                    contacto.telefono
                )
            )

        if "email" in cambios:
            contacto.email_normalizado = (
                self._normalizar_email(
                    contacto.email
                )
            )

        # -----------------------------------------------------
        # Fechas de estado
        # -----------------------------------------------------

        if (
            not habilitado_panel_anterior
            and contacto.habilitado_panel
        ):
            contacto.fecha_habilitacion_panel = utc_now()

        if (
            not consentimiento_anterior
            and contacto.consentimiento_contacto
        ):
            contacto.fecha_consentimiento = utc_now()

        if (
            not baja_global_anterior
            and contacto.baja_global
        ):
            contacto.fecha_baja = utc_now()

        elif (
            baja_global_anterior
            and not contacto.baja_global
        ):
            contacto.fecha_baja = None
            contacto.motivo_baja = None

        # -----------------------------------------------------
        # Duplicados
        # -----------------------------------------------------

        contacto.posible_duplicado = (
            self._detectar_posible_duplicado(
                db=db,
                documento_normalizado=contacto.documento_normalizado,
                telefono_normalizado=contacto.telefono_normalizado,
                email_normalizado=contacto.email_normalizado,
                cliente_id=contacto.cliente_id,
                excluir_contacto_id=contacto.id,
            )
        )

        # -----------------------------------------------------
        # Completitud
        # -----------------------------------------------------

        contacto.datos_completos_pct = (
            self._calcular_completitud(
                contacto
            )
        )

        return self.repository.guardar(
            db,
            contacto,
        )


