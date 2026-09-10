from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hashear_password
from app.models.usuario import Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.usuario import UsuarioCreate


class UsuarioService:

    def __init__(self):
        self.repository = UsuarioRepository()

    def crear(
        self,
        db: Session,
        datos: UsuarioCreate,
    ) -> Usuario:

        email_normalizado = datos.email.strip().lower()

        existente = self.repository.obtener_por_email(
            db,
            email_normalizado,
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un usuario con ese email.",
            )

        usuario = Usuario(
            email=email_normalizado,
            password_hash=hashear_password(datos.password),
            nombres=datos.nombres.strip(),
            apellido=datos.apellido.strip() if datos.apellido else None,
        )

        try:
            usuario = self.repository.crear(db, usuario)
            db.commit()
            db.refresh(usuario)
            return usuario

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un usuario con ese email.",
            )