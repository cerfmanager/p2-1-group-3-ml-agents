import json
import os
import logging
import sqlite3 as sql
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from csv_merger import rebuild_csv


DATABASE_NAME = "database/runs.db"
SCHEMA_NAME = "database/schema.sql"
UPLOAD_DIR = "uploads_2"
CONFIG_NAME = "experiment_config.json"
MERGED_FILE = "merged/merged2.csv"
os.makedirs(UPLOAD_DIR, exist_ok=True)

logger = logging.getLogger(__name__)
logging.basicConfig(filename="serv.log", level=logging.INFO)
logger.info("Logging started")



db_connection: sql.Connection|None = None
cursor: sql.Cursor|None = None

from fastapi import FastAPI, HTTPException



HEARTBEAT_TIMEOUT = timedelta(seconds=60)
RUN_TRANSITIONS = {
    "run.started": ("assigned", "running"),
    "run.completed": ("running", "completed"),
    "run.failed": ("running", "failed"),
}

@dataclass
class RunState:
    run_id: str
    config_id: str
    machine_id: str
    hyperparameter: str|None
    value: float|None
    repetition: int
    status: str = "pending"


@dataclass
class RunResponse:
    run_id: str
    status: str
    #this is an ENTIRE csv
    result: str

@dataclass
class database_fill:
    file_name:str


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_connection, cursor
    logger.info("Starting server")
    try:
        os.makedirs(os.path.dirname(DATABASE_NAME), exist_ok=True)
        is_new = not os.path.exists(DATABASE_NAME)
        db_connection = sql.connect(DATABASE_NAME)
        cursor = db_connection.cursor()
        if is_new:
            with open(SCHEMA_NAME) as f:
                cursor.executescript(f.read())
        logger.info("Connected to database")
        #generate and insert runs if database is empty
        populate_pending_runs(CONFIG_NAME)
    except sql.OperationalError:
        logger.exception("Failed to connect to database")

    yield

    if cursor is not None:
        cursor.close()
    if db_connection is not None:
        db_connection.close()
    logger.info("Disconnected from database")
    logger.info("Stopping server")

app = FastAPI(
    title="Communication Server",
    description="Central HTTP server for managing training runs",
    version="0.1.0",
    lifespan=lifespan,
)






@app.get("/health")
def health_check():
    return {"status": "ok"}



@app.get("/get_run/{machine_id}",response_model=RunState)
async def get_run(machine_id: str):

    run_state =  await get_top_run_set_machine_id(machine_id)

    logger.info(f"{machine_id} got run {run_state.run_id}")

    await move_to_table_by_run_id(run_state.run_id,"pending_runs","running_runs")

    cursor.execute("""
                   UPDATE running_runs
                   SET started_at = ?
                   WHERE run_id = ?
                   """, (datetime.now(timezone.utc).isoformat(), run_state.run_id))
    db_connection.commit()

    return run_state


