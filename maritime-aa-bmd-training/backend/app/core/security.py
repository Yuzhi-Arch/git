import hashlib
import secrets
from datetime import datetime, timedelta

_TOKENS: dict[str, dict] = {}


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    return hash_password(password) == password_hash


def create_token(user: dict) -> str:
    token = secrets.token_urlsafe(32)
    _TOKENS[token] = {
        "user_id": user["id"],
        "username": user["username"],
        "role_code": user["role_code"],
        "expires_at": datetime.utcnow() + timedelta(hours=8),
    }
    return token


def get_token_payload(token: str | None) -> dict | None:
    if not token:
        return None
    payload = _TOKENS.get(token)
    if not payload:
        return None
    if payload["expires_at"] < datetime.utcnow():
        _TOKENS.pop(token, None)
        return None
    return payload


def revoke_token(token: str | None) -> None:
    if token:
        _TOKENS.pop(token, None)
