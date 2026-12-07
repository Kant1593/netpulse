# NetPulse

![CI](https://github.com/Kant1593/netpulse/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Multi--Stage-2496ED?logo=docker&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-Ubuntu%20%7C%20systemd-E95420?logo=ubuntu&logoColor=white)

**NetPulse** is an automated infrastructure and network monitoring platform built on Linux, Python (FastAPI), Docker, and GitHub Actions. It combines host-level self-healing probes (`Bash` + `systemd`) with a containerized multi-protocol monitoring control plane (`TCP`, `HTTP`, `DNS`, and Linux host metrics) backed by persistent SQLite storage and an automated CI/CD pipeline publishing to GitHub Container Registry (GHCR).

---

## Architecture Overview

NetPulse is structured into two operational layers and a CI/CD delivery pipeline:

| Layer | Components | Responsibility |
| :--- | :--- | :--- |
| **Host Auto-Recovery Agent (v0.1)** | `scripts/host_probe.sh`, `systemd` service & timer | Runs every 1 minute on Ubuntu Server to collect host/network metrics and auto-restart `nginx` after 3 consecutive failures. |
| **Monitoring Control Plane (v0.2)** | FastAPI (`app/main.py`), Prober Engine (`app/prober.py`), SQLite (`app/storage.py`) | Manages monitoring targets via REST API, executes on-demand TCP/HTTP/DNS probes, and exposes host telemetry. |
| **Container & Local Lab Stack (v0.3)** | Multi-stage `Dockerfile`, `docker-compose.yml` (`netpulse-net`) | Packages the API as a non-root container (`60.8 MB` content / `257 MB` disk) and runs cross-container probe tests against `nginx:alpine` and `redis:7-alpine`. |
| **CI/CD Pipeline (v0.3)** | `.github/workflows/ci.yml`, GHCR (`ghcr.io`) | Enforces `ruff` linting and 100% offline `pytest` execution on every push/PR, then builds and publishes container images on merge to `main`. |

---

## Development Methodology (Ticket-Driven Simulation)

Rather than following linear step-by-step tutorials, NetPulse was built through a **simulated ticket-driven engineering workflow** designed to mirror real-world infrastructure team practices across versioned milestones (`v0.1`–`v0.3`):

* **Scoped Tickets & Acceptance Criteria:** Each release was broken down into 3 incremental tickets (e.g., *Foundation & Host Metrics*, *Prober Engine*, *Multi-stage Docker*) with defined functional specs and verification gates before implementation.
* **Scaffolded Specifications with Independent Implementation:** Each ticket started from high-level interface specs and minimal skeleton files with open `TODO` placeholders—requiring independent implementation of core logic, error handling, unit tests, containerization, and CI/CD workflows, along with hands-on debugging.
* **Branch-per-Feature & PR Discipline:** Every milestone was executed on an isolated feature branch (`feat/v0.1-bash-probe`, `feat/v0.2-python-api`, `feat/v0.3-docker-cicd`) with atomic commits per ticket, verified against linters and tests, and merged into `main` via Pull Requests (#1–#3) using fast-forward sync (`pull.ff only`).

---

## Key Features

### v0.1 — Linux Host Probe & 3-Strikes Auto-Recovery
* **Host & Network Telemetry:** Collects Load Average (`/proc/loadavg`), RAM usage (`free -m`), Disk usage (`df -h /`), Default Gateway (`ip route`), open listening ports (`ss -H -tuln`), DNS query latency (`dig`), and HTTP status/latency (`curl -w`).
* **3-Strikes Failover Protection:** Tracks consecutive failures in `/var/tmp/netpulse_fail_count`. Upon reaching 3 failures, restarts `nginx` via `systemctl`, verifies recovery with `systemctl is-active --quiet` (`recovery_success` / `recovery_failed`), and resets the counter to prevent restart storms.
* **Structured Logging & Scheduling:** Uses strict Bash mode (`set -euo pipefail`), logs timestamped `INFO`/`WARN`/`CRITICAL` events to `/var/log/netpulse_probe.log`, and runs every minute via `systemd` (`Type=oneshot` + `OnUnitActiveSec=1min`).

### v0.2 — Python Control Plane API & Deterministic Test Suite
* **Multi-Protocol Prober (`app/prober.py`):** Measures millisecond latency with `time.perf_counter()` across TCP handshakes (`socket.create_connection`), HTTP health checks (`httpx.get`), deduplicated/sorted DNS lookups (`socket.getaddrinfo`), and host metrics (`psutil`).
* **Persistent Storage (`app/storage.py`):** SQLite CRUD backend supporting dynamic database paths via the `NETPULSE_DB_PATH` environment variable and nullable ports for HTTP/DNS targets.
* **Validated REST API (`app/main.py`):** FastAPI service using `lifespan` initialization and Pydantic validation (enforcing valid probe types, required ports for TCP, and port bounds `1–65535`).
* **100% Offline & Deterministic Testing (`tests/`):** Isolated `pytest` suite using `tmp_path` fixtures, `monkeypatch` dependency boundaries, `TestClient` lifespan fixtures, and `@pytest.mark.parametrize` for `422` validation coverage—zero external network calls and zero stray `.db` files.

### v0.3 — Containerization & GitHub Actions CI/CD
* **Optimized Non-Root Image:** Multi-stage `Dockerfile` (`python:3.12-slim`) separating build tools from runtime, executing as `appuser` with persistent SQLite volume mounting at `/data/netpulse.db`.
* **Multi-Container Networking:** `docker-compose.yml` orchestrates `netpulse-api`, `mock-web` (`nginx:alpine`), and `mock-cache` (`redis:7-alpine`) on an isolated custom bridge network (`netpulse-net`) for cross-container DNS, HTTP, and TCP probing.
* **Automated Delivery Pipeline:** Two-stage GitHub Actions workflow (`lint-and-test` -> `build-and-push`) that verifies `ruff` + `pytest` before publishing `ghcr.io/kant1593/netpulse:latest` on merges to `main`.

---

## Repository Structure

```text
netpulse/
├── .github/
│   └── workflows/
│       └── ci.yml                  # Lint, test, and build/push to GHCR
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI control plane & Pydantic schemas
│   ├── prober.py                   # TCP, HTTP, DNS, and host metrics prober
│   └── storage.py                  # SQLite CRUD & runtime DB path handling
├── scripts/
│   └── host_probe.sh               # Bash host/network probe & 3-strikes auto-recovery
├── systemd/
│   ├── netpulse-probe.service      # systemd oneshot unit
│   └── netpulse-probe.timer        # 1-minute recurring timer unit
├── tests/
│   ├── test_api.py                 # FastAPI endpoint & 422 validation tests
│   ├── test_prober.py              # Mocked TCP/HTTP/DNS prober unit tests
│   └── test_storage.py             # Isolated SQLite CRUD tests
├── .dockerignore
├── Dockerfile                      # Multi-stage build (non-root appuser)
├── docker-compose.yml              # API + mock-web (Nginx) + mock-cache (Redis)
├── requirements.txt                # Runtime dependencies
├── requirements-dev.txt            # Test and lint dependencies (pytest, ruff)
└── README.md
```

---

## Quick Start

### Option 1: Run from GitHub Container Registry (GHCR)

```bash
docker pull ghcr.io/kant1593/netpulse:latest
docker run -d \
  --name netpulse \
  -p 8000:8000 \
  -v netpulse_data:/data \
  ghcr.io/kant1593/netpulse:latest

curl -s [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
```

### Option 2: Run the Multi-Container Stack with Docker Compose

Starts `netpulse-api` alongside `mock-web` (`nginx:alpine`) and `mock-cache` (`redis:7-alpine`) on the `netpulse-net` bridge network:

```bash
git clone [https://github.com/Kant1593/netpulse.git](https://github.com/Kant1593/netpulse.git)
cd netpulse
docker compose up -d --build
```

Register and probe internal container targets via Docker DNS:

```bash
# Register HTTP target (mock-web) and TCP target (mock-cache)
curl -s -X POST [http://127.0.0.1:8000/targets](http://127.0.0.1:8000/targets) \
  -H "Content-Type: application/json" \
  -d '{"name":"mock-web","type":"http","address":"http://mock-web:80"}'

curl -s -X POST [http://127.0.0.1:8000/targets](http://127.0.0.1:8000/targets) \
  -H "Content-Type: application/json" \
  -d '{"name":"mock-cache","type":"tcp","address":"mock-cache","port":6379}'

# Probe all registered targets
curl -s [http://127.0.0.1:8000/targets/status](http://127.0.0.1:8000/targets/status)
```

### Option 3: Local Python Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Run quality checks and offline test suite
ruff check .
ruff format --check .
pytest -v

# Start local API server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive Swagger API documentation is available at `http://127.0.0.1:8000/docs`.

### Option 4: Install Host Probe & `systemd` Timer (Ubuntu Server)

```bash
chmod 755 scripts/host_probe.sh
sudo cp systemd/netpulse-probe.service systemd/netpulse-probe.timer /etc/systemd/system/
sudo chmod 644 /etc/systemd/system/netpulse-probe.service /etc/systemd/system/netpulse-probe.timer
sudo systemd-analyze verify /etc/systemd/system/netpulse-probe.service /etc/systemd/system/netpulse-probe.timer

sudo systemctl daemon-reload
sudo systemctl enable --now netpulse-probe.timer
systemctl list-timers --all | grep netpulse
```

---

## API Reference

| Method | Endpoint | Success Code | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` | `200` | API liveness check and local host metrics |
| `POST` | `/targets` | `201` | Register a new `tcp`, `http`, or `dns` target (`422` on invalid input) |
| `GET` | `/targets` | `200` | List all registered monitoring targets |
| `DELETE` | `/targets/{id}` | `204` | Delete a target by ID (`404` if not found) |
| `GET` | `/targets/status` | `200` | Execute probes across all targets and return `{"target": ..., "probe": ...}` items |
| `GET` | `/targets/{id}/status` | `200` | Execute an on-demand probe for a single target (`404` if not found) |

---

## Verification & Engineering Highlights

* **Fault Injection (v0.1):** Validated auto-recovery end-to-end by stopping `nginx` and confirming `systemd` restored service within 3–4 minutes. Injected a deliberately broken config in `/etc/nginx/conf.d/` to verify the `recovery_failed` alert path and prevent infinite restart loops before restoring via `nginx -t`.
* **Runtime DB Path Resolution (v0.2):** Resolved Python's import-time default argument evaluation trap in `app/storage.py` by using `db_path: str | None = None` and evaluating `DEFAULT_DB_PATH` at call time, enabling seamless `monkeypatch` test isolation and container volume configuration.
* **Container Hardening & Size Reduction (v0.3):** Eliminated build-time dependencies from the runtime layer via multi-stage builds (`60.8 MB` compressed content / `257 MB` disk usage), verified non-root execution (`whoami` -> `appuser`), and confirmed SQLite persistence across container teardown and recreation.

---

## Roadmap

* **v1.0 — Kubernetes, Observability & Performance Lab (Planned)**
  * Multi-replica Kubernetes manifests (`Deployment`, `Service`, `ConfigMap`) with liveness/readiness probes and resource limits.
  * OpenTelemetry instrumentation exporting probe latency and error-rate metrics to Prometheus and Grafana.
  * Fault-injection and root-cause analysis lab (`TROUBLESHOOTING.md`) covering simulated network latency (`tc netem`) and pod failure recovery.
