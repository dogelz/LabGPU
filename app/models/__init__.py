"""The four persisted LabGPU entity types."""

from app.models.audit_log import AuditLog
from app.models.booking import Booking
from app.models.gpu import GPU
from app.models.user import User

__all__ = ["AuditLog", "Booking", "GPU", "User"]
