"""Trace and evaluate a tiny retrieval agent without a model service by default."""

import argparse
import os
import re
from pathlib import Path

from mlflow_learning.common import configure_tracking, save_json

import mlflow
from mlflow.genai.scorers import scorer

DOCUMENTS = {
    "tracing": "MLflow traces record nested spans.",
    "evaluation": "Evaluation compares predictions with expected answers.",
    "registry": "The model registry manages model versions.",
}
REFUSAL = "I do not know from the provided documents."
EVALUATION_DATA = [
    {"inputs": {"question": "What does tracing record?"}, "expectations": {
        "answer": DOCUMENTS["tracing"], "required_terms": ["nested spans"]}},
    {"inputs": {"question": "Explain tracing in MLflow."}, "expectations": {
        "answer": DOCUMENTS["tracing"], "required_terms": ["MLflow", "nested spans"]}},
    {"inputs": {"question": "What does evaluation compare?"}, "expectations": {
        "answer": DOCUMENTS["evaluation"], "required_terms": ["predictions", "expected answers"]}},
    {"inputs": {"question": "Explain the model registry."}, "expectations": {
        "answer": DOCUMENTS["registry"], "required_terms": ["model versions"]}},
    {"inputs": {"question": "How does the registry help?"}, "expectations": {
        "answer": DOCUMENTS["registry"], "required_terms": ["model versions"]}},
    {"inputs": {"question": "What is tomorrow's weather?"}, "expectations": {
        "answer": REFUSAL, "required_terms": ["do not know"]}},
]


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


@scorer
def exact_match(outputs: str | None, expectations: dict) -> bool:
    return isinstance(outputs, str) and normalize(outputs) == normalize(expectations["answer"])


@scorer
def keyword_coverage(outputs: str | None, expectations: dict) -> float:
    """A lexical proxy, not a factuality or semantic-grounding measurement."""
    terms = expectations["required_terms"]
    if not terms:
        raise ValueError("keyword_coverage requires at least one expected term")
    if not isinstance(outputs, str):
        return 0.0
    text = f" {normalize(outputs)} "
    return sum(f" {normalize(term)} " in text for term in terms) / len(terms)


def evaluation_counts(frame, expected_rows: int) -> dict:
    """Make score denominators and missing predictions explicit in saved results."""
    if frame is None:
        raise RuntimeError("Evaluation returned no per-row results")
    counts = {"expected_rows": expected_rows, "result_rows": len(frame), "scorers": {}}
    # MLflow 3.18 returns trace-backed rows with `response`, not `outputs`.
    outputs = frame.get("response", frame.get("outputs"))
    counts["prediction_error_rows"] = (
        len(frame) if outputs is None else int((~outputs.map(lambda value: isinstance(value, str))).sum())
    )
    for name in ("exact_match", "keyword_coverage"):
        values = frame.get(f"{name}/value")
        errors = frame.get(f"{name}/error_message")
        scored = 0 if values is None else int(values.notna().sum())
        counts["scorers"][name] = {
            "scored_rows": scored, "unscored_rows": expected_rows - scored,
            "errored_rows": 0 if errors is None else int(errors.notna().sum()),
        }
    return counts


@mlflow.trace(name="retrieve_documents", span_type="RETRIEVER")
def retrieve(question: str, fail: bool = False) -> list[dict]:
    if fail:
        raise RuntimeError("Intentional retrieval failure for the tracing exercise")
    words = set(normalize(question).split())
    return [{"id": key, "content": value} for key, value in DOCUMENTS.items() if key in words]


