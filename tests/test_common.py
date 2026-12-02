import json

import mlflow

from mlflow_learning.common import configure_tracking, save_json


def test_tracking_is_local_and_reuses_experiment(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "https://unused.example.invalid")
    experiment = configure_tracking(tmp_path, "repeatable")
    assert configure_tracking(tmp_path, "repeatable") == experiment
    assert mlflow.get_tracking_uri() == f"sqlite:///{tmp_path / 'mlflow.db'}"


def test_json_creates_parent_directory(tmp_path):
    path = tmp_path / "nested/result.json"
    save_json(path, {"metric": 0.5})
    assert json.loads(path.read_text()) == {"metric": 0.5}
