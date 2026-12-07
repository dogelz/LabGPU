from sqlalchemy import CheckConstraint, Identity, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin


class GPU(CreatedAtMixin, Base):
    __tablename__ = "gpus"
    __table_args__ = (
        UniqueConstraint("hostname", "name", name="uq_gpus_hostname_name"),
        CheckConstraint(
            "char_length(btrim(name)) > 0 AND char_length(btrim(hostname)) > 0 "
            "AND char_length(btrim(model)) > 0",
            name="ck_gpus_fields_nonempty",
        ),
        CheckConstraint("vram_gb > 0", name="ck_gpus_vram_positive"),
        CheckConstraint("status IN ('active', 'maintenance', 'inactive')", name="ck_gpus_status"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    hostname: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(120))
    vram_gb: Mapped[int]
    status: Mapped[str] = mapped_column(String(11), server_default="active")
