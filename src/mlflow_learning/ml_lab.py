"""Compare simple baselines with trained models on held-out local datasets."""

import argparse
from pathlib import Path

from mlflow_learning.common import configure_tracking, save_json

import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature
from sklearn.datasets import load_diabetes, load_wine
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    log_loss,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42


def classification_metrics(targets, predictions, probabilities) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(targets, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(targets, predictions)),
        "precision_macro": float(precision_score(targets, predictions, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(targets, predictions, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(targets, predictions, average="macro", zero_division=0)),
        "log_loss": float(log_loss(targets, probabilities)),
        "roc_auc_ovr_macro": float(roc_auc_score(targets, probabilities, multi_class="ovr", average="macro")),
    }


def regression_metrics(targets, predictions) -> dict[str, float]:
    mse = float(mean_squared_error(targets, predictions))
    return {
        "mae": float(mean_absolute_error(targets, predictions)),
        "mse": mse,
        "rmse": mse ** 0.5,
        "r2": float(r2_score(targets, predictions)),
    }


@mlflow.trace(name="sklearn_inference", span_type="TOOL")
def predict(model, features):
    return model.predict(features)


def run_lab(data_dir: Path, output_dir: Path) -> dict:
    experiment_id = configure_tracking(data_dir, "mlflow-learning-ml")
    results = {"experiment_id": experiment_id, "seed": SEED, "runs": []}
    tasks = [
        ("classification", load_wine(as_frame=True), [
            ("baseline", DummyClassifier(strategy="prior")),
            ("logistic", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED))),
        ]),
        ("regression", load_diabetes(as_frame=True), [
            ("baseline", DummyRegressor(strategy="mean")),
            ("ridge", make_pipeline(StandardScaler(), Ridge(alpha=10))),
        ]),
    ]
    for task, dataset, candidates in tasks:
        x_train, x_test, y_train, y_test = train_test_split(
            dataset.data, dataset.target, test_size=0.25, random_state=SEED,
            stratify=dataset.target if task == "classification" else None,
        )
        for name, model in candidates:
            with mlflow.start_run(run_name=f"{task}-{name}") as run:
                mlflow.set_tags({"lab": "traditional-ml", "task": task, "candidate": name})
                mlflow.log_params({"seed": SEED, "test_size": 0.25, "train_rows": len(x_train), "test_rows": len(x_test)})
                model.fit(x_train, y_train)
                predictions = predict(model, x_test)
                metrics = (
                    classification_metrics(y_test, predictions, model.predict_proba(x_test))
                    if task == "classification" else regression_metrics(y_test, predictions)
                )
                mlflow.log_metrics({f"holdout_{key}": value for key, value in metrics.items()})
                model_info = mlflow.sklearn.log_model(
                    model, name="model", signature=infer_signature(x_train, model.predict(x_train)),
                    input_example=x_train.iloc[:2],
                )
                evaluation_data = x_test.copy()
                evaluation_data["target"] = y_test
                evaluation = mlflow.models.evaluate(
                    model=model_info.model_uri, data=evaluation_data, targets="target",
                    model_type="classifier" if task == "classification" else "regressor",
                    evaluators="default", evaluator_config={"log_model_explainability": False},
                )
                mlflow.log_dict(metrics, "holdout_metrics.json")
                results["runs"].append({
                    "task": task, "candidate": name, "run_id": run.info.run_id,
                    "model_uri": model_info.model_uri, "metrics": metrics,
                    "mlflow_evaluation_metrics": evaluation.metrics,
                })
    mlflow.flush_trace_async_logging()
    save_json(output_dir / "ml_summary.json", results)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    result = run_lab(args.data_dir, args.output_dir)
    print(f"Completed {len(result['runs'])} ML runs. Summary: {args.output_dir / 'ml_summary.json'}")


if __name__ == "__main__":
    main()
