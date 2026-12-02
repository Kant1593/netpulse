import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app
from app import prober


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(storage, "DEFAULT_DB_PATH", db_path)
    with TestClient(app) as client:
        yield client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "ok"
    assert "host" in body


def test_post_target_tcp(client):
    payload = {
        "name": "Local Nginx",
        "type": "tcp",
        "address": "127.0.0.1",
        "port": 80,
    }

    response = client.post("/targets", json=payload)
    assert response.status_code == 201

    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "Local Nginx"
    assert body["type"] == "tcp"
    assert body["address"] == "127.0.0.1"
    assert body["port"] == 80
    assert body["created_at"]


def test_post_target_http(client):
    payload = {
        "name": "google",
        "type": "http",
        "address": "https://google.com",
        "port": None,
    }

    response = client.post("/targets", json=payload)
    assert response.status_code == 201

    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "google"
    assert body["type"] == "http"
    assert body["address"] == "https://google.com"
    assert body["port"] is None
    assert body["created_at"]


def test_post_target_dns(client):
    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    response = client.post("/targets", json=payload)
    assert response.status_code == 201

    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "google"
    assert body["type"] == "dns"
    assert body["address"] == "google.com"
    assert body["port"] is None
    assert body["created_at"]


@pytest.mark.parametrize(
    "target_type, port",
    [
        ("ping", 80),
        ("tcp", None),
        ("tcp", 0),
        ("tcp", 90000),
    ],
)
def test_post_target_invalid(client, target_type, port):
    payload = {
        "name": "Invalid Target",
        "type": target_type,
        "address": "127.0.0.1",
        "port": port,
    }

    response = client.post("/targets", json=payload)
    assert response.status_code == 422


def test_get_target_success(client):
    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    client.post("/targets", json=payload)

    response = client.get("/targets")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1


def test_delete_target_success(client):
    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    target_id = client.post("/targets", json=payload).json()["id"]
    response = client.delete(f"/targets/{target_id}")
    assert response.status_code == 204


def test_delete_target_same_target(client):
    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    target_id = client.post("/targets", json=payload).json()["id"]

    response = client.delete(f"/targets/{target_id}")
    response = client.delete(f"/targets/{target_id}")
    assert response.status_code == 404


def test_delete_target_not_success(client):
    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    client.post("/targets", json=payload)

    response = client.delete(f"/targets/{50}")
    body = response.json()
    assert response.status_code == 404
    assert body["detail"] == "not found target_id"


def test_get_all_status(client, monkeypatch):
    def fake_probe_dns(*args, **kwargs):
        fakedata = {"ok": True, "ips": ["8.8.8.8"], "latency_ms": 0.2, "error": None}
        return fakedata

    def fake_probe_tcp(*args, **kwargs):
        fakedata = {"ok": True, "latency_ms": 0.1, "error": None}
        return fakedata

    monkeypatch.setattr(prober, "probe_tcp", fake_probe_tcp)
    monkeypatch.setattr(prober, "probe_dns", fake_probe_dns)

    payload1 = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }
    payload2 = {
        "name": "Local Nginx",
        "type": "tcp",
        "address": "127.0.0.1",
        "port": 80,
    }

    client.post("/targets", json=payload1)
    client.post("/targets", json=payload2)

    response = client.get("/targets/status")
    assert response.status_code == 200

    body = response.json()
    assert len(body) == 2

    assert body[0]["target"]["name"] == "google"
    assert body[0]["target"]["type"] == "dns"
    assert body[0]["probe"]["ok"] is True
    assert body[0]["probe"]["ips"] == ["8.8.8.8"]
    assert body[0]["probe"]["latency_ms"] == 0.2
    assert body[0]["probe"]["error"] is None

    assert body[1]["target"]["name"] == "Local Nginx"
    assert body[1]["target"]["type"] == "tcp"
    assert body[1]["probe"]["ok"] is True
    assert body[1]["probe"]["latency_ms"] == 0.1
    assert body[1]["probe"]["error"] is None


def test_get_status_not_found(client):
    response = client.get(f"/targets/{100}/status")
    assert response.status_code == 404


def test_get_status(client, monkeypatch):
    def fake_probe_dns(*args, **kwargs):
        fakedata = {"ok": True, "ips": ["8.8.8.8"], "latency_ms": 0.2, "error": None}
        return fakedata

    monkeypatch.setattr(prober, "probe_dns", fake_probe_dns)

    payload = {
        "name": "google",
        "type": "dns",
        "address": "google.com",
        "port": None,
    }

    target_id = client.post("/targets", json=payload).json()["id"]

    response = client.get(f"/targets/{target_id}/status")
    assert response.status_code == 200

    body = response.json()

    assert body["target"]["name"] == "google"
    assert body["target"]["type"] == "dns"
    assert body["probe"]["ok"] is True
    assert body["probe"]["ips"] == ["8.8.8.8"]
    assert body["probe"]["latency_ms"] == 0.2
    assert body["probe"]["error"] is None
