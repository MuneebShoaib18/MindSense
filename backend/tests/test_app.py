"""API, worker and security plumbing."""

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.main import app
from app.worker.celery_app import celery_app
from app.worker.tasks import ping


def test_health_endpoint(engine):
    r = TestClient(app).get("/api/v1/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "database": "ok"}


def test_worker_task_reaches_database(engine):
    assert ping.apply().get() == {"worker": "ok", "database": "ok"}


def test_celery_reliability_settings_d36():
    c = celery_app.conf
    assert c.task_acks_late and c.task_reject_on_worker_lost and c.task_ignore_result
    assert c.worker_prefetch_multiplier == 1
    assert c.beat_schedule["delete-expired-audio-hourly"]["schedule"] == 3600.0


def test_password_hashing_is_argon2id():
    h = hash_password("correct horse battery staple")
    assert h.startswith("$argon2id$")
    assert verify_password("correct horse battery staple", h)
    assert not verify_password("wrong", h)


def test_safety_texts_d46():
    s = get_settings()
    assert "not monitored in real time" in s.not_monitored_text
    assert "No counselor or emergency team is automatically alerted" in s.not_monitored_text
    assert "1122" in s.not_monitored_text
    assert "not a medical diagnosis" in s.disclaimer_text


def test_jwt_key_falls_back_to_random_when_missing_or_short(monkeypatch, tmp_path):
    from app.core import tokens

    key_file = tmp_path / "jwt_secret"
    key_file.write_text("﻿" + "k" * 40 + "\r\n", encoding="utf-8")  # Windows BOM and line ending
    for secret, expect in [(None, "k" * 40), ("short", None), (None, None)]:
        if expect is None and secret is None:
            key_file.unlink()
        monkeypatch.setattr(get_settings(), "jwt_secret", secret)
        monkeypatch.setattr(get_settings(), "jwt_secret_file", str(key_file))
        tokens._secret.cache_clear()
        key = tokens._secret()
        assert key == expect if expect else len(key) >= 32
    tokens._secret.cache_clear()
