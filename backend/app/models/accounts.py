"""Tables 1 and 2: users and consents.

- `users` holds participants, counselors and admins; the `role` column tells them apart.
- `consents` has exactly one row per participant. It holds the consent switch, the linked
  counselor and the sharing switch. Every counselor read is authorized from this table (D-07, D-18).
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, uuid_pk
from app.models.enums import AccountStatus, Role, check_in


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        check_in("role", Role, "role_valid"),
        check_in("status", AccountStatus, "status_valid"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)  # Argon2id, never plain text
    role: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    license_no: Mapped[str | None] = mapped_column(Text)  # counselors only
    institution: Mapped[str | None] = mapped_column(Text)  # counselors only
    invite_code: Mapped[str | None] = mapped_column(Text, unique=True)  # created on approval
    # Raised on logout (and deactivation); tokens carrying an older value are rejected (D-48).
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = created_at_col()


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[uuid.UUID] = uuid_pk()
    participant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    counselor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    policy_version: Mapped[str] = mapped_column(Text, nullable=False)
    is_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    sharing_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
