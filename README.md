# MLflow Learning Lab

Learn MLflow by reading its source and running small experiments with ML inference traces, GenAI traces, and evaluation metrics.

This project lives on [`vorflux/mlflow-learning-lab`](https://github.com/ArjunwadkarAjay/sandbox-experiments/tree/vorflux/mlflow-learning-lab). The repository's [`main` branch](https://github.com/ArjunwadkarAjay/sandbox-experiments/tree/main) remains the experiment index. Do not merge this project branch into `main`.

## What you will learn

- How MLflow connects its Python SDK, tracking client, stores, server, artifacts, and UI.
- How runs, models, datasets, traces, spans, and evaluation assessments differ.
- How to compare traditional ML models with simple baselines on held-out data.
- How to trace a retrieval agent and evaluate its outputs.
- How a large project organizes interfaces, tests, CI, contributions, compatibility, and releases.

## Tools and source

Use Python 3.10 or later, Git, MLflow, scikit-learn, pandas, and pytest. Python 3.12 is the local validation target.

[`upstream/mlflow`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db) is a Git submodule of https://github.com/mlflow/mlflow. It contains MLflow's main codebase, not copies of every project that MLflow integrates with.

- Source release: **v3.18.0**.
- Source commit: `ba41106d110b67096384da12b6b85473457598db`.
- Installed package: **mlflow==3.18.0**, matching the source release.
- Upstream license: [Apache License 2.0](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/LICENSE.txt).

The default environment installs the released package. It does not install the submodule in editable mode. Editing upstream source does not change the running package.

## Setup

```bash
git clone --branch vorflux/mlflow-learning-lab --recurse-submodules https://github.com/ArjunwadkarAjay/sandbox-experiments.git
cd sandbox-experiments
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

For an existing clone on this experiment branch:

```bash
git submodule update --init --recursive
```

The submodule uses a detached commit intentionally. Do not run `git submodule update --remote` unless you intend to change the pin.

## Run the traditional ML lab

```bash
mlflow-ml-lab
```

The lab uses scikit-learn's bundled Wine classification and Diabetes regression datasets. It makes no dataset download and uses no API key.

It compares four candidates:

| Task | Baseline | Trained candidate |
| --- | --- | --- |
| Classification | Prior-probability dummy classifier | Scaled logistic regression |
| Regression | Mean-value dummy regressor | Scaled ridge regression |

The lab uses a fixed 75/25 train/test split. Classification uses a stratified split. Scaling fits only on training data through a pipeline.

It logs model artifacts, parameters, held-out metrics, inference traces, and `mlflow.models.evaluate()` results. Classification includes macro precision, recall, F1, accuracy, balanced accuracy, log loss, and multiclass ROC-AUC. Regression includes MAE, MSE, RMSE, and R². SHAP explainability is disabled to keep setup small.

Read `outputs/ml_summary.json`. Compare each candidate with its task's baseline. These tiny fixed splits teach the workflow; they do not establish production quality.

## Run the GenAI tracing and evaluation lab

```bash
mlflow-genai-lab --include-failure
```

The default agent is **synthetic and deterministic**. It retrieves from three local documents and returns their text. It does not call an LLM or measure real model quality.

The lab compares a deliberately weak baseline with a retrieval-based candidate on six fixed questions, including an unsupported question. It uses `mlflow.genai.evaluate()` with two custom scorers:

- `exact_match`: Case- and punctuation-normalized equality with the reference answer.
- `keyword_coverage`: The fraction of expected phrases found in the answer.

Both metrics are lexical proxies. Neither measures factuality, semantic grounding, safety, or general agent capability. The same small examples inform the toy implementation; perfect scores are not generalization evidence.

Traces show the agent, retrieval, and answer-generation spans. Synthetic generation uses a chain span, not a fabricated LLM span. The lab does not invent token or cost measurements. `--include-failure` adds an intentional retrieval error trace outside the scored dataset. The lab catches that expected error and completes normally.

Read `outputs/genai_summary.json` and the per-row `outputs/genai_*_rows.json` files. The summary includes prediction-error counts and each scorer's denominator. Missing predictions score zero. Incomplete scorer results fail the run rather than silently producing a smaller denominator.

## Optional: use a real model

This mode sends questions and the toy documents to OpenAI and can incur charges. It requires a provider account and a model available to that account. MLflow normally makes one preflight prediction before scoring the six questions: expect seven candidate calls before any provider retries. The baseline and intentional failure stay synthetic.

```bash
python -m pip install -e '.[dev,openai]'
# Set OPENAI_API_KEY securely in your environment. Do not commit the key.
mlflow-genai-lab --provider openai --model YOUR_MODEL_ID
```

OpenAI autologging captures provider spans. Token availability depends on the provider response and integration. Cost availability also depends on pricing support. Exact-match scores can penalize valid paraphrases; inspect individual outputs.

Live-provider execution is optional and needs separate validation. The default labs never need credentials. Do not use sensitive data: traces can store inputs, outputs, and retrieved documents.

## Inspect runs and traces locally

The labs explicitly use local `data/mlflow.db` and local artifact storage. They do not use an inherited remote `MLFLOW_TRACKING_URI`.

```bash
mlflow ui --backend-store-uri "sqlite:///$(pwd)/data/mlflow.db" --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000 on the machine that runs the command. Keep this learning server private; no authentication is configured. Use the experiments `mlflow-learning-ml` and `mlflow-learning-genai`.

CLI flags `--data-dir` and `--output-dir` select other local directories. Run the UI against the same database when you change `--data-dir`. Generated stores and outputs remain untracked. The UI command is provided for local study; CLI validation does not verify browser behavior.

Existing experiments retain absolute artifact locations. If you move the checkout, use a fresh `--data-dir` or manage the old paths deliberately. If you delete a lab experiment, restore it before rerunning against the same store.

## Read and investigate

1. Follow the [architecture map](docs/architecture.md).
2. Study the [evaluation methods and metrics](docs/metrics.md).
3. Work through the [learning roadmap](docs/learning-roadmap.md).
4. Study [how MLflow is built and maintained](docs/project-engineering.md).

Keep notes on one question at a time. Follow an actual SDK call before attempting to understand every integration.

## Test

```bash
python -m pytest -q
mlflow-ml-lab
mlflow-genai-lab --include-failure
python -m pip check
```

Tests cover metric calculations, scorer behavior, local tracking, agent behavior, persisted evaluations, and expected error traces. The CLI runs exercise end-to-end model logging and evaluation. GitHub Actions defines the same offline checks for Python 3.10 and 3.12; a workflow definition does not prove either remote run passed.

## Source changes and pending exercises

The submodule remains unmodified. To try an upstream change, create a branch inside the submodule first. Use a separate virtual environment and follow MLflow's own contributor setup before installing that checkout. Inspect `mlflow.__file__` to confirm which installation runs.

Pending learning exercises include cross-validation, untouched evaluation datasets, semantic or human evaluation, LLM judges, token/cost analysis with a real provider, an upstream source patch, and MLflow's full contributor test suite. They are not completed features of these starter labs.
