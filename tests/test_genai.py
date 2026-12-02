import json

import mlflow
import pytest
from mlflow import MlflowClient

from mlflow_learning.common import configure_tracking
from mlflow_learning.genai_lab import (
    DOCUMENTS, EVALUATION_DATA, REFUSAL, make_agent, retrieve, run_lab,
)


@pytest.fixture
def tracking(tmp_path):
    return configure_tracking(tmp_path / "tracking", "test-genai")


def test_retrieval_and_refusal(tracking):
    agent = make_agent()
    assert retrieve("Tracing?")[0]["id"] == "tracing"
    assert agent("What does tracing record?") == DOCUMENTS["tracing"]
    assert agent("Weather?") == REFUSAL


def test_intentional_failure_is_an_error_trace(tracking):
    with pytest.raises(RuntimeError, match="Intentional retrieval failure"):
        make_agent(fail_tool=True)("tracing")
    mlflow.flush_trace_async_logging()
    traces = MlflowClient().search_traces(locations=[tracking])
    assert any(str(trace.info.state) == "ERROR" for trace in traces)


def test_provider_validation_has_no_paid_call(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        make_agent(provider="openai", model="explicit-model")
    with pytest.raises(ValueError, match="provider"):
        make_agent(provider="unknown")
    with pytest.raises(ValueError, match="variant"):
        make_agent(variant="unknown")


def test_agent_works_without_an_active_span(tracking, monkeypatch):
    monkeypatch.setattr(mlflow, "get_current_active_span", lambda: None)
    assert make_agent()("What does tracing record?") == DOCUMENTS["tracing"]


def test_offline_evaluation_persists_metrics_rows_and_traces(tmp_path):
    result = run_lab(tmp_path / "tracking", tmp_path / "outputs", include_failure=True)
    baseline, candidate = result["evaluations"]
    assert baseline["metrics"]["exact_match/mean"] == 0
    assert candidate["metrics"]["exact_match/mean"] == 1
    assert candidate["metrics"]["keyword_coverage/mean"] == 1
    assert "intentional_failure" in result
    assert json.loads((tmp_path / "outputs/genai_summary.json").read_text()) == result
    rows = json.loads((tmp_path / "outputs/genai_candidate_rows.json").read_text())
    assert len(rows) == len(EVALUATION_DATA)
    client = MlflowClient()
    assert client.get_run(candidate["run_id"]).info.status == "FINISHED"
    traces = client.search_traces(locations=[result["experiment_id"]], max_results=100)
    assert len(traces) >= 2 * len(EVALUATION_DATA)
    assert any(str(trace.info.state) == "ERROR" for trace in traces)
