# .\app\schemas\escucha_contexto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EscuchaContextoBase(BaseModel):
    notas: str | None = None


class EscuchaContextoCreate(EscuchaContextoBase):
    escucha_id: UUID
    contexto_id: UUID


class EscuchaContextoUpdate(BaseModel):
    notas: str | None = None


class EscuchaContextoRead(EscuchaContextoBase):
    model_config = ConfigDict(from_attributes=True)

    escucha_id: UUID
    contexto_id: UUID
    creado_en: datetime