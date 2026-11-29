from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator
from app import prober, storage
from contextlib import asynccontextmanager
from typing import Any, Literal


@asynccontextmanager
async def lifespan(app: FastAPI):
    storage.init_db()
    yield


app = FastAPI(lifespan=lifespan)


class TargetCreate(BaseModel):
    name: str
    type: Literal["tcp", "http", "dns"]
    address: str
    port: int | None = Field(default=None, ge=1, le=65535)

    @model_validator(mode="after")
    def validate_tcp_port(self) -> "TargetCreate":
        if self.type == "tcp" and self.port is None:
            raise ValueError("port is required when type is tcp")
        return self


def run_probe(target: dict[str, Any]) -> dict[str, Any]:
    if target["type"] == "tcp":
        dic = {
            "target": target,
            "probe": prober.probe_tcp(target["address"], target["port"]),
        }
    elif target["type"] == "http":
        dic = {"target": target, "probe": prober.probe_http(target["address"])}
    elif target["type"] == "dns":
        dic = {"target": target, "probe": prober.probe_dns(target["address"])}
    else:
        dic = {"target": target, "probe": {"ok": False, "error": "invalid target type"}}
    return dic


@app.get("/health")
def get_health():
    return {"status": "ok", "host": prober.get_host_metrics()}


@app.post("/targets", status_code=201)
def add_target(payload: TargetCreate):
    return storage.add_target(payload.name, payload.type, payload.address, payload.port)


@app.get("/targets")
def get_all_target():
    return storage.list_targets()


@app.delete("/targets/{target_id}", status_code=204)
def delete_target(target_id: int):
    if storage.delete_target(target_id):
        return None
    raise HTTPException(status_code=404, detail="not found target_id")


@app.get("/targets/status")
def get_all_target_status():
    all_targets = storage.list_targets()
    lis = []
    for target in all_targets:
        lis.append(run_probe(target))
    return lis


@app.get("/targets/{target_id}/status")
def get_target_status(target_id: int):
    target = storage.get_target(target_id)
    if target:
        return run_probe(target)
    raise HTTPException(status_code=404, detail="not found target_id")
