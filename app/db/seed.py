"""Populate a local, migrated database with demo or performance fixtures."""

import argparse
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import GPU, Booking, User


_DEMO_HOST = "labgpu-fixtures"
_PERFORMANCE_COUNT = 500
_PERFORMANCE_START = datetime(2020, 1, 1, tzinfo=UTC)
_PERFORMANCE_PURPOSE = "LabGPU 性能测试（合成数据）"


def _ensure_user(db: Session, username: str, role: str, password: str, variable: str) -> int:
    from app.services.auth_service import hash_password

    lookup = select(User.id).where(User.username == username)
    user_id = db.scalar(lookup)
    if user_id is not None:
        return user_id
    if not password.strip():
        raise ValueError(f"{variable} must be set to create the {username} account")
    db.execute(
        insert(User)
        .values(username=username, role=role, password_hash=hash_password(password))
        .on_conflict_do_nothing(index_elements=[User.username])
    )
    return db.scalars(lookup).one()


def _ensure_gpu(db: Session, name: str) -> GPU:
    db.execute(
        insert(GPU)
        .values(name=name, hostname=_DEMO_HOST, model="NVIDIA RTX A6000", vram_gb=48)
        .on_conflict_do_nothing(index_elements=[GPU.hostname, GPU.name])
    )
    return db.scalars(
        select(GPU).where(GPU.hostname == _DEMO_HOST, GPU.name == name).with_for_update()
    ).one()


def _seed_performance(db: Session, user_id: int) -> int:
    gpu = _ensure_gpu(db, "Performance GPU")
    starts = [_PERFORMANCE_START + timedelta(hours=index) for index in range(_PERFORMANCE_COUNT)]
    fixture_filter = (
        Booking.user_id == user_id,
        Booking.gpu_id == gpu.id,
        Booking.purpose == _PERFORMANCE_PURPOSE,
        Booking.start_at.in_(starts),
    )
    existing = set(db.scalars(select(Booking.start_at).where(*fixture_filter)))
    db.add_all(
        Booking(
            user_id=user_id, gpu_id=gpu.id, start_at=start_at,
            end_at=start_at + timedelta(hours=1), purpose=_PERFORMANCE_PURPOSE, status="cancelled",
        )
        for start_at in starts if start_at not in existing
    )
    db.flush()
    return len(db.scalars(select(Booking.id).where(*fixture_filter)).all())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="ensure demo accounts and example GPU")
    mode.add_argument("--performance", action="store_true", help="also ensure 500 fixture bookings")
    args = parser.parse_args()

    try:
        from app.db.session import SessionLocal

        settings = Settings()
        with SessionLocal.begin() as db:
            _ensure_user(db, "admin", "admin", settings.labgpu_admin_password, "LABGPU_ADMIN_PASSWORD")
            demo_id = _ensure_user(db, "demo", "user", settings.labgpu_demo_password, "LABGPU_DEMO_PASSWORD")
            _ensure_gpu(db, "Demo GPU")
            count = _seed_performance(db, demo_id) if args.performance else None
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print("Demo accounts (admin, demo) and example GPU are ready.")
    if count is not None:
        print(f"Synthetic performance bookings: {count}")


if __name__ == "__main__":
    main()
