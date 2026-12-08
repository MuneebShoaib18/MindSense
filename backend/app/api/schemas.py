"""Request and response bodies. JSON uses camelCase (api_contract_v1); Python uses snake_case."""

import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


# ---- Auth (UC-01, UC-02) ----

PASSWORD_MIN = 10


class RegisterIn(CamelModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(max_length=128)
    role: Literal["PARTICIPANT", "COUNSELOR"]  # admins are never self-registered
    is_adult: bool
    license_no: str | None = Field(default=None, max_length=64)
    institution: str | None = Field(default=None, max_length=160)

    @field_validator("full_name", "license_no", "institution")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        return v.strip() if v is not None else v

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        # UC-01: a weak password gives a field error (D-48: 10+ characters with a letter and a digit).
        if len(v) < PASSWORD_MIN or not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError(f"Password must be at least {PASSWORD_MIN} characters and include a letter and a number.")
        return v

    @model_validator(mode="after")
    def _rules(self):
        if not self.full_name:
            raise ValueError("Full name is required.")
        if self.is_adult is not True:  # hard rule 5: adults only
            raise ValueError("You must confirm that you are 18 or older.")
        if self.role == "COUNSELOR" and not (self.license_no and self.institution):
            raise ValueError("Counselors must enter a license number and institution.")
        if self.role == "PARTICIPANT":
            self.license_no = self.institution = None
        return self


class RegisterOut(CamelModel):
    user_id: uuid.UUID
    status: str


class LoginIn(CamelModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class LoginOut(CamelModel):
    token: str
    role: str
    status: str


class MeOut(CamelModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    status: str
    invite_code: str | None = None  # counselors only: the code they give to participants


# ---- Privacy (UC-03) ----


class ConsentIn(CamelModel):
    is_granted: bool
    policy_version: str = Field(min_length=1, max_length=20)


class LinkIn(CamelModel):
    invite_code: str = Field(min_length=1, max_length=64)
    sharing_enabled: bool


class SharingIn(CamelModel):
    sharing_enabled: bool


class CounselorSummary(CamelModel):
    name: str
    institution: str | None
    available: bool


class ConsentOut(CamelModel):
    is_granted: bool
    policy_version: str
    current_policy_version: str
    sharing_enabled: bool
    counselor: CounselorSummary | None
    escalation_policy: str


class DeleteAccountIn(CamelModel):
    confirm: bool


# ---- Admin (UC-09): account data only ----


class AdminUserOut(CamelModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: str
    status: str
    license_no: str | None = None
    institution: str | None = None
    invite_code: str | None = None
    created_at: datetime


class AdminUsersOut(CamelModel):
    users: list[AdminUserOut]


class AdminActionIn(CamelModel):
    action: Literal["APPROVE", "REJECT", "ACTIVATE", "DEACTIVATE"]
