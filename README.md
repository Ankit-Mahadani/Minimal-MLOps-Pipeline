# MLOps Batch Job

A minimal reproducible MLOps batch job pipeline demonstrating robust data ingestion, computation, reporting, and deployment readiness mirroring a trading-signal script.

## Setup

1. Make sure you have python 3.9+ installed and `requirements.txt` executed using:
    ```bash
    pip install -r requirements.txt
    ```

2. Make sure the testing `data.csv` is populated in this root directory.

## Testing Locally

Run the pipeline using the command line syntax:
```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

If successful, the script will output the evaluated JSON directly to the console alongside writing the required files.

## Example metrics.json
```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4989,
  "latency_ms": 19,
  "seed": 42,
  "status": "success"
}
```

## Docker Running Instructions

A `Dockerfile` is provided for running this exact pipeline in a clean, isolated environment to ensure parity between test and production setups.

1. Build the target image:
    ```bash
    docker build -t mlops-task .
    ```
2. Execute the container:
    ```bash
    docker run --rm mlops-task
    ```

The container automatically consumes the packaged dependencies, configuration limits, and static datasets to produce an isolated, deterministic execution run terminating with success/error schemas printed gracefully.

## Expected Log Output
You will find lines tracing dataset ingestion, timing metrics, evaluation statistics, and status validations in `run.log`. Any exceptions automatically switch JSON emission to explicit error status formatting guaranteeing predictability regardless of exception states.
