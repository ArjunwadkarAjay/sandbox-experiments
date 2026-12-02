"""Shared local storage and output helpers."""

import json
import os
from pathlib import Path

# Keep the offline labs local and avoid optional telemetry network requests.
os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
os.environ.setdefault("MLFLOW_GENAI_EVAL_MAX_WORKERS", "1")

import mlflow
from mlflow import MlflowClient


def configure_tracking(data_dir: Path, experiment_name: str) -> str:
    """Use a local SQLite store, irrespective of inherited remote tracking settings."""
    root = data_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_registry_uri(mlflow.get_tracking_uri())
    client = MlflowClient()
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None:
        artifact_dir = root / "artifacts" / experiment_name
        experiment_id = client.create_experiment(
            experiment_name, artifact_location=artifact_dir.as_uri()
        )
    else:
        if experiment.lifecycle_stage != "active":
            raise ValueError(
                f"Experiment {experiment_name!r} is deleted. Restore it in MLflow "
                "or select a new --data-dir before rerunning the lab."
            )
        experiment_id = experiment.experiment_id
    mlflow.set_experiment(experiment_id=experiment_id)
    return experiment_id


def save_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
