"""UC-03: consent, invite-code linking, sharing toggle and account deletion (D-43, D-44, D-48)."""

import uuid

from sqlalchemy import text

from tests.api_helpers import admin, approved_counselor, participant
from tests.conftest import insert_result, make_session

C = "/api/v1/privacy/consent"


def grant(client, h):
    return client.put(C, json={"isGranted": True, "policyVersion": "1.0"}, headers=h)


def me_id(client, h) -> uuid.UUID:
    return uuid.UUID(client.get("/api/v1/auth/me", headers=h).json()["userId"])


def add_notification(engine, participant_id, counselor_id, status):
    with engine.begin() as conn:
        sid = make_session(conn, participant_id)
        return insert_result(
            conn,
            sid,
            notification_status=status,
            notification_reason=None,
            notified_counselor_id=counselor_id,
            notification_created_at=None,
        )


def note_state(engine, rid):
    with engine.connect() as conn:
        return conn.execute(
            text(
                "SELECT notification_status, notification_reason, notification_access_revoked_at "
                "FROM screening_results WHERE id = :i"
            ),
            {"i": rid},
        ).one()


def linked(client, sharing=True):
    """A participant with consent, linked to an approved counselor."""
    a = admin(client)
    ch, cid, code = approved_counselor(client, a)
    p = participant(client)
    grant(client, p)
    r = client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": sharing}, headers=p)
    assert r.status_code == 200
    return p, a, ch, uuid.UUID(cid), code


def test_consent_shows_escalation_policy(client):
    c = client.get(C, headers=participant(client)).json()
    assert "not monitored in real time" in c["escalationPolicy"]
    assert "No counselor or emergency team is automatically alerted to respond" in c["escalationPolicy"]
    assert c["currentPolicyVersion"] == "1.0"


def test_grant_requires_current_policy_version(client):
    p = participant(client)
    r = client.put(C, json={"isGranted": True, "policyVersion": "0.9"}, headers=p)
    assert r.status_code == 409 and r.json()["error"]["code"] == "POLICY_VERSION_MISMATCH"
    assert grant(client, p).json()["isGranted"] is True


def test_link_requires_consent(client):
    a = admin(client)
    _, _, code = approved_counselor(client, a)
    p = participant(client)
    r = client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": True}, headers=p)
    assert r.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_link_with_valid_code(client):
    p, *_ = linked(client)
    c = client.get(C, headers=p).json()
    assert c["sharingEnabled"] is True
    assert c["counselor"] == {"name": "Test Person", "institution": "COMSATS Wah", "available": True}


def test_invite_code_is_case_insensitive_and_invalid_codes_404(client):
    a = admin(client)
    _, _, code = approved_counselor(client, a)
    p = participant(client)
    grant(client, p)
    bad = client.post("/api/v1/privacy/link", json={"inviteCode": "MS-NOPE", "sharingEnabled": True}, headers=p)
    assert bad.status_code == 404 and bad.json()["error"]["code"] == "INVALID_INVITE_CODE"
    ok = client.post("/api/v1/privacy/link", json={"inviteCode": code.lower(), "sharingEnabled": False}, headers=p)
    assert ok.status_code == 200 and ok.json()["sharingEnabled"] is False


def test_deactivated_counselor_code_is_unavailable(client):
    a = admin(client)
    _, cid, code = approved_counselor(client, a)
    client.patch(f"/api/v1/admin/users/{cid}", json={"action": "DEACTIVATE"}, headers=a)
    p = participant(client)
    grant(client, p)
    r = client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": True}, headers=p)
    assert r.status_code == 409 and r.json()["error"]["code"] == "COUNSELOR_UNAVAILABLE"


def test_sharing_on_needs_linked_counselor(client):
    p = participant(client)
    grant(client, p)
    r = client.patch("/api/v1/privacy/sharing", json={"sharingEnabled": True}, headers=p)
    assert r.status_code == 409 and r.json()["error"]["code"] == "NO_COUNSELOR_LINKED"