@app.post("/complete_run/")
async def complete_run(run: RunResponse):
    path =  os.path.join(UPLOAD_DIR, f"{run.run_id}.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(run.result)

    cursor.execute("""
    SELECT started_at from running_runs WHERE run_id = ?
    """, (run.run_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(404, f"Run {run.run_id} is not running")
    start_time = row[0]

    time = datetime.now().isoformat()

    await move_to_table_by_run_id(run.run_id,"running_runs","completed_runs")

    cursor.execute("""
                   UPDATE completed_runs
                   SET
                       started_at=?,
                       completed_at=?
                   WHERE run_id = ?
                   """, ( start_time,time, run.run_id))
    db_connection.commit()
    try:
        rebuild_csv(db_connection, UPLOAD_DIR, MERGED_FILE)
    except Exception:
        logger.exception("Rebuilding CSV failed")

    logger.info(f"{run.run_id} completed !")

    return {"OK":""}


@app.post("/release_run/{run_id}")
async def release_run(run_id: str):
    cursor.execute("SELECT 1 FROM running_runs WHERE run_id = ?", (run_id,))
    if cursor.fetchone() is None:
        raise HTTPException(404, f"Run {run_id} is not running")

    await move_to_table_by_run_id(run_id, "running_runs", "pending_runs")


    cursor.execute("UPDATE pending_runs SET machine_id = NULL WHERE run_id = ?", (run_id,))
    db_connection.commit()

    logger.info(f"{run_id} released back to pending")
    return {"OK": ""}


@app.get("/all_runs/",response_model=list[RunState])
async def get_all_runs():
    run_list = []



    cursor.execute("""
        SELECT * FROM all_runs;
        """)

    rows = cursor.fetchall()

    runlist = [RunState(
        run_id=row[0],
        config_id=row[1],
        machine_id=row[2],
        repetition=row[3],
        hyperparameter=row[4],
        value=row[5],
        status=row[6],
    ) for row in rows]

    return runlist

@app.post("/database/fill")
async def filldb(config_name:database_fill):

    try:
        fill_table(config_name.file_name)
    except OSError :
        raise HTTPException(500,"file not found")

    except sql.OperationalError:
        raise HTTPException(500,"database error")
    return {"OK":""}





async def get_top_run_set_machine_id(machine_id: str):
    cursor.execute("""
    SELECT * FROM pending_runs LIMIT 1;
    """)
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(404, "No pending runs")
    run = RunState(
        run_id=row[0],
        config_id=row[1],
        machine_id=machine_id,
        repetition=row[3],
        hyperparameter=row[4],
        value=row[5],
    )

    time = datetime.now()

    ## update the field
    cursor.execute("""
    UPDATE pending_runs SET machine_id=? WHERE run_id=?
    """, (machine_id, run.run_id))
    db_connection.commit()

    return run


async def move_to_table_by_run_id(run_id,from_table,to_table):
    #get the row how it currently is
    cursor.execute(f"""
    SELECT * FROM {from_table} WHERE run_id=?;
    """,(run_id,))
    row = cursor.fetchone()

    #add it to the other table
    cursor.execute(f"""
    INSERT INTO {to_table} (run_id, config_id, machine_id,repetition,hyperparameter,value) VALUES (?,?,?,?,?,?);
    """,(row[0],row[1],row[2],row[3],row[4],row[5]))

    #remove it from the first table
    cursor.execute(f"""
    DELETE FROM {from_table} WHERE run_id=?;
    """,(run_id,))
    db_connection.commit()

def generate_configs(config):
    baseline = config["baseline"]
    hyperparameters = config["hyperparameters"]
    #start with baseline config
    configurations = [("baseline", "baseline", 0.0 )]

    for parameter, values in hyperparameters.items():
        for value in values:
            #skip baseline since its already included
            if value == baseline[parameter]:
                continue
            #rest of the configs
            config_id = f"{parameter}_{value:g}"
            configurations.append((config_id, parameter, value))
    return configurations

def populate_pending_runs(config):
    #read experiment configs

    cursor.execute("SELECT COUNT(*) FROM all_runs")
    existing_runs = cursor.fetchone()[0]
    if existing_runs>0:
        logger.info("Runs already exist. Skipping populations")
        return
    fill_table(config)




#TODO this is god awful and ugly but it works for now. I will refactor this later
def fill_table(config):
    with open(config, "r", encoding='utf-8') as config_file:
        experiment_config=json.load(config_file)

    configurations = generate_configs(experiment_config)
    repetitions = experiment_config["repetitions"]
    runs=[]
    for config_id, hyperparameter, value in configurations:
        for repetition in range(1, repetitions+1):
            run_id = str(uuid.uuid4())
            runs.append((run_id, config_id, None, repetition, hyperparameter, value))

    #insert into table
    cursor.executemany("""
        INSERT INTO pending_runs (
            run_id, config_id, machine_id, repetition, hyperparameter, value
        ) VALUES (?, ?, ?, ?, ?, ?)""", runs)
    db_connection.commit()
    logger.info(f"Generated {len(configurations)} configurations")
    logger.info(f"Inserted {len(runs)} pending runs")
