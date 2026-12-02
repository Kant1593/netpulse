import socket
import time
from typing import Any

import httpx
import psutil


def get_host_metrics() -> dict[str, Any]:
    """Collect local Linux host resource metrics."""
    load_1m, load_5m, load_15m = psutil.getloadavg()
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "load_avg": {
            "1m": round(load_1m, 2),
            "5m": round(load_5m, 2),
            "15m": round(load_15m, 2),
        },
        "memory_percent": mem.percent,
        "disk_percent": disk.percent,
    }


def probe_tcp(host: str, port: int, timeout: float = 3.0) -> dict[str, Any]:
    """Measure TCP handshake connectivity and latency in milliseconds."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return {"ok": True, "latency_ms": latency_ms, "error": None}
    except (socket.timeout, OSError) as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {"ok": False, "latency_ms": latency_ms, "error": str(exc)}


def probe_http(url: str, timeout: float = 3.0) -> dict[str, Any]:
    """Measure HTTP response status code and latency in milliseconds."""
    start = time.perf_counter()
    try:
        stat = httpx.get(url=url, timeout=timeout, follow_redirects=True)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "ok": 200 <= stat.status_code < 400,
            "status_code": stat.status_code,
            "latency_ms": latency_ms,
            "error": None,
        }
    except httpx.RequestError as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "ok": False,
            "status_code": None,
            "latency_ms": latency_ms,
            "error": str(exc),
        }


def probe_dns(domain: str) -> dict[str, Any]:
    """Resolve domain name to IPv4 addresses and measure lookup latency."""
    start = time.perf_counter()
    try:
        infos = socket.getaddrinfo(domain, None, socket.AF_INET)
        ips = set()
        for info in infos:
            ips.add(info[4][0])
        ips = sorted(ips)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {"ok": True, "ips": ips, "latency_ms": latency_ms, "error": None}
    except socket.gaierror as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {"ok": False, "ips": [], "latency_ms": latency_ms, "error": str(exc)}
