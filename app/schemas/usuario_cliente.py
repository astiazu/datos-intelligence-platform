from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import RolUsuarioCliente


class UsuarioClienteCreate(BaseModel):
    usuario_id: UUID
    cliente_id: UUID
    rol: RolUsuarioCliente


class UsuarioClienteUpdate(BaseModel):
    rol: RolUsuarioCliente | None = None
    activo: bool | None = None


class UsuarioClienteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: UUID
    cliente_id: UUID
    rol: RolUsuarioCliente
    activo: bool
    creado_en: datetime
    actualizado_en: datetime