def test_sharing_off_withdraws_unseen_and_marks_seen_revoked_d44(client, engine):
    p, _, _, cid, _ = linked(client)
    pid = me_id(client, p)
    unseen = add_notification(engine, pid, cid, "AWAITING_COUNSELOR")
    seen = add_notification(engine, pid, cid, "SEEN")
    client.patch("/api/v1/privacy/sharing", json={"sharingEnabled": False}, headers=p)
    assert note_state(engine, unseen)[:2] == ("WITHDRAWN", None)
    s = note_state(engine, seen)
    assert s[0] == "SEEN" and s[2] is not None

    # Turning sharing back on never resends: withdrawn stays withdrawn.
    assert client.patch("/api/v1/privacy/sharing", json={"sharingEnabled": True}, headers=p).json()["sharingEnabled"]
    assert note_state(engine, unseen)[0] == "WITHDRAWN"


def test_withdrawing_consent_stops_sharing(client, engine):
    p, _, _, cid, _ = linked(client)
    unseen = add_notification(engine, me_id(client, p), cid, "AWAITING_COUNSELOR")
    c = client.put(C, json={"isGranted": False, "policyVersion": "1.0"}, headers=p).json()
    assert c["isGranted"] is False and c["sharingEnabled"] is False
    assert note_state(engine, unseen)[0] == "WITHDRAWN"
    r = client.patch("/api/v1/privacy/sharing", json={"sharingEnabled": True}, headers=p)
    assert r.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_linking_new_counselor_withdraws_old_counselors_items(client, engine):
    p, a, _, old_cid, _ = linked(client)
    unseen = add_notification(engine, me_id(client, p), old_cid, "AWAITING_COUNSELOR")
    _, _, new_code = approved_counselor(client, a)
    client.post("/api/v1/privacy/link", json={"inviteCode": new_code, "sharingEnabled": True}, headers=p)
    assert note_state(engine, unseen)[0] == "WITHDRAWN"


def test_deactivating_counselor_makes_unseen_undeliverable(client, engine):
    p, a, _, cid, _ = linked(client)
    unseen = add_notification(engine, me_id(client, p), cid, "AWAITING_COUNSELOR")
    client.patch(f"/api/v1/admin/users/{cid}", json={"action": "DEACTIVATE"}, headers=a)
    assert note_state(engine, unseen)[:2] == ("UNDELIVERABLE", "COUNSELOR_UNAVAILABLE")
    assert client.get(C, headers=p).json()["counselor"]["available"] is False


def test_participant_deletion_cascades(client, engine):
    p, _, _, cid, _ = linked(client)
    pid = me_id(client, p)
    add_notification(engine, pid, cid, "AWAITING_COUNSELOR")
    assert client.request("DELETE", "/api/v1/account", json={"confirm": True}, headers=p).status_code == 204
    with engine.connect() as conn:
        for table, col in [("users", "id"), ("consents", "participant_id"), ("checkin_sessions", "participant_id")]:
            assert conn.execute(text(f"SELECT count(*) FROM {table} WHERE {col} = :p"), {"p": pid}).scalar() == 0


def test_counselor_deletion_unlinks_participants(client, engine):
    p, _, ch, cid, _ = linked(client)
    unseen = add_notification(engine, me_id(client, p), cid, "AWAITING_COUNSELOR")
    assert client.request("DELETE", "/api/v1/account", json={"confirm": True}, headers=ch).status_code == 204
    c = client.get(C, headers=p).json()
    assert c["counselor"] is None and c["sharingEnabled"] is False
    assert note_state(engine, unseen)[0] == "UNDELIVERABLE"


def test_deletion_needs_confirmation_and_admins_cannot(client):
    p = participant(client)
    assert client.request("DELETE", "/api/v1/account", json={"confirm": False}, headers=p).status_code == 422
    a = admin(client)
    r = client.request("DELETE", "/api/v1/account", json={"confirm": True}, headers=a)
    assert r.status_code == 409
