from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from jwt.exceptions import InvalidTokenError

from app.core.config import settings

password_hasher = PasswordHash.recommended()


def hashear_password(password: str) -> str:
    return password_hasher.hash(password)


def verificar_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)

def crear_access_token(usuario_id: UUID) -> str:
    ahora = datetime.now(timezone.utc)
    expiracion = ahora + timedelta(
        minutes=settings.jwt_exp_minutes
    )

    payload = {
        "sub": str(usuario_id),
        "iat": ahora,
        "exp": expiracion,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decodificar_access_token(token: str) -> UUID:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )

        subject = payload.get("sub")

        if not subject:
            raise ValueError("Token sin subject.")

        return UUID(subject)

    except (InvalidTokenError, ValueError):
        raise ValueError("Token inválido o expirado.")