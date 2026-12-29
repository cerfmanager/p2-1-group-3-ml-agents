import asyncio
import logging
import os
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

DATABASE_URL = "http://database.internal"
CSV_MERGER_URL = "http://csv-merger.internal"

SHARED_DIR = Path(os.environ.get("SHARED_DIR", "."))
UPLOAD_DIR = SHARED_DIR / "uploads"
MERGED_FILE = SHARED_DIR / "merged" / "merged.csv"


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("app.startup")


class ServiceNotAvailableError(Exception):
    pass


class WorkerRequest(BaseModel):
    machine_id: str


class CompleteRequest(WorkerRequest):
    # this is an ENTIRE csv
    result: str


class FailRequest(WorkerRequest):
    error: str | None = None


class ExperimentConfig(BaseModel):
    baseline: dict[str, float]
    hyperparameters: dict[str, list[float]]
    repetitions: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting server")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    async with httpx.AsyncClient(timeout=5.0) as client:
        for attempt in range(4):
            try:
                db = await client.get(f"{DATABASE_URL}/health")
                merger = await client.get(f"{CSV_MERGER_URL}/health")
                if db.status_code == 200 and merger.status_code == 200:
                    break
                last_error = f"db={db.status_code}, merger={merger.status_code}"
            except httpx.RequestError as exc:
                last_error = str(exc)

            if attempt == 3:
                raise ServiceNotAvailableError(last_error)
            await asyncio.sleep(1.0)

        logger.info("Services are connected and started")
        app.state.client = client
        yield

app = FastAPI(
    title="Communication Server",
    description="Central HTTP server for managing training runs",
    version="0.1.0",
    lifespan=lifespan,
)


async def call_database(method: str, path: str, **kwargs) -> httpx.Response:
    try:
        response = await app.state.client.request(method, f"{DATABASE_URL}{path}", **kwargs)
    except httpx.RequestError as exc:
        logger.error("DB manager unreachable: %s %s: %r", method, path, exc)
        raise HTTPException(503, "Database service unavailable")

    if response.is_success:
        return response

    logger.warning("DB manager returned %s for %s %s", response.status_code, method, path)
    if 400 <= response.status_code < 500:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError, TypeError):
            detail = response.text
        raise HTTPException(response.status_code, detail)
    raise HTTPException(502, "Database service error")


async def send_event(run_id: uuid.UUID, event: str, machine_id: str, **extra):
    await call_database(
        "POST",
        f"/runs/{run_id}/events",
        json={"event": event, "machine_id": machine_id, **extra},
    )
    logger.info("%s: %s from %s", run_id, event, machine_id)


def save_upload(run_id: uuid.UUID, content: str):
    temp = UPLOAD_DIR / f"{run_id}.{uuid.uuid4().hex}.tmp"
    try:
        with temp.open("w", encoding="utf-8", newline="") as f:
            f.write(content)
        temp.replace(UPLOAD_DIR / f"{run_id}.csv")
    finally:
        temp.unlink(missing_ok=True)


def generate_runs(config: ExperimentConfig) -> list[dict]:
    configurations = [("baseline", "baseline", 0.0)]
    for parameter, values in config.hyperparameters.items():
        if parameter not in config.baseline:
            raise HTTPException(422, f"Hyperparameter {parameter} has no baseline value")
        for value in values:
            
            if value != config.baseline[parameter]:
                configurations.append((f"{parameter}_{value:g}", parameter, value))

    return [
        {
            "run_id": str(uuid.uuid4()),
            "config_id": config_id,
            "hyperparameter": parameter,
            "value": value,
            "repetition": repetition,
        }
        for config_id, parameter, value in configurations
        for repetition in range(1, config.repetitions + 1)
    ]


@app.get("/health")
async def health():
    return {"OK":""}


@app.post("/runs/claim")
async def claim_run(worker: WorkerRequest):
    try:
        response = await call_database("POST", "/runs/claim", json=worker.model_dump())
    except HTTPException as exc:
        if exc.status_code == 404:
           
            raise HTTPException(404, "No runs available")
        raise
    run = response.json()
    logger.info("%s got run %s", worker.machine_id, run["run_id"])
    return run


@app.post("/runs/{run_id}/heartbeat")
async def heartbeat(run_id: uuid.UUID, worker: WorkerRequest):
    await call_database("POST", f"/runs/{run_id}/heartbeat", json=worker.model_dump())
    return {"OK": ""}


@app.post("/runs/{run_id}/complete")
async def complete_run(run_id: uuid.UUID, body: CompleteRequest):
    run = (await call_database("GET", f"/runs/{run_id}")).json()
    if run["machine_id"] != body.machine_id:
        raise HTTPException(409, f"Run {run_id} is not assigned to {body.machine_id}")
    if run["status"] == "completed":
        return {"OK": ""}
    if run["status"] != "running":
        raise HTTPException(409, f"Run {run_id} is not running")

    await asyncio.to_thread(save_upload, run_id, body.result)
    await send_event(run_id, "run.completed", body.machine_id)
    return {"OK": ""}


@app.post("/runs/{run_id}/fail")
async def fail_run(run_id: uuid.UUID, body: FailRequest):
    await send_event(run_id, "run.failed", body.machine_id, error=body.error)
    return {"OK": ""}


@app.post("/runs/{run_id}/release")
async def release_run(run_id: uuid.UUID, worker: WorkerRequest):
    await send_event(run_id, "run.released", worker.machine_id)
    return {"OK": ""}


@app.get("/runs")
async def get_runs(status: Literal["pending", "running", "completed", "failed"] | None = None):
    params = {"status": status} if status else {}
    return (await call_database("GET", "/runs", params=params)).json()


@app.post("/schedules", status_code=201)
async def create_schedule(config: ExperimentConfig):
    runs = generate_runs(config)
    response = await call_database("POST", "/schedules", json={"runs": runs})
    logger.info("Scheduled %d runs", len(runs))
    return response.json()


@app.get("/merged.csv")
def download_merged():
    try:
        file = MERGED_FILE.open("rb")
    except FileNotFoundError:
        raise HTTPException(404, "No merged CSV yet")

    
    def chunks():
        with file:
            remaining = os.fstat(file.fileno()).st_size
            while remaining > 0 and (chunk := file.read(min(65536, remaining))):
                remaining -= len(chunk)
                yield chunk

    return StreamingResponse(
        chunks(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="merged.csv"'},
    )
