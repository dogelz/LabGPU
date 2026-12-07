from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin


class Booking(CreatedAtMixin, Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("start_at < end_at", name="ck_bookings_time_order"),
        CheckConstraint("char_length(btrim(purpose)) > 0", name="ck_bookings_purpose_nonempty"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled')", name="ck_bookings_status"
        ),
        Index("ix_bookings_gpu_status_start", "gpu_id", "status", "start_at"),
        Index("ix_bookings_user_created_id", "user_id", "created_at", "id"),
        Index("ix_bookings_status_created_id", "status", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", name="fk_bookings_user"))
    gpu_id: Mapped[int] = mapped_column(ForeignKey("gpus.id", name="fk_bookings_gpu"))
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    purpose: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(9), server_default="pending")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", name="fk_bookings_reviewer"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_reason: Mapped[str | None] = mapped_column(String(500))
