"""Helpers for API tests (the `client` fixture is in conftest.py)."""

import uuid

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import User

PASSWORD = "Str0ng-password"


def email() -> str:
    return f"{uuid.uuid4().hex[:10]}@example.org"


def register(client, role="PARTICIPANT", **over):
    body = {"fullName": "Test Person", "email": email(), "password": PASSWORD, "role": role, "isAdult": True}
    if role == "COUNSELOR":
        body |= {"licenseNo": "LIC-1", "institution": "COMSATS Wah"}
    body |= over
    return body, client.post("/api/v1/auth/register", json=body)


def login(client, mail, password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": mail, "password": password})


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def participant(client) -> dict:
    body, r = register(client)
    assert r.status_code == 201
    return auth(login(client, body["email"]).json()["token"])


def make_admin(mail=None) -> str:
    mail = mail or email()
    with SessionLocal() as db:
        db.add(
            User(full_name="Admin", email=mail, password_hash=hash_password(PASSWORD), role="ADMIN", status="ACTIVE")
        )
        db.commit()
    return mail


def admin(client) -> dict:
    return auth(login(client, make_admin()).json()["token"])


def approved_counselor(client, admin_headers) -> tuple[dict, str, str]:
    """Returns (headers, user id, invite code) for an ACTIVE counselor."""
    body, r = register(client, "COUNSELOR")
    uid = r.json()["userId"]
    code = client.patch(f"/api/v1/admin/users/{uid}", json={"action": "APPROVE"}, headers=admin_headers).json()[
        "inviteCode"
    ]
    return auth(login(client, body["email"]).json()["token"]), uid, code
