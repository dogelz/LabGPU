"""Append audit events within the caller's transaction."""

import re
from collections.abc import Mapping
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog


_SENSITIVE_KEYS = ("password", "passwd", "secret", "cookie", "token", "authorization", "apikey")


def redact_detail(value: Any) -> Any:
    """Remove sensitive keys recursively before retaining or displaying audit detail."""
    if isinstance(value, Mapping):
        clean = {}
        for key, item in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", key.casefold())
            if not any(sensitive in normalized for sensitive in _SENSITIVE_KEYS):
                clean[key] = redact_detail(item)
        return clean
    if isinstance(value, (list, tuple)):
        return [redact_detail(item) for item in value]
    return value


def record_event(
    db: Session,
    *,
    actor_id: int,
    action: str,
    target_type: str,
    target_id: int,
    detail: Mapping[str, Any],
) -> None:
    """Stage one successful event so the caller can commit or roll it back."""
    payload = redact_detail(detail)
    payload["result"] = "success"
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=payload,
        )
    )
