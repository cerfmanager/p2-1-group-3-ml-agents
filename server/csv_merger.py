import csv
import logging
import sqlite3
import sys
from pathlib import Path

<<<<<<< HEAD
FIELDS = ("epoch", "mean_reward", "mean_group_rewards", "ppo_beta", "ppo_epsilon", "ppo_lambda", "poca_strength", "poca_gamma", "simulation_runtime","cpu_usage","memory_usage")
=======
FIELDS = ("epoch", "mean_reward", "mean_group_rewards", "ppo_beta", "ppo_epsilon", "ppo_lambda", "poca_strength", "poca_gamma", "learning_rate", "simulation_runtime",) 
>>>>>>> c5fdbba8454c13fb092e6babe510c0b95769c5e7
INFO = ("run_id", "config_id", "hyperparameter", "value", "repetition","machine_id", "started_at", "completed_at",)

log = logging.getLogger(__name__)

def rebuild_csv(connection, uploads, output):
    uploads = Path(uploads)
    output = Path(output)
    runs = connection.execute("SELECT run_id, config_id, hyperparameter, value, repetition, machine_id, started_at, completed_at FROM completed_runs ORDER BY config_id, repetition, run_id").fetchall()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(INFO + FIELDS)
        for run in runs:
            path = uploads / f"{run[0]}.csv"
            with path.open(encoding="utf-8", newline="") as file:
                reader = csv.reader(file)
                next(reader, None)
                writer.writerows(list(run) + row for row in reader if row)

if __name__ == "__main__":
    database, uploads, output = sys.argv[1:4]
    with sqlite3.connect(f"{Path(database).resolve().as_uri()}?mode=ro", uri=True) as connection:
        rebuild_csv(connection, uploads, output)
        print("Rebuilt merged CSV")
