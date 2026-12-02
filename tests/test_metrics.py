import pytest

from mlflow_learning.genai_lab import exact_match, keyword_coverage, normalize
from mlflow_learning.ml_lab import classification_metrics, regression_metrics


def test_classification_perfect_predictions():
    result = classification_metrics([0, 1, 2], [0, 1, 2], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    assert result["accuracy"] == 1
    assert result["f1_macro"] == 1
    assert result["roc_auc_ovr_macro"] == 1
    assert result["log_loss"] == pytest.approx(0, abs=1e-12)


def test_regression_metrics():
    result = regression_metrics([1, 2, 3], [1, 2, 4])
    assert result["mae"] == pytest.approx(1 / 3)
    assert result["mse"] == pytest.approx(1 / 3)
    assert result["rmse"] == pytest.approx((1 / 3) ** 0.5)
    assert result["r2"] == pytest.approx(0.5)


def test_exact_match_ignores_case_and_punctuation():
    assert normalize(" Nested SPANS! ") == "nested spans"
    assert exact_match(outputs="Nested SPANS!", expectations={"answer": "nested spans"}) is True
    assert exact_match(outputs="spans", expectations={"answer": "nested spans"}) is False


def test_keyword_coverage_counts_whole_phrases():
    expected = {"required_terms": ["model", "nested spans"]}
    assert keyword_coverage(outputs="A model records nested spans.", expectations=expected) == 1
    assert keyword_coverage(outputs="A model.", expectations=expected) == 0.5
    assert keyword_coverage(outputs="modeling", expectations={"required_terms": ["model"]}) == 0


def test_empty_keyword_expectation_is_invalid():
    with pytest.raises(ValueError, match="at least one"):
        keyword_coverage(outputs="anything", expectations={"required_terms": []})


def test_missing_prediction_scores_zero():
    expected = {"answer": "nested spans", "required_terms": ["nested spans"]}
    assert exact_match(outputs=None, expectations=expected) is False
    assert keyword_coverage(outputs=None, expectations=expected) == 0
