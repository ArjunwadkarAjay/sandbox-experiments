import json

import mlflow
import pandas as pd
import pytest
from mlflow import MlflowClient

from mlflow_learning.common import configure_tracking
from mlflow_learning.genai_lab import (
    DOCUMENTS, EVALUATION_DATA, REFUSAL, evaluation_counts, exact_match,
    keyword_coverage, make_agent, retrieve, run_lab,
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
    assert candidate["counts"]["prediction_error_rows"] == 0
    assert candidate["counts"]["scorers"]["exact_match"]["scored_rows"] == len(EVALUATION_DATA)
    assert "intentional_failure" in result
    assert json.loads((tmp_path / "outputs/genai_summary.json").read_text()) == result
    rows = json.loads((tmp_path / "outputs/genai_candidate_rows.json").read_text())
    assert len(rows) == len(EVALUATION_DATA)
    client = MlflowClient()
    assert client.get_run(candidate["run_id"]).info.status == "FINISHED"
    traces = client.search_traces(locations=[result["experiment_id"]], max_results=100)
    assert len(traces) >= 2 * len(EVALUATION_DATA)
    assert any(str(trace.info.state) == "ERROR" for trace in traces)


def test_evaluation_counts_exposes_missing_and_errored_scores():
    frame = pd.DataFrame({
        "outputs": ["answer", None],
        "exact_match/value": [True, None],
        "exact_match/error_message": [None, "scorer failed"],
        "keyword_coverage/value": [1.0, 0.0],
    })
    counts = evaluation_counts(frame, 2)
    assert counts["prediction_error_rows"] == 1
    assert counts["scorers"]["exact_match"] == {
        "scored_rows": 1, "unscored_rows": 1, "errored_rows": 1,
    }
    with pytest.raises(RuntimeError, match="no per-row"):
        evaluation_counts(None, 2)


def test_failed_prediction_does_not_inflate_score(tracking):
    @mlflow.trace
    def sometimes_fails(question):
        if question == "fail":
            raise RuntimeError("Simulated provider failure; no external call")
        return DOCUMENTS["tracing"]

    expected = {"answer": DOCUMENTS["tracing"], "required_terms": ["nested spans"]}
    with mlflow.start_run():
        result = mlflow.genai.evaluate(
            data=[{"inputs": {"question": question}, "expectations": expected} for question in ["tracing", "fail"]],
            predict_fn=sometimes_fails, scorers=[exact_match, keyword_coverage],
        )
    counts = evaluation_counts(result.result_df, 2)
    assert result.metrics["exact_match/mean"] == 0.5
    assert result.metrics["keyword_coverage/mean"] == 0.5
    assert counts["prediction_error_rows"] == 1
    assert counts["scorers"]["exact_match"]["scored_rows"] == 2
