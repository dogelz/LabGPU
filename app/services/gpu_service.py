"""GPU reads and audited, transactional resource mutations."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError
from sqlalchemy.orm import Session

from app.core.web import AppError
from app.db.session import SessionLocal
from app.models import GPU
from app.schemas import GPUCreate, GPUPublic, GPUUpdate
from app.services.audit_service import record_event
from app.services.auth_service import Principal


@contextmanager
def _database_errors() -> Iterator[None]:
    try:
        yield
    except IntegrityError as error:
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint == "uq_gpus_hostname_name":
            raise AppError(409, "gpu_duplicate", "该主机上已登记同名 GPU。") from error
        raise
    except (OperationalError, InterfaceError) as error:
        raise AppError(503, "database_unavailable", "暂时无法访问 GPU 资源。") from error


def _gpu_or_404(gpu: GPU | None) -> GPU:
    if gpu is None:
        raise AppError(404, "not_found", "未找到该 GPU。")
    return gpu


def list_gpus() -> list[GPUPublic]:
    with _database_errors(), SessionLocal() as db:
        return [
            GPUPublic.model_validate(gpu)
            for gpu in db.scalars(select(GPU).order_by(GPU.id))
        ]


def get_gpu(gpu_id: int) -> GPUPublic:
    with _database_errors(), SessionLocal() as db:
        return GPUPublic.model_validate(_gpu_or_404(db.get(GPU, gpu_id)))


def _audit(
    db: Session,
    actor: Principal,
    gpu: GPU,
    action: str,
    old_status: str | None,
    changed_fields: list[str],
) -> None:
    record_event(
        db,
        actor_id=actor.id,
        action=action,
        target_type="gpu",
        target_id=gpu.id,
        detail={
            "result": "success",
            "old_status": old_status,
            "new_status": gpu.status,
            "changed_fields": changed_fields,
        },
    )


def create_gpu(actor: Principal, payload: GPUCreate) -> GPUPublic:
    changes = payload.model_dump()
    with _database_errors(), SessionLocal.begin() as db:
        gpu = GPU(**changes)
        db.add(gpu)
        db.flush()
        _audit(db, actor, gpu, "gpu.created", None, list(changes))
        return GPUPublic.model_validate(gpu)


def _update_gpu(
    actor: Principal, gpu_id: int, values: dict[str, object]
) -> GPUPublic:
    with _database_errors(), SessionLocal.begin() as db:
        gpu = _gpu_or_404(
            db.scalar(select(GPU).where(GPU.id == gpu_id).with_for_update())
        )
        old_status = gpu.status
        changed_fields = [
            name for name, value in values.items() if getattr(gpu, name) != value
        ]
        if changed_fields:
            for name in changed_fields:
                setattr(gpu, name, values[name])
            action = (
                "gpu.deactivated"
                if old_status != "inactive" and gpu.status == "inactive"
                else "gpu.updated"
            )
            _audit(db, actor, gpu, action, old_status, changed_fields)
        return GPUPublic.model_validate(gpu)


def update_gpu(actor: Principal, gpu_id: int, payload: GPUUpdate) -> GPUPublic:
    return _update_gpu(actor, gpu_id, payload.model_dump())


def deactivate_gpu(actor: Principal, gpu_id: int) -> GPUPublic:
    return _update_gpu(actor, gpu_id, {"status": "inactive"})
