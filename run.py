import argparse
import time
import logging
import yaml
import json
import os
import sys
import numpy as np
import pandas as pd

def write_error_metrics(output_path, version, message):
    output = {
        "version": version,
        "status": "error",
        "error_message": message
    }
    try:
        with open(output_path, "w") as f:
            json.dump(output, f, indent=2)
    except Exception as e:
        logging.error(f"Failed to write error metrics: {e}")
    sys.exit(1)

def main():
    start_time = time.time()
    
    parser = argparse.ArgumentParser(description="Minimal MLOps batch job")
    parser.add_argument("--input", required=True, help="Input CSV data file")
    parser.add_argument("--config", required=True, help="Input YAML config file")
    parser.add_argument("--output", required=True, help="Output JSON metrics file")
    parser.add_argument("--log-file", required=True, help="Output log file")
    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        filename=args.log_file,
        filemode="w",
        format="%(asctime)s - %(levelname)s - %(message)s",
        level=logging.INFO
    )
    # Also log to stdout
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    console.setFormatter(formatter)
    logging.getLogger("").addHandler(console)

    logging.info("Job start timestamp: %s", time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(start_time)))

    # Step 1: Load + validate config
    version = "Unknown"
    try:
        if not os.path.exists(args.config):
            raise FileNotFoundError(f"Config file not found: {args.config}")
            
        with open(args.config, "r") as f:
            config = yaml.safe_load(f)
            
        if not isinstance(config, dict):
            raise ValueError("Config is not a valid YAML dictionary")
            
        required_keys = ["seed", "window", "version"]
        for k in required_keys:
            if k not in config:
                raise ValueError(f"Missing required config key: {k}")
                
        seed = int(config["seed"])
        window = int(config["window"])
        version = str(config["version"])
        
        np.random.seed(seed)
        logging.info(f"Config loaded and validated: seed={seed}, window={window}, version={version}")
    except Exception as e:
        logging.error(f"Config validation error: {e}")
        write_error_metrics(args.output, version, str(e))

    # Step 2: Load + validate dataset
    try:
        if not os.path.exists(args.input):
            raise FileNotFoundError(f"Input file not found: {args.input}")
            
        if os.path.getsize(args.input) == 0:
            raise ValueError(f"Input file is empty: {args.input}")
            
        try:
            import csv
            df = pd.read_csv(args.input, quoting=csv.QUOTE_NONE)
            # Remove literal double quotes that may wrap the column names
            df.columns = df.columns.str.replace('"', '')
        except Exception as e:
            raise ValueError(f"Invalid CSV format: {e}")
            
        if df.empty:
            raise ValueError("Dataset is empty (no rows)")
            
        if "close" not in df.columns:
            raise ValueError(f"Missing required column 'close' in dataset, columns found: {list(df.columns)}")
            
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        if df["close"].isnull().all():
            raise ValueError("Column 'close' does not contain numeric data")
            
        logging.info(f"Rows loaded: {len(df)}")
    except Exception as e:
        logging.error(f"Dataset validation error: {e}")
        write_error_metrics(args.output, version, str(e))

    # Step 3 & 4: Rolling mean and Signal generation
    try:
        logging.info("Computing rolling mean and generating signal...")
        # First window-1 rows will be NaN.
        # We will keep them. close > NaN will evaluate to False -> signal = 0.
        # This is valid and consistent behavior.
        rolling_mean = df["close"].rolling(window=window).mean()
        signal = (df["close"] > rolling_mean).astype(int)
        
        logging.info("Processing steps completed successfully.")
    except Exception as e:
        logging.error(f"Processing error: {e}")
        write_error_metrics(args.output, version, str(e))

    # Step 5: Metrics + timing
    try:
        rows_processed = len(df)
        signal_rate = float(signal.mean())
        latency_ms = int((time.time() - start_time) * 1000)
        
        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }
        
        # Output: metrics.json
        with open(args.output, "w") as f:
            json.dump(metrics, f, indent=2)
            
        # Print final metrics JSON to stdout (Docker requirement)
        print(json.dumps(metrics, indent=2))
        
        logging.info(f"Metrics summary: rows_processed={rows_processed}, signal_rate={signal_rate:.4f}, latency_ms={latency_ms}")
        logging.info("Job end + status: success")
    except Exception as e:
        logging.error(f"Metrics generation error: {e}")
        write_error_metrics(args.output, version, str(e))
        
if __name__ == "__main__":
    main()
