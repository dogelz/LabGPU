"""Administrator audit-log queries."""

from typing import Annotated
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.web import templates, wants_json
from app.db.session import get_db
from app.models import AuditLog, User
from app.routers.auth import require_admin
from app.schemas import AuditLogPublic, TargetType
from app.services.audit_service import redact_detail
from app.services.auth_service import Principal

router = APIRouter(prefix="/admin")
display_tz = ZoneInfo("Asia/Shanghai")


class AuditFilters(BaseModel):
    action: str | None = Field(None, min_length=1, max_length=80)
    target_type: TargetType | None = None
    target_id: int | None = Field(None, gt=0)
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)

    @field_validator("action", "target_type", "target_id", mode="before")
    @classmethod
    def empty_filters(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


@router.get("/audit-logs")
def audit_logs(
    request: Request,
    actor: Annotated[Principal, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    query: Annotated[AuditFilters, Query()],
):
    limit, offset = query.limit, query.offset
    filters = query.model_dump(include={"action", "target_type", "target_id"}, exclude_none=True)
    statement = select(AuditLog, User.username).join(User, User.id == AuditLog.actor_id)
    for field, value in filters.items():
        statement = statement.where(getattr(AuditLog, field) == value)
    statement = statement.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    statement = statement.limit(limit + 1).offset(offset)
    rows = db.execute(statement).all()
    entries = [
        (AuditLogPublic.model_validate(log).model_copy(update={"detail": redact_detail(log.detail)}), name)
        for log, name in rows[:limit]
    ]
    if wants_json(request):
        return JSONResponse({"data": [entry.model_dump(mode="json") for entry, _ in entries]})

    def page_link(page_offset: int) -> str:
        return "/admin/audit-logs?" + urlencode({**filters, "limit": limit, "offset": page_offset})

    return templates.TemplateResponse(
        request=request,
        name="admin/audit_logs.html",
        context={
            "principal": actor,
            "entries": entries,
            "filters": filters,
            "limit": limit,
            "previous_url": page_link(max(0, offset - limit)) if offset else None,
            "next_url": page_link(offset + limit) if len(rows) > limit else None,
            "display_tz": display_tz,
        },
    )
