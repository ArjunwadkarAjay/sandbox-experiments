# MLflow source architecture study guide

This guide follows the pinned source in [`../upstream/mlflow`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db) at MLflow `v3.18.0` (`ba41106d110b67096384da12b6b85473457598db`). Links are intentionally relative to this `docs/` directory so they remain useful when reading the submodule locally.

## The mental model

MLflow has two related, but distinct, recording systems:

- **Tracking runs** record experiment metadata: parameters, metrics, tags, models, datasets, and artifact locations.
- **Traces** record one execution of an instrumented application as a tree of spans. A trace can be associated with a run, but a trace is not itself a run.

A useful first approximation is:

```text
Python SDK
  ├─ tracking fluent API / MlflowClient
  │    └─ tracking store chosen from the tracking URI
  │          ├─ local FileStore or SQLAlchemyStore
  │          └─ REST client → MLflow tracking server → server-side tracking store
  │
  └─ artifact client
       └─ artifact repository chosen from a run's artifact URI
             └─ local filesystem, object store, proxied artifact endpoint, ...

Tracking server
  ├─ Flask REST handlers → tracking store (metadata)
  ├─ static React build (UI)
  └─ configured backend database/files + artifact root
```

The key separation is **metadata versus payload**. Runs, metrics, tags, and experiment metadata travel through the tracking store. Files such as plots, model files, and evaluation tables are uploaded through an artifact repository selected from the run's `artifact_uri`; they are not automatically database blobs.

## 1. SDK: convenient API over clients

### Fluent tracking API

The user-facing functions in [`mlflow/tracking/fluent.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py) manage the active run and delegate to `MlflowClient`:

- [`start_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L449) chooses or resumes an active run.
- [`log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1144) ensures a run exists, then logs to it.
- [`log_artifact()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1637) ensures a run exists, then delegates artifact upload.

The explicit [`MlflowClient.log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/client.py#L2344) and [`MlflowClient.log_artifact()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/client.py#L2840) methods are useful source-reading waypoints: fluent APIs add active-run ergonomics; the client API takes the run ID explicitly.

### Tracking URI selects a store implementation

`_get_store()` in [`mlflow/tracking/_tracking_service/utils.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L265) asks a scheme registry for the tracking store. The registrations immediately above it show the important branches:

- empty or `file` URI → `FileStore`;
- `http`/`https` URI → `RestStore`;
- supported database URI → `SqlAlchemyStore` when SQLAlchemy is available.

See [`_register_tracking_stores()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L239). This is why changing a tracking URI changes the persistence route without changing calls such as `mlflow.log_metric()`.

The lower-level [`TrackingServiceClient`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py) resolves its [`store`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L96) through that factory. Its [`create_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L159), [`log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L335), and [`log_batch()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L507) are concise places to follow calls down to the selected store.

## 2. Tracking metadata: direct store or server

### Local/direct route

With a local `file:` URI or a database URI, the resolved client-side store implements the operation directly. For example, the SQL implementation lives in [`SqlAlchemyStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py). The abstract contract is in [`AbstractStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/abstract_store.py).

### Remote route

With `http` or `https`, the client resolves a [`RestStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/rest_store.py). The server receives a REST request, validates it, then invokes its own configured tracking store. For a concrete metric path:

```text
mlflow.log_metric(...)
  → MlflowClient / TrackingServiceClient
    → RestStore (when tracking URI is HTTP)
      → server handler _log_metric()
        → _get_tracking_store().log_metric(...)
```

The server-side handoff is visible in [`_log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2085). Equivalent handlers include [`_create_experiment()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L1894), [`_create_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2008), [`_get_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2264), and [`_search_runs()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2283). The handler registry starts at [`HANDLERS`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L9032).

The server selects and caches its tracking store in [`_get_tracking_store()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L792); [`initialize_backend_stores()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L864) initializes the configured backend and registry stores. Therefore, “the server database” means the server's backend-store URI, not necessarily the client's local disk.

## 3. Artifacts: a second persistence path

Run metadata contains an artifact URI. On upload, [`TrackingServiceClient._get_artifact_repo()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L630) first fetches the run to obtain `run.info.artifact_uri`, then uses [`get_artifact_repository()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/artifact/artifact_repository_registry.py#L144) to select an implementation. [`log_artifact()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L660) uploads to that repository.

This explains an important operational detail: a remote tracking server and an artifact store are related configuration choices but are not the same service. A run can have metadata in a SQL backend while its files live in an object store or a server-proxied artifact endpoint. The common `runs:/` URI is resolved by [`RunsArtifactRepository.get_underlying_uri()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/artifact/runs_artifact_repo.py#L48).

## 4. Tracing: executions and spans

Manual tracing enters through:

- [`start_span()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L545), the context-manager API;
- [`start_span_no_context()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L704), which gives explicit parent/lifecycle control;
- [`search_traces()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L1011) and [`get_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L885) for reading recorded traces.

`start_span()` creates a span in the OpenTelemetry-backed provider, gets the corresponding live MLflow span from the in-memory trace manager, and ends it when the context exits. When the span is a root span, ending it finalizes the trace; the source docstring states that “the entire trace will be logged when the root span is ended.” Nested spans provide the hierarchy needed to inspect retrieval, tool calls, model calls, and application code in one request.

The persistence-facing [`TracingClient.start_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L101) calls `store.start_trace()`, while [`TracingClient.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L113) calls `store.log_spans()`. The REST implementation starts at [`RestStore.start_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/rest_store.py#L415); its V3 fallback is intentionally retained for older servers.

For SQL backends, persistence is not “index in SQL, payload only in artifacts.” [`SqlAlchemyStore.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L5802) writes spans through database sessions, and [`SqlSpan`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/dbmodels/models.py#L2263) has a `content` column for full span JSON as well as queryable span fields. Trace information/index fields are also SQL rows. Separately, MLflow assigns each trace an artifact location under the experiment's `traces/<trace-id>/artifacts` area via [`SqlAlchemyStore._get_trace_artifact_location_tag()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L3912). Follow both the SQL rows and trace artifact location when investigating trace persistence.

## 5. UI: a client of the same backend

The OSS server starts a Flask app with the built React static directory in [`mlflow/server/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/__init__.py#L80). The UI is not a separate source of truth: it reads tracking and trace APIs exposed by the server.

For a compact trace-UI route to inspect, [`ExperimentTracesPage`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/src/experiment-tracking/pages/experiment-traces/ExperimentTracesPage.tsx#L6) obtains the experiment ID and renders [`ExperimentViewTraces`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/src/experiment-tracking/components/experiment-page/components/ExperimentViewTraces.tsx#L7). Start there after understanding the Python calls; it gives the UI's experiment-scoped view of traces.

## Follow one record end to end

Use this reading order for a metric or evaluation result:

1. Start at `mlflow.log_metric()` or evaluation code that produces metrics.
2. Follow `MlflowClient` to `TrackingServiceClient` and its `store`.
3. Determine the tracking URI scheme and selected store.
4. For HTTP, inspect the matching server handler and then `_get_tracking_store()`.
5. For plots, tables, or models, separately follow the run's `artifact_uri` into `_get_artifact_repo()`.
6. In the UI, inspect the experiment/run/trace page that queries the result.

That separation prevents a common misunderstanding: successful metric logging does not prove an artifact upload succeeded, and an artifact upload does not by itself create a useful run metric.

## Practical questions to answer while reading

- Which tracking URI does the lab use, and therefore which store handles run metadata?
- What artifact URI is assigned to each run, and who can read it?
- Is a trace rooted in the intended experiment/run, or is it being sent to an unintended default destination?
- Which fields are scalar run metrics versus trace/span attributes versus artifact files?
- Does a UI page display a server query, a stored artifact, or both?
