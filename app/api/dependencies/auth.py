from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decodificar_access_token
from app.models.usuario import Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.models.enums import TipoUsuario


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        usuario_id = decodificar_access_token(token)
    except ValueError:
        raise credentials_exception

    usuario = UsuarioRepository().obtener_por_id(
        db,
        usuario_id,
    )

    if usuario is None or not usuario.activo:
        raise credentials_exception

    return usuario

def require_platform_admin(
    usuario: Usuario = Depends(get_current_user),
) -> Usuario:

    if usuario.tipo != TipoUsuario.ADMIN_PLATAFORMA:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere privilegio de administrador de plataforma.",
        )

    return usuario