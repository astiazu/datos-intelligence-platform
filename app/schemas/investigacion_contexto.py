# app/schemas/investigacion_contexto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import RolContextoInvestigacion


class InvestigacionContextoBase(BaseModel):
    rol: RolContextoInvestigacion | None = None
    notas: str | None = None


class InvestigacionContextoCreate(InvestigacionContextoBase):
    investigacion_id: UUID
    contexto_id: UUID


class InvestigacionContextoUpdate(BaseModel):
    rol: RolContextoInvestigacion | None = None
    notas: str | None = None


class InvestigacionContextoRead(InvestigacionContextoBase):
    model_config = ConfigDict(from_attributes=True)

    investigacion_id: UUID
    contexto_id: UUID
    creado_en: datetime