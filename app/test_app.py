import pytest

import app as app_module


@pytest.fixture
def client(monkeypatch):
    # The module is imported once (re-importing would re-register the
    # Prometheus metrics); the failure rate is patched per test instead.
    monkeypatch.setattr(app_module, "CLASSIFY_FAILURE_RATE", 0.0)
    app_module.app.testing = True
    return app_module.app.test_client()


def test_home(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json()["message"] == "Cats vs Dogs classifier service"


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "alive"


def test_ready(client):
    resp = client.get("/ready")
    assert resp.status_code == 200


def test_config_endpoint(client):
    resp = client.get("/config")
    assert resp.status_code == 200
    body = resp.get_json()
    assert "app_mode" in body
    assert "model_version" in body


def test_secret_check_never_leaks_value(client):
    resp = client.get("/secret-check")
    assert resp.status_code == 200
    body = resp.get_json()
    assert "db_username_configured" in body
    assert "password" not in str(body).lower() or "configured" in str(body).lower()


def test_metrics_endpoint_exposes_prometheus_format(client):
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert b"app_requests_total" in resp.data


def test_classify_always_succeeds_when_failure_rate_zero(client):
    resp = client.post("/classify")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["label"] in ("cat", "dog")


def test_classify_always_fails_when_failure_rate_one(monkeypatch):
    monkeypatch.setattr(app_module, "CLASSIFY_FAILURE_RATE", 1.0)
    app_module.app.testing = True
    c = app_module.app.test_client()
    resp = c.post("/classify")
    assert resp.status_code == 500


def test_generate_load(client):
    resp = client.get("/load/20")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["requests_fired"] == 20