def make_agent(variant: str = "candidate", provider: str = "synthetic", model: str | None = None,
               fail_tool: bool = False):
    if variant not in {"baseline", "candidate"}:
        raise ValueError("variant must be baseline or candidate")
    if provider not in {"synthetic", "openai"}:
        raise ValueError("provider must be synthetic or openai")
    client = None
    if provider == "openai":
        if not model or not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("OpenAI mode requires --model and OPENAI_API_KEY; it can incur charges")
        try:
            from openai import OpenAI
        except ImportError as error:
            raise ValueError("Install the optional provider with pip install -e '.[openai]'") from error
        client = OpenAI()
        mlflow.openai.autolog()

    @mlflow.trace(name="generate_answer", span_type="CHAIN")
    def generate(question: str, documents: list[dict]) -> str:
        if variant == "baseline":
            return "MLflow tracks things."
        if client is None:
            return " ".join(doc["content"] for doc in documents) if documents else REFUSAL
        response = client.chat.completions.create(
            model=model, temperature=0,
            messages=[
                {"role": "system", "content": f"Answer only from these documents: {documents}. "
                 f"If no document answers the question, reply exactly: {REFUSAL}"},
                {"role": "user", "content": question},
            ],
        )
        return response.choices[0].message.content or ""

    @mlflow.trace(name="research_agent", span_type="AGENT")
    def agent(question: str) -> str:
        # MLflow's evaluation preflight temporarily disables tracing.
        span = mlflow.get_current_active_span()
        if span is not None:
            span.set_attributes({
                "lab.provider": provider, "lab.variant": variant,
                "lab.synthetic": provider == "synthetic",
            })
        return generate(question, retrieve(question, fail=fail_tool))

    return agent


def run_lab(data_dir: Path, output_dir: Path, provider: str = "synthetic",
            model: str | None = None, include_failure: bool = False) -> dict:
    # Validate paid-provider configuration before creating runs or databases.
    candidate = make_agent(provider=provider, model=model)
    experiment_id = configure_tracking(data_dir, "mlflow-learning-genai")
    summary = {"experiment_id": experiment_id, "provider": provider, "evaluations": []}
    for variant, agent in [("baseline", make_agent("baseline")), ("candidate", candidate)]:
        with mlflow.start_run(run_name=f"genai-{variant}") as run:
            mlflow.set_tags({"lab": "genai", "variant": variant,
                             "provider": "synthetic" if variant == "baseline" else provider})
            mlflow.log_params({"evaluation_rows": len(EVALUATION_DATA),
                               "model": (model or "none-synthetic") if variant == "candidate" else "none-synthetic"})
            result = mlflow.genai.evaluate(
                data=EVALUATION_DATA, predict_fn=agent, scorers=[exact_match, keyword_coverage],
            )
            metrics = {key: float(value) for key, value in result.metrics.items()}
            counts = evaluation_counts(result.result_df, len(EVALUATION_DATA))
            record = {"variant": variant, "run_id": run.info.run_id, "metrics": metrics, "counts": counts}
            summary["evaluations"].append(record)
            mlflow.log_dict(record, "evaluation_summary.json")
            if result.result_df is not None:
                output_dir.mkdir(parents=True, exist_ok=True)
                result.result_df.to_json(output_dir / f"genai_{variant}_rows.json", orient="records", indent=2)
            if counts["result_rows"] != len(EVALUATION_DATA) or any(
                scorer_counts["unscored_rows"] or scorer_counts["errored_rows"]
                for scorer_counts in counts["scorers"].values()
            ):
                save_json(output_dir / "genai_summary.json", summary)
                raise RuntimeError("Incomplete evaluation scores; inspect the saved row counts and errors")
    if include_failure:
        with mlflow.start_run(run_name="genai-intentional-failure"):
            try:
                make_agent(fail_tool=True)("What does tracing record?")
            except RuntimeError as error:
                mlflow.set_tag("expected_failure", str(error))
                summary["intentional_failure"] = str(error)
    mlflow.flush_trace_async_logging()
    save_json(output_dir / "genai_summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--provider", choices=["synthetic", "openai"], default="synthetic")
    parser.add_argument("--model", help="Explicit provider model ID; required for OpenAI mode")
    parser.add_argument("--include-failure", action="store_true")
    args = parser.parse_args()
    try:
        run_lab(args.data_dir, args.output_dir, args.provider, args.model, args.include_failure)
    except ValueError as error:
        parser.error(str(error))
    print(f"Completed GenAI evaluations. Summary: {args.output_dir / 'genai_summary.json'}")


if __name__ == "__main__":
    main()
