from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin


class AuditLog(CreatedAtMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint("target_type IN ('booking', 'gpu')", name="ck_audit_logs_target_type"),
        CheckConstraint("jsonb_typeof(detail) = 'object'", name="ck_audit_logs_detail_object"),
        Index("ix_audit_logs_created_id", "created_at", "id"),
        Index("ix_audit_logs_action_created_id", "action", "created_at", "id"),
        Index("ix_audit_logs_target_type_created_id", "target_type", "created_at", "id"),
        Index("ix_audit_logs_target_id_created_id", "target_id", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", name="fk_audit_logs_actor"))
    action: Mapped[str] = mapped_column(String(80))
    target_type: Mapped[str] = mapped_column(String(7))
    target_id: Mapped[int]
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB)
