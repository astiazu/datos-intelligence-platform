# app/schemas/registro.py
from pydantic import BaseModel, EmailStr, Field

from app.schemas.cliente import ClienteRead
from app.schemas.usuario import UsuarioRead
from app.schemas.usuario_cliente import UsuarioClienteRead


class RegistroCreate(BaseModel):
    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128,
    )

    nombres: str = Field(
        min_length=1,
        max_length=120,
    )

    apellido: str | None = Field(
        default=None,
        max_length=120,
    )

    cliente_nombre: str = Field(
        min_length=2,
        max_length=200,
    )

    cliente_descripcion: str | None = Field(
        default=None,
        max_length=500,
    )


class RegistroRead(BaseModel):
    usuario: UsuarioRead
    cliente: ClienteRead
    membresia: UsuarioClienteRead
    access_token: str
    token_type: str = "bearer"