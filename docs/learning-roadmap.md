# MLflow learning roadmap

This roadmap is a source-reading companion for the first MLflow experiment. It is grounded in the pinned [`upstream/mlflow`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db) submodule at `v3.18.0` / `ba41106d110b67096384da12b6b85473457598db`.

## Status legend

Keep these categories separate when discussing progress:

| Status | Meaning in this document |
| --- | --- |
| **Source-verified** | Confirmed by reading the pinned MLflow source named in the links. |
| **Planned exercise** | A learning task intended for this experiment; it is not evidence that code ran or results are valid. |
| **Starter implementation** | A companion lab feature that exists in this repository. The root README supplies run commands and test-report status; this roadmap does not turn that into a claim that every optional path or future exercise has run. |

### Current map

- **Source-verified:** Tracking APIs, stores, server handlers, artifacts, tracing, `mlflow.models.evaluate`, `mlflow.genai.evaluate`, and `@scorer` described in the linked guides.
- **Starter implementation:** offline scikit-learn classification/regression labs, a deterministic synthetic retrieval agent, and custom evaluation using `mlflow.models.evaluate`, `mlflow.genai.evaluate`, and `@scorer` metrics. An initial unit/integration run passed 12 tests.
- **Run commands and test status:** use the [root README](../README.md#test) for setup, lab commands, recorded test scope, and the limits of that report.
- **Not yet verified here:** an OpenAI-provider run, browser/UI behavior, and MLflow's full upstream contributor suite. Future exercises below remain planned until independently run and inspected.

Read [`architecture.md`](architecture.md) before this guide and use [`metrics.md`](metrics.md) when deciding what a completed exercise must report.

## Phase 0 — establish the local source map

**Planned exercise:** verify the source pin and the matching installed release without conflating them, then navigate from one public API into its implementation.

1. Confirm `git -C upstream/mlflow describe --tags --exact-match` reports `v3.18.0` and `git -C upstream/mlflow rev-parse HEAD` reports the pinned commit above.
2. Verify the active environment imports the released package with `python -c 'import mlflow; print(mlflow.__version__); print(mlflow.__file__)'`. It should report `3.18.0`; inspect the file location to confirm it is the installed package, not `upstream/mlflow`.
3. Read the [root README source/install note](../README.md#tools-and-source): the default labs install `mlflow==3.18.0`, matching the source release, and do not install the submodule in editable mode.
4. Start from [`mlflow/models/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/__init__.py#L33) and identify that `mlflow.models.evaluate` is exported from the models namespace.
5. Compare it with the top-level import in [`mlflow/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/__init__.py#L265): in this release, top-level `mlflow.evaluate` is the deprecated wrapper. New traditional-model exercises should explicitly use `mlflow.models.evaluate`.
6. Locate the public GenAI evaluator, [`mlflow.genai.evaluate`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/evaluation/base.py#L72), and the custom scorer decorator, [`scorer()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/base.py#L1685).

**Checkpoint:** record three separate facts: submodule tag/commit, installed package version, and `mlflow.__file__`. Source browsing follows the pinned submodule; default lab execution follows the installed release.

## Phase 1 — follow a tracking run from SDK to persistence

**Planned exercise:** create one short run that logs a parameter, metric, and text artifact, then explain where each item went.

Read these paths in order:

1. [`start_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L449), [`log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1144), and [`log_artifact()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1637): active-run behavior.
2. [`MlflowClient.log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/client.py#L2344) and [`TrackingServiceClient.log_batch()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L507): explicit client delegation.
3. [`_register_tracking_stores()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L239) and [`_get_store()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L265): why URI schemes select a different store.
4. [`TrackingServiceClient._get_artifact_repo()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L630): why artifact uploading is a separate path.

**Questions to answer:**

- What tracking URI does the lab actually configure, and does it select FileStore, SQLAlchemyStore, or RestStore?
- What is the run's `artifact_uri`?
- Can a metric be present when an artifact upload fails? Can an artifact exist without a useful metric?

**Checkpoint:** inspect the actual run through the configured tracking backend, record its run ID and artifact URI in the lab output, and do not substitute assumptions about the default backend.

## Phase 2 — understand the tracking server and UI boundary

**Planned exercise:** run a local tracking server only after Phase 1 works, then compare direct-store behavior with an HTTP tracking URI.

Source-reading route:

- [`_get_tracking_store()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L792) constructs the server-side store from its backend/artifact configuration.
- [`_log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2085) validates the REST payload and calls that store.
- [`HANDLERS`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L9032) maps API messages to handlers.
- [`ExperimentTracesPage`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/src/experiment-tracking/pages/experiment-traces/ExperimentTracesPage.tsx#L6) renders the experiment trace view through `ExperimentViewTraces`.

**Checkpoint:** identify the server URL, backend-store URI, default artifact root, and experiment selected by the lab. The UI is a reader of server data; it is not proof that a local client used the intended server unless the tracking URI is verified.

## Phase 3 — offline classification and regression

**Starter implementation:** the companion lab trains/evaluates offline scikit-learn classification and regression examples with `mlflow.models.evaluate`. See the [root README](../README.md#run-the-traditional-ml-lab) for the command, data, baselines, and current test-report status.

**Planned exercise:** make each problem reproducible before comparing models.

1. Construct train/validation/test splits before fitting preprocessing. For classification, use stratification when appropriate; for group or time data, split by the true deployment boundary.
2. Log split rule, random seed, dataset identifier/digest, feature preparation, model configuration, and baseline identity.
3. Call [`mlflow.models.evaluate`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1101) with the correct `model_type` and inspect its `EvaluationResult`.
4. For classification, explain accuracy, precision, recall, F1, log loss, and ROC-AUC alongside a majority-class baseline. The source's binary metric list is at [`evaluate()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1144), with calculation code in [`classifier.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/evaluators/classifier.py#L468).
5. For regression, explain MAE, MSE, RMSE, and R² alongside a mean/median baseline. The source metrics are implemented in [`regressor.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/evaluators/regressor.py#L70).
6. Add a domain-specific metric through [`make_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L324) only when its inputs, units, and direction are clear.

**Checkpoint:** report the test result once, after threshold/model/prompt choices stop changing. A metric without a held-out split and baseline is a diagnostic, not a reliable comparison.

## Phase 4 — capture a deterministic retrieval-agent trace

**Starter implementation:** the companion lab provides a deterministic synthetic retrieval agent and custom GenAI evaluation. See the [root README](../README.md#run-the-genai-tracing-and-evaluation-lab) for the command and its intentionally limited lexical metrics. The provider path remains optional and is not verified by the initial offline test run.

**Planned exercise:** begin with the deterministic path so that failures are attributable to the retrieval/evaluation design rather than provider variance.

1. Write a tiny synthetic corpus and questions with explicit expected response/fact/document-ID fields.
2. Wrap the agent entry point and meaningful internal work (retrieval, reranking, tool/provider call) with [`start_span()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L545), or use [`start_span_no_context()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L704) when manual parent control is necessary.
3. Confirm root and child spans are nested as expected. A root span ending is the trace completion boundary.
4. Retrieve traces with [`search_traces()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L1011) and inspect inputs, outputs, selected documents, timing, and errors.
5. Associate the trace with the intended experiment/run deliberately; do not assume an active run automatically communicates every trace destination choice.

Read the persistence interface at [`TracingClient.start_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L101) and [`TracingClient.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L113). For SQL-backed storage, [`SqlAlchemyStore.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L5802) writes [`SqlSpan`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/dbmodels/models.py#L2263) rows, including full span JSON content and queryable fields; trace information/index fields are SQL rows too. The trace additionally receives an artifact location through [`SqlAlchemyStore._get_trace_artifact_location_tag()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L3912). Investigate both storage paths rather than treating the artifact location as the only span payload.

**Checkpoint:** inspect at least one trace tree before trusting aggregate evaluation. Verify that a retrieval span records the selected evidence rather than only the final answer.

## Phase 5 — evaluate the GenAI application

**Starter implementation:** the companion lab invokes `mlflow.genai.evaluate` with custom `@scorer` metrics. The [root README](../README.md#run-the-genai-tracing-and-evaluation-lab) identifies its exact-match and keyword-coverage proxies; planned semantic evaluation remains separate work.

**Planned exercise:** score deterministic properties first, then introduce semantic review.

1. Prepare rows with `inputs`, `outputs`, and `expectations`, or pass `predict_fn` with input rows. The supported modes are documented in the source for [`mlflow.genai.evaluate`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/evaluation/base.py#L72).
2. Define `@scorer` functions that request only needed arguments. The decorator can pass `inputs`, `outputs`, `expectations`, `trace`, or `session`, and supports primitive values or feedback objects; see [`scorer()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/base.py#L1685).
3. Start with explicitly named proxies such as `exact_match`, `keyword_coverage`, `expected_document_selected`, or `latency_under_budget`.
4. Inspect per-row outputs, failures, and scorer rationales before using aggregated values to select a candidate.
5. Add LLM judges or human review only with a documented rubric and a saved sample of reviewed examples. Built-in scorer exports, including retrieval-oriented judges, appear in [`mlflow/genai/scorers/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/__init__.py#L31).

**Checkpoint:** exact match and keyword coverage are not semantic grounding. A retrieval structure check proves selected IDs/spans, not that prose was faithful to evidence. Keep this limitation in the run description and final report.

## Phase 6 — optional provider path and operational comparison

**Starter implementation scope:** the [optional OpenAI path](../README.md#optional-use-a-real-model) is documented, but no provider execution is verified here. Its absence, missing credentials, rate limits, or network failures should not block the deterministic learning exercise.

**Planned exercise:** run the provider path only after the deterministic scorecard works.

- Record provider/model configuration without storing secrets.
- Compare it on exactly the same frozen examples and scorer definitions as the deterministic path.
- Separate failed/unavailable calls from scored calls; do not silently omit failures from the denominator.
- Read latency as a distribution, and record whether it includes retries/streaming. Treat token and cost fields as provider/instrumentation-dependent observations, not universal truth.
- Pair operational measurements with correctness/grounding review; lower latency or fewer tokens is not automatically better.

**Checkpoint:** a provider comparison is valid only if dataset, expectations, score definition, aggregation, and failure accounting are identical across candidates.

## Phase 7 — consolidate learning evidence

**Planned exercise:** produce a short run report that another reader can reproduce and audit.

Include:

1. MLflow submodule tag and commit.
2. Tracking URI, backend type, experiment ID/name, and artifact location.
3. Data source, split/grouping rule, seed, and leakage safeguards.
4. Baselines and metric definitions/directions.
5. Run IDs and trace IDs for representative success and failure examples.
6. For GenAI, scorer source/version, expected evidence, judge/human rubric, and known blind spots.
7. A clear boundary between verified executions and planned next steps.

## Suggested source-reading order after the lab works

1. **Tracking:** fluent API → `MlflowClient` → `TrackingServiceClient` → selected store.
2. **Server:** `RestStore` request → `handlers.py` handler → server store.
3. **Artifacts:** run `artifact_uri` → artifact repository registry → concrete repository.
4. **Traditional evaluation:** `mlflow.models.evaluate` → evaluator selection → classifier/regressor metric functions → logged artifacts.
5. **Tracing:** fluent span API → tracing client/store → trace and span persistence → trace UI page.
6. **GenAI evaluation:** `mlflow.genai.evaluate` → evaluation dataset rows/traces → `@scorer` execution → assessments and aggregates.

This order keeps the large codebase navigable: read only the next layer required to explain an observed run, metric, artifact, or trace.

## Parallel track — learn project engineering and maintenance

Read [`project-engineering.md`](project-engineering.md) alongside the feature exercises. This is a **source-verified study track**, not evidence that the lab implements or validates upstream development processes.

### Track A — map the repository before following code

**Planned exercise:** map the main package, frontend, libraries, test suite, developer tools, documentation, and workflows before changing a feature.

1. Use the repository map in [`project-engineering.md`](project-engineering.md#2-repository-anatomy-and-buildpackaging-boundaries).
2. For one feature, identify its public API, store/transport boundary, persistence boundary, UI surface, tests, and CI job.
3. State which parts are stable API, optional integration, generated output, or internal implementation.

**Checkpoint:** produce a one-page “change surface” before coding. It should name the source files and test/CI layers that would need review, rather than merely listing a module name.

### Track B — follow a feature across its contracts

**Planned exercise:** use either the tracking-metric or trace route in [`project-engineering.md`](project-engineering.md#6-proposed-follow-one-feature-exercises).

- Follow the Python façade to client, store/REST handler, concrete persistence, test fixture, and UI reader where applicable.
- Identify whether each value is run metadata, artifact payload, trace/span data, or a UI-only query state.
- Locate the extension registry or stable abstraction involved before proposing a new backend/integration.

**Checkpoint:** explain why changing an abstract store, REST surface, artifact URI scheme, or `@developer_stable` API has a wider review/test cost than a private helper change.

### Track C — read build, packaging, and CI as product contracts

**Planned exercise:** trace a package build and the smallest CI job that establishes confidence in a proposed change.

1. Compare the main, skinny, and tracing package definitions.
2. Read the wheel workflow's build/install checks, then the test job appropriate to the changed area.
3. For a database-shaped change, inspect migration scripts and migration CI; for UI changes, inspect JS workflow/scripts; for docs, inspect docs workflow/scripts.

**Checkpoint:** identify the exact command/job that checks source behavior, package installation, and compatibility separately. Do not report them as run until execution has been verified.

### Track D — practice review and maintenance planning

**Planned exercise:** use the follow-one-bug plan in [`project-engineering.md`](project-engineering.md#7-proposed-follow-one-bug-exercise) for a non-security issue that has been independently checked as current.

- Write the minimal reproduction, violated contract, regression-test layer, compatibility/deprecation decision, migration need, and release-note classification.
- Apply the source-verified contributor/DCO, security, and governance guidance from the engineering guide when planning external contribution.

**Checkpoint:** distinguish the pinned repository's documented policies from unverified claims about current GitHub settings, historical releases, or individual reviewer decisions.
