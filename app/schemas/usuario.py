from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import TipoUsuario


class UsuarioCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    nombres: str = Field(min_length=1, max_length=120)
    apellido: str | None = Field(default=None, max_length=120)


class UsuarioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    nombres: str
    apellido: str | None
    tipo: TipoUsuario
    activo: bool
    creado_en: datetime
    actualizado_en: datetime