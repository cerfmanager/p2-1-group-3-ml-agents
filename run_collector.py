#Running this thing:
#python run_collector.py --server-url "<the url>" --machine-id "<your machine id>" --env "Path to DungeonEscape"

# requires installing httpx




# Imports
import argparse
import logging
import math
import re
import subprocess
import sys
import time
from pathlib import Path
import httpx # Install through pip

# Repository root
root = Path(__file__).resolve().parent

# Wait time between request attempts
poll_interval = 15

# Hyperparameter to command-line flags mapping
generator_flags = {
    "beta": "--beta",
    "epsilon": "--epsilon",
    "lambd": "--lambda",
    "strength": "--strength",
    "gamma": "--gamma",
    "baseline": "--baseline",
    "learning_rate": "--learning_rate",
}

# Requesting a run from the server
def get_run(client, machine_id):
    # GET request
    response = client.get(f"/get_run/{machine_id}")

    # Handling 404 response (no available runs))
    if response.status_code == 404 and response.json().get("detail") == "No runs available":
        return None

    # Raise error for for any other unsuccessful response
    response.raise_for_status()

    # Returning the run data for the yaml generation and training
    return response.json()

# Generating runs
def generate_yaml(run):
    # Reading name of hyperparameter to change and its value
    parameter = run["hyperparameter"]
    value = run["value"]

    # Converting to float and checking validity (NaN,infinities?)
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"Invalid hyperparameter value: {value}")

    # Run "yaml_generator.py", passing the parameter changes (as strings), setting the processe's working directory to the root and  checking if the generator exists with a non-zero code (error)
    subprocess.run(
        [sys.executable, "yaml_generator.py", generator_flags[parameter], str(value)],
        cwd = root,
        check = True,
    )

    # Path where yaml file will be written to by the generator
    config = root/"yamls"/f"DungeonEscape_{parameter}_{value}.yaml"
    if not config.is_file():
        raise FileNotFoundError(f"Generator did not create {config}")
    return config

# Training on generated run
def train(run_id, config, unity_build):
    # Command to start training with the logger recording data
    command = [sys.executable, "Data_logger.py", str(config), "--run-id", run_id]

    # Checking if unity build exists
    if unity_build:
        command.extend(["--env", str(unity_build)])
        command.extend(["--num-envs", "4"])

    # Handling cleanup and interrupts (^C) for the trainer and passing the interrupt on (raise)
    with subprocess.Popen(command, cwd = root) as trainer:
        try:
            return_code = trainer.wait()
        except KeyboardInterrupt:
            # Safely close trainer (waiting 5 seconds), force terminate if it runs after that (test extensively)
            try:
                trainer.wait(timeout = 5)
            except subprocess.TimeoutExpired:
                trainer.kill()
            raise

    # Passing any non-zero (error) codes from the logger
    if return_code:
        raise subprocess.CalledProcessError(return_code, command)

    # Returning the csv with the collected data
    return root/"results"/run_id/"DungeonEscape"/"training_data.csv"

# Sending result csv to server
def send_results(client, run_id, csv):
    # Reading CSV into payload
    with csv.open(encoding = "utf-8", newline = "") as file:
        payload = {"run_id": run_id, "status": "completed", "result": file.read()}

    # Retry loop
    while True:
        try:
            # POST request with raise_for_status for exceptions
            client.post("/complete_run/", json = payload).raise_for_status()
            return

        # Handling exceptions
        except httpx.HTTPStatusError as error:
            status = error.response.status_code

            # Checking whether to skip retries
            if status < 500 and status not in (408, 429):
                raise
            logging.warning("Upload for %s returned HTTP %s. Retrying...", run_id, status)
        except httpx.TransportError as error:
            logging.warning("Upload for %s failed. Retrying... (%s)", run_id, error)

        # Waiting for 5 seconds before retrying
        time.sleep(poll_interval)


def release_run(client, run_id):
    try:
        client.post(f"/release_run/{run_id}").raise_for_status()
        logging.info("Released run %s back to pending", run_id)
    except httpx.HTTPError as error:
        logging.error("Couldn't release run %s: %r", run_id, error)

# Main worker loop, requests runs from server, uses generator and trainer, sends back results
def collect_runs(server_url, machine_id, unity_build):
    # Creating client
    with httpx.Client(base_url = server_url, timeout = 15) as client:

        # Keep running until interrupted (^C)
        while True:
            run_id = None
            trained = False
            try:
                # Requesting run
                run = get_run(client, machine_id)
                if run is not None:
                    run_id = run["run_id"]

                    # Handling invalid run id
                    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
                        raise ValueError(f"Invalid run_id: {run_id!r}")

                    logging.info("Starting run (%s)", run_id)

                    # Generate .yaml for the run
                    config = generate_yaml(run)

                    # Training and generating csv file
                    csv = train(run_id, config, unity_build)
                    trained = True

                    # Send results to server
                    send_results(client, run_id, csv)
                    logging.info("Uploaded run %s", run_id)
                    continue

            # Interrupted (^C) before the run finished: give it back to the server, then keep interrupting
            except KeyboardInterrupt:
                if run_id and not trained:
                    release_run(client, run_id)
                raise

            # Handling chaos
            except (httpx.HTTPError, KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
                logging.error("%s: %r", run_id or "Couldn't request run", error)
                # Training/generation failed, so the run would stay "running" forever otherwise
                if run_id and not trained:
                    release_run(client, run_id)

            time.sleep(poll_interval)


def main():
    parser = argparse.ArgumentParser(description = "Collects runs from a server, generates yaml files, trains and sends back results")

    # Requiring server url and machine id, DungeonEscape environment is optional
    parser.add_argument("--server-url", required = True)
    parser.add_argument("--machine-id", required = True)
    parser.add_argument("--env", type = Path)


    args = parser.parse_args()

    # Handling incorrect machine id
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.machine_id):
        parser.error("incorrect machine_id")

    unity_build = args.env.expanduser().resolve() if args.env else None

    if unity_build and not unity_build.exists():
        parser.error("Unity build doesn't exist")

    # Handling missing files
    for filename in ("yaml_generator.py", "Data_logger.py"):
        if not (root / filename).is_file():
            parser.error(f"Missing files {filename}")

    # Showing INFO messages (only text)
    logging.basicConfig(level = logging.INFO, format = "%(message)s")

    # Hide httpx's "HTTP Request: GET ..." line on every poll
    logging.getLogger("httpx").setLevel(logging.WARNING)

    collect_runs(args.server_url, args.machine_id, unity_build)


# Interupt by ^c
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logging.info("Interrupted")
