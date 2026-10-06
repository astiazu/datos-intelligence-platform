# app/api/routes/auth_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import get_current_membership
from app.core.database import get_db
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente
from app.schemas.auth import TokenRead
from app.schemas.registro import RegistroCreate, RegistroRead
from app.schemas.usuario import UsuarioRead
from app.schemas.usuario_cliente import UsuarioClienteRead
from app.services.auth_service import AuthService
from app.services.registro_service import RegistroService


router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"],
)


@router.post(
    "/login",
    response_model=TokenRead,
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    token = AuthService().autenticar(
        db,
        email=form_data.username,
        password=form_data.password,
    )

    return TokenRead(
        access_token=token,
        token_type="bearer",
    )


@router.post(
    "/registro",
    response_model=RegistroRead,
    status_code=status.HTTP_201_CREATED,
)
def registro(
    data: RegistroCreate,
    db: Session = Depends(get_db),
):
    return RegistroService().registrar(
        db,
        data,
    )


@router.get(
    "/me",
    response_model=UsuarioRead,
)
def me(
    usuario: Usuario = Depends(get_current_user),
):
    return usuario


@router.get(
    "/clientes/{cliente_id}/membresia",
    response_model=UsuarioClienteRead,
)
def mi_membresia_cliente(
    cliente_id: UUID,
    membresia: UsuarioCliente = Depends(
        get_current_membership
    ),
):
    return membresia