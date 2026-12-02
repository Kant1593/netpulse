import app.prober as prober

import socket
import httpx


def test_get_host_metrics():
    stat = prober.get_host_metrics()
    assert isinstance(stat, dict)
    assert isinstance(stat["cpu_percent"], float)
    assert isinstance(stat["load_avg"], dict)
    assert isinstance(stat["load_avg"]["1m"], float)
    assert isinstance(stat["memory_percent"], float)
    assert isinstance(stat["disk_percent"], float)


def test_get_probe_tcp(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            pass

    def fake_create_connection(*args, **kwargs):
        return FakeSocket()

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)
    result = prober.probe_tcp("192.168.0.1", 80)
    assert result["ok"] is True
    assert result["error"] is None
    assert result["latency_ms"] >= 0


def test_probe_tcp_failure(monkeypatch):
    def fake_create_connection(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)

    result = prober.probe_tcp("192.168.0.1", 80)

    assert result["ok"] is False
    assert result["error"] is not None


def test_get_probe_http_200(monkeypatch):
    class Fakeurl:
        def __init__(self):
            self.status_code = 200

    def fake_get(*args, **kwargs):
        return Fakeurl()

    monkeypatch.setattr(httpx, "get", fake_get)
    result = prober.probe_http("https://this-domain-does-not-exist.invalid")

    assert result["ok"] is True
    assert result["status_code"] == 200
    assert result["latency_ms"] >= 0
    assert result["error"] is None


def test_get_probe_http_404(monkeypatch):
    class Fakeurl:
        def __init__(self):
            self.status_code = 404

    def fake_get(*args, **kwargs):
        return Fakeurl()

    monkeypatch.setattr(httpx, "get", fake_get)
    result = prober.probe_http("https://this-domain-does-not-exist.invalid")

    assert result["ok"] is False
    assert result["status_code"] == 404
    assert result["latency_ms"] >= 0
    assert result["error"] is None


def test_get_probe_http_failure(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.RequestError("network error")

    monkeypatch.setattr(httpx, "get", fake_get)
    result = prober.probe_http("https://this-domain-does-not-exist.invalid")

    assert result["ok"] is False
    assert result["status_code"] is None
    assert result["latency_ms"] >= 0
    assert result["error"] == "network error"


def test_get_probe_dns(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        fakedata = [
            [(), (), (), (), ("1.1.1.1", 0)],
            [(), (), (), (), ("1.1.1.1", 0)],
            [(), (), (), (), ("1.1.1.1", 0)],
        ]
        return fakedata

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    result = prober.probe_dns("noexist")

    assert result["ok"] is True
    assert result["ips"] == ["1.1.1.1"]
    assert result["latency_ms"] >= 0
    assert result["error"] is None


def test_probe_dns_deduplicates_ips(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        fakedata = [
            [(), (), (), (), ("142.250.66.142", 0)],
            [(), (), (), (), ("1.1.1.1", 0)],
            [(), (), (), (), ("8.8.8.8", 0)],
        ]
        return fakedata

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    result = prober.probe_dns("noexist")

    assert result["ok"] is True
    assert result["ips"] == ["1.1.1.1", "142.250.66.142", "8.8.8.8"]
    assert result["latency_ms"] >= 0
    assert result["error"] is None


def test_get_probe_dns_failure(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        raise socket.gaierror("Temporary failure in name resolution")

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    result = prober.probe_dns("noexist")

    assert result["ok"] is False
    assert result["ips"] == []
    assert result["latency_ms"] >= 0
    assert result["error"] == "Temporary failure in name resolution"
