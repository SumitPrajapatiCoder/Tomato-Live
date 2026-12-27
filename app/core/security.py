from dataclasses import dataclass,field
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import time
import re
from uuid import UUID
import jwt
from app.config.settings import settings
from app.core.errors import AppError

ROLES = {"customer", "restaurant", "rider", "admin"}

@dataclass(frozen=True)
class Actor:
    id: UUID
    role: str
    version: int = 0
    expires_at: float | None = field(default=None,compare=False)

def issue_token(user_id: UUID, role: str, capacity: int = 2, version: int = 0) -> str:
    return jwt.encode({
        "sub": str(user_id), "role": role, "capacity": capacity, "ver": version,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes),
    }, settings.jwt_secret, algorithm="HS256")

def decode_token(token: str) -> Actor:
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["sub", "role", "exp"]})
        if claims["role"] not in ROLES:
            raise ValueError("unknown role")
        return Actor(UUID(claims["sub"]), claims["role"], int(claims.get("ver",0)), float(claims["exp"]))
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise AppError(401, "INVALID_TOKEN", "Invalid or expired token") from exc

def verify_webhook(raw: bytes, header: str | None) -> None:
    if not header:
        raise AppError(401, "MISSING_SIGNATURE", "Missing X-Signature")
    parts = dict(part.strip().split("=", 1) for part in header.split(",") if "=" in part)
    try:
        ts = int(parts["t"])
        signature = parts["v1"]
    except (KeyError, ValueError) as exc:
        raise AppError(401, "BAD_SIGNATURE", "Malformed X-Signature") from exc
    if not re.fullmatch(r'[0-9a-fA-F]{64}',signature):
        raise AppError(401,'BAD_SIGNATURE','Malformed HMAC digest')
    if abs(time.time() - ts) > settings.webhook_max_age_seconds:
        raise AppError(401, "STALE_SIGNATURE", "Signature timestamp outside window")
    expected = hmac.new(settings.webhook_secret.encode(), str(ts).encode() + b"." + raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise AppError(401, "INVALID_SIGNATURE", "HMAC mismatch")
