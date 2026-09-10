# app\services\auth_service.py
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    crear_access_token,
    verificar_password,
)
from app.repositories.usuario_repository import UsuarioRepository


class AuthService:

    def __init__(self):
        self.usuario_repository = UsuarioRepository()

    def autenticar(
        self,
        db: Session,
        email: str,
        password: str,
    ) -> str:

        email_normalizado = email.strip().lower()

        usuario = self.usuario_repository.obtener_por_email(
            db,
            email_normalizado,
        )

        if (
            usuario is None
            or not usuario.activo
            or not verificar_password(
                password,
                usuario.password_hash,
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return crear_access_token(usuario.id)