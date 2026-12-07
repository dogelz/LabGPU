"""Password verification and detached session principals."""

from dataclasses import dataclass
from secrets import token_urlsafe

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select
from sqlalchemy.exc import InterfaceError, OperationalError

from app.core.web import AppError
from app.db.session import SessionLocal
from app.models import User
from app.schemas import Role, UserPublic


@dataclass(frozen=True, slots=True)
class Principal:
    id: int
    username: str
    role: Role


_password_hasher = PasswordHasher(type=Type.ID)
_unknown_account_hash = _password_hasher.hash(token_urlsafe(32))


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def _principal(user: User) -> Principal:
    public = UserPublic.model_validate(user)
    return Principal(id=public.id, username=public.username, role=public.role)


def authenticate(username: str, password: str) -> Principal | None:
    try:
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.username == username))
            candidate_hash = user.password_hash if user is not None else _unknown_account_hash
            valid_password = verify_password(password, candidate_hash)
            if user is not None and valid_password and user.is_active:
                return _principal(user)
    except (OperationalError, InterfaceError) as error:
        raise AppError(503, "database_unavailable", "暂时无法读取账户，请稍后再试。") from error
    return None


def load_principal(user_id: int) -> Principal | None:
    try:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if user is not None and user.is_active:
                return _principal(user)
    except (OperationalError, InterfaceError) as error:
        raise AppError(503, "database_unavailable", "暂时无法读取账户，请稍后再试。") from error
    return None
