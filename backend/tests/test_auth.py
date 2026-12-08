"""UC-01 and UC-02: registration, login, logout and role guards (SFR-001, SFR-002, D-48)."""

import pytest

from tests.api_helpers import admin, auth, login, participant, register


def test_participant_registers_active_with_unshared_consent(client):
    body, r = register(client)
    assert r.status_code == 201 and r.json()["status"] == "ACTIVE"
    h = auth(login(client, body["email"]).json()["token"])
    c = client.get("/api/v1/privacy/consent", headers=h).json()
    assert c["isGranted"] is False and c["sharingEnabled"] is False and c["counselor"] is None


def test_counselor_registers_pending_and_cannot_log_in(client):
    body, r = register(client, "COUNSELOR")
    assert r.json()["status"] == "PENDING"
    r = login(client, body["email"])
    assert r.status_code == 403 and r.json()["error"]["code"] == "ACCOUNT_PENDING"


def test_counselor_needs_license_and_institution(client):
    _, r = register(client, "COUNSELOR", licenseNo=None)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_adults_only(client):
    _, r = register(client, isAdult=False)
    assert r.status_code == 422


@pytest.mark.parametrize("pw", ["short1", "nodigitsatall", "1234567890"])
def test_weak_password_is_a_field_error(client, pw):
    _, r = register(client, password=pw)
    assert r.status_code == 422
    assert any(f["field"] == "password" for f in r.json()["error"]["fields"])
    assert pw not in r.text  # submitted values are never echoed


def test_admin_cannot_self_register(client):
    _, r = register(client, role="ADMIN")
    assert r.status_code == 422


def test_duplicate_email_case_insensitive(client):
    body, _ = register(client)
    _, r = register(client, email=body["email"].upper())
    assert r.status_code == 409 and r.json()["error"]["code"] == "EMAIL_EXISTS"


def test_login_errors_are_generic(client):
    body, _ = register(client)
    wrong_pw = login(client, body["email"], "Wrong-password-1")
    no_user = login(client, "nobody@example.org")
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()


def test_login_returns_token_role_and_status(client):
    body, _ = register(client)
    r = login(client, body["email"].upper())
    assert r.status_code == 200
    assert r.json()["role"] == "PARTICIPANT" and r.json()["status"] == "ACTIVE" and r.json()["token"]


def test_protected_route_needs_valid_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    r = client.get("/api/v1/auth/me", headers=auth("not-a-jwt"))
    assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_logout_revokes_token(client):
    h = participant(client)
    assert client.get("/api/v1/auth/me", headers=h).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=h).status_code == 204
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401


def test_token_holds_no_personal_data(client):
    import jwt

    body, _ = register(client)
    token = login(client, body["email"]).json()["token"]
    payload = jwt.decode(token, options={"verify_signature": False})
    assert set(payload) == {"sub", "role", "ver", "iat", "exp"}


def test_role_guards(client):
    p = participant(client)
    a = admin(client)
    assert client.get("/api/v1/admin/users", headers=p).status_code == 403
    r = client.get("/api/v1/privacy/consent", headers=a)
    assert r.status_code == 403 and r.json()["error"]["code"] == "ACCESS_DENIED"
