"""Shared API types for authentication, GPUs, bookings and audit responses."""

from datetime import UTC, datetime
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator, AwareDatetime, BeforeValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator,
)

Role = Literal["user", "admin"]
GPUStatus = Literal["active", "maintenance", "inactive"]
BookingStatus = Literal["pending", "approved", "rejected", "cancelled"]
TargetType = Literal["booking", "gpu"]


def _utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


def _parse_iso_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("an ISO 8601 datetime with a timezone is required")


UtcDateTime = Annotated[AwareDatetime, BeforeValidator(_parse_iso_datetime), AfterValidator(_utc)]
Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
GPUText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Purpose = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
DecisionReason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
PositiveID = Annotated[int, Field(gt=0)]


class LoginInput(BaseModel):
    username: Username
    password: Annotated[str, Field(min_length=1, repr=False)]


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Role


class GPUCreate(BaseModel):
    name: GPUText
    hostname: GPUText
    model: GPUText
    vram_gb: Annotated[int, Field(gt=0)]
    status: GPUStatus = "active"


class GPUUpdate(GPUCreate):
    status: GPUStatus = Field(...)


class GPUPublic(GPUCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: UtcDateTime


class BookingCreate(BaseModel):
    gpu_id: PositiveID
    start_at: UtcDateTime
    end_at: UtcDateTime
    purpose: Purpose

    @model_validator(mode="after")
    def check_time_order(self) -> Self:
        if self.start_at >= self.end_at:
            raise ValueError("end_at must be later than start_at")
        return self


class BookingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    gpu_id: int
    start_at: UtcDateTime
    end_at: UtcDateTime
    purpose: str
    status: BookingStatus
    created_at: UtcDateTime
    reviewed_by: int | None
    reviewed_at: UtcDateTime | None
    decision_reason: str | None


class AvailabilitySlot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    start_at: UtcDateTime
    end_at: UtcDateTime


class BookingDecision(BaseModel):
    decision_reason: DecisionReason | None = None


class AuditLogPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int
    action: str
    target_type: TargetType
    target_id: int
    detail: dict[str, Any]
    created_at: UtcDateTime
