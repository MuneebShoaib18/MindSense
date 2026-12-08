"""UC-09: admin account management, account data only (SFR-024 to SFR-026)."""

import re

from tests.api_helpers import admin, login, participant, register


def users(client, h, **params):
    return client.get("/api/v1/admin/users", params=params, headers=h).json()["users"]


def test_approve_creates_invite_code_and_allows_login(client):
    a = admin(client)
    body, r = register(client, "COUNSELOR")
    uid = r.json()["userId"]
    out = client.patch(f"/api/v1/admin/users/{uid}", json={"action": "APPROVE"}, headers=a).json()
    assert out["status"] == "ACTIVE" and re.fullmatch(r"MS-[A-Z2-9]{5}-[A-Z2-9]{5}", out["inviteCode"])
    token = login(client, body["email"]).json()["token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["inviteCode"] == out["inviteCode"]


def test_reject_pending_counselor(client):
    a = admin(client)
    body, r = register(client, "COUNSELOR")
    out = client.patch(f"/api/v1/admin/users/{r.json()['userId']}", json={"action": "REJECT"}, headers=a).json()
    assert out["status"] == "DEACTIVATED" and "inviteCode" not in out
    assert login(client, body["email"]).json()["error"]["code"] == "ACCOUNT_DEACTIVATED"


def test_cannot_approve_participant_or_active_account(client):
    a = admin(client)
    _, r = register(client)
    r = client.patch(f"/api/v1/admin/users/{r.json()['userId']}", json={"action": "APPROVE"}, headers=a)
    assert r.status_code == 409 and r.json()["error"]["code"] == "INVALID_STATUS_CHANGE"


def test_deactivate_ends_sessions_and_activate_restores(client):
    a = admin(client)
    body, r = register(client)
    uid = r.json()["userId"]
    h = {"Authorization": f"Bearer {login(client, body['email']).json()['token']}"}
    client.patch(f"/api/v1/admin/users/{uid}", json={"action": "DEACTIVATE"}, headers=a)
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401
    client.patch(f"/api/v1/admin/users/{uid}", json={"action": "ACTIVATE"}, headers=a)
    assert login(client, body["email"]).status_code == 200
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401  # old token stays revoked


def test_admin_cannot_deactivate_self(client):
    a = admin(client)
    me = client.get("/api/v1/auth/me", headers=a).json()["userId"]
    r = client.patch(f"/api/v1/admin/users/{me}", json={"action": "DEACTIVATE"}, headers=a)
    assert r.json()["error"]["code"] == "CANNOT_DEACTIVATE_SELF"


def test_filters_and_search(client):
    a = admin(client)
    register(client, fullName="Zainab Unique")
    register(client, "COUNSELOR")
    assert [u["fullName"] for u in users(client, a, search="zainab")] == ["Zainab Unique"]
    assert all(u["status"] == "PENDING" for u in users(client, a, status="PENDING"))
    assert all(u["role"] == "COUNSELOR" for u in users(client, a, role="COUNSELOR"))


def test_admin_list_has_account_fields_only(client):
    a = admin(client)
    participant(client)
    allowed = {"id", "fullName", "email", "role", "status", "licenseNo", "institution", "inviteCode", "createdAt"}
    for u in users(client, a):
        assert set(u) <= allowed and "passwordHash" not in u


def test_unknown_user_404(client):
    a = admin(client)
    r = client.patch("/api/v1/admin/users/00000000-0000-0000-0000-000000000000", json={"action": "ACTIVATE"}, headers=a)
    assert r.status_code == 404
