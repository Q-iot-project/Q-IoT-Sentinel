"""Server-side role authorization for the isolated academic simulation."""
import hmac
import logging
import os
from enum import Enum

from fastapi import Depends, Header, HTTPException

logger = logging.getLogger(__name__)


class Role(str, Enum):
    STUDENT = "student"
    ADMIN = "admin"


def _role_tokens():
    tokens = {
        Role.STUDENT: os.getenv("STUDENT_API_TOKEN", ""),
        Role.ADMIN: os.getenv("ADMIN_API_TOKEN", ""),
    }
    other_tokens = {
        os.getenv(name, "") for name in (
            "BACKEND_API_TOKEN", "DEVICE01_API_TOKEN",
            "DEVICE02_API_TOKEN", "DEVICE03_API_TOKEN",
        )
    }
    if (
        any(len(t) < 32 or t.startswith("replace-with-") or
            any(c.isspace() for c in t) for t in tokens.values())
        or len(set(tokens.values())) != len(tokens)
        or any(t in other_tokens for t in tokens.values())
    ):
        # Configuration details and token values must never reach the client.
        logger.error("Role credentials are missing, invalid, or not distinct")
        raise HTTPException(status_code=503, detail="Role authentication unavailable")
    return tokens


def authenticate_role(authorization: str | None = Header(default=None)) -> Role:
    """Resolve a role from a dedicated server-configured bearer credential."""
    if authorization:
        scheme, separator, token = authorization.partition(" ")
        if separator and scheme.lower() == "bearer" and token and not any(
            c.isspace() for c in token
        ):
            for role, expected in _role_tokens().items():
                if hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8")):
                    return role
    logger.warning("Role authentication rejected")
    raise HTTPException(
        status_code=401, detail="Invalid role credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_admin(role: Role = Depends(authenticate_role)) -> Role:
    if role != Role.ADMIN:
        logger.warning("Administrative action denied")
        raise HTTPException(status_code=403, detail="Admin permission required")
    return role
