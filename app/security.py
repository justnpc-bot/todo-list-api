from typing import Any

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash

SECRET_KEY = "42b3281c48f5ba5bb110a34b8cadd56139b3b9d83697ea6629605e24e572395f"
ALGORTHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

password_hash = PasswordHash.recommended()

def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)

def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    delta_time = expires_delta if isinstance(expires_delta, timedelta) else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + delta_time
    payload: dict[str, Any] = {
        "sub": subject,
        "jti": secrets.token_urlsafe(32),
        "exp": expire
    }
    return jwt.encode(payload=payload, key=SECRET_KEY, algorithm=ALGORTHM)

def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORTHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None

def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()

def create_refresh_token() -> tuple[str, str, datetime]:
    raw_token = secrets.token_urlsafe(32)
    hashed_token = hash_refresh_token(raw_token)
    expires_at = datetime.now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    return (raw_token, hashed_token, expires_at)
