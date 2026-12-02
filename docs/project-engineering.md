# How a large project like MLflow is engineered and maintained

This is a source study, not a claim about the current state of the upstream GitHub repository. Every factual statement below is verified against the pinned MLflow `v3.18.0` checkout at [`../upstream/mlflow`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db), commit `ba41106d110b67096384da12b6b85473457598db`. “Exercise” sections are proposed ways to learn from that source; they are not completed work.

## A working model: stable seams, focused packages, layered verification

MLflow is large because it supports several user-facing domains—tracking, artifacts, model flavors, registry, serving, tracing, GenAI, UI, and multiple language/client surfaces. The pinned repository manages that breadth with a few recurring engineering moves:

1. **Put interchangeable implementations behind a narrow contract.** URI schemes select stores and artifact repositories instead of spreading backend-specific conditions through every caller.
2. **Treat public or explicitly stable APIs as compatibility boundaries.** Changes to REST APIs, public APIs, and `@developer_stable` interfaces receive special attention.
3. **Make optional capability a packaging and test concern.** The project has main, skinny, and tracing Python packages; extras and test jobs isolate expensive or optional dependencies.
4. **Test boundaries, not just functions.** The suite covers unit-like feature directories, server/REST routes, databases, migrations, packaging, frontend, cross-version behavior, and examples in distinct jobs.
5. **Make maintenance visible in repository artifacts.** PR template fields, release-note labels, migration files, dependency-update automation, contribution policy, and workflows record expectations that code alone cannot.

The rest of this guide follows those seams rather than attempting to read the repository alphabetically.

## 1. Architectural boundaries: decide where a change belongs

### Tracking metadata, artifacts, tracing, and UI are separate paths

Start with the architecture guide: [`architecture.md`](architecture.md). At the source level, the boundary is visible in the following contracts and routers:

- [`AbstractStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/abstract_store.py#L63) is the tracking backend contract; the tracking URI registry selects a store in [`_register_tracking_stores()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L239).
- [`ArtifactRepositoryRegistry`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/artifact/artifact_repository_registry.py#L27) maps a run/artifact URI scheme to the artifact implementation. Its built-in registrations begin at [line 120](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/artifact/artifact_repository_registry.py#L120).
- Python tracing has a distinct client/store path through [`TracingClient.start_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L101) and [`TracingClient.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L113).
- The Flask server's handlers retrieve their server-side tracking store with [`_get_tracking_store()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L792); the React trace route begins at [`ExperimentTracesPage`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/src/experiment-tracking/pages/experiment-traces/ExperimentTracesPage.tsx#L6).

This is a maintenance lesson: “add a field” is not a useful implementation plan until you state which boundary owns it. A metric key, an artifact payload, a trace/span attribute, a REST field, a SQL column, and a UI-only filter have different contracts, storage, and tests.

### API design: stable façade, internal delegation

User-friendly functions are deliberately thinner than stores and transport:

- [`mlflow.start_run()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L449), [`mlflow.log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1144), and [`mlflow.log_artifact()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1637) provide active-run ergonomics.
- [`MlflowClient`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/client.py#L2344) offers explicit resource-ID operations.
- [`TrackingServiceClient`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/client.py#L96) selects a tracking store and resolves artifact repositories.
- Remote requests terminate in explicit server handlers such as [`_log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2085), which validates request data and calls the server store.

This layering lets the fluent API, explicit client, direct store, and REST server evolve without all sharing one implementation. It also makes a good review question: is a new behavior correctly represented in every supported entry point, or should it remain an internal/store-specific detail?

### Extensibility is designed around registries and entry points

The source includes both built-in implementations and plugin discovery:

- Tracking store registration calls `register_entrypoints()` after built-in URI-scheme registrations in [`_register_tracking_stores()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_tracking_service/utils.py#L239).
- Artifact repository plugins use the `mlflow.artifact_repository` entry-point group in [`ArtifactRepositoryRegistry.register_entrypoints()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/artifact/artifact_repository_registry.py#L47).
- Model registry stores use an analogous scheme registry and entry-point registration in [`_get_store_registry()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/_model_registry/utils.py#L231).
- The package exposes application and deployment entry points in [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L133); deployment plugin machinery is a `@developer_stable` interface in [`PluginManager`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/deployments/plugin_manager.py#L20).

The contributor guide explicitly recommends considering a plugin before changing core product behavior, and names Tracking Artifact Repository, Tracking Abstract Store, and Model Registry Abstract Store as critical abstractions needing design discussion ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L108)).

### Compatibility is an implementation constraint, not just release messaging

The pinned contributor guide says public APIs and APIs marked `@developer_stable` must remain backward compatible ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L132)). The actual decorator documents expected preservation of argument types, return types, and behavior, with advance deprecation warnings except when a security patch requires otherwise ([`developer_stable()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/utils/annotations.py#L104)).

Other compatibility tools in the source include:

- [`experimental()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/utils/annotations.py#L51) to mark APIs whose contract can evolve;
- [`deprecated()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/utils/annotations.py#L148), which produces a warning and points to an alternative/impact;
- compatibility fallbacks retained in concrete subsystems, such as legacy V2 trace APIs in [`RestStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/rest_store.py#L2090).

Do not infer a blanket semantic-versioning promise beyond these source statements. The pinned source documents specific stability mechanisms and a release-note convention, not a complete formal compatibility matrix.

## 2. Repository anatomy and build/packaging boundaries

| Area | Verified role in this checkout | Start reading here |
| --- | --- | --- |
| [`mlflow/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/mlflow) | Main Python package: tracking, stores, server, flavors, tracing, GenAI, entities, CLI. | [`mlflow/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/__init__.py) and a feature's public module. |
| [`mlflow/server/js/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js) | React/TypeScript web UI with its own scripts, test, lint, and type-check commands. | [`package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/package.json#L4). |
| [`libs/skinny/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/libs/skinny) | Separate minimal-dependency Python distribution configuration. | [`libs/skinny/pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/libs/skinny/pyproject.toml#L1). |
| [`libs/tracing/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/libs/tracing) | Separate lighter tracing SDK distribution. | [`libs/tracing/pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/libs/tracing/pyproject.toml#L1). |
| [`libs/typescript/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/libs/typescript) | TypeScript tracing SDK workspace with core and integration packages. | [`package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/libs/typescript/package.json#L5). |
| [`tests/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/tests) | Python test hierarchy organized by product area, integration, store, flavors, server, and tracing. | [`tests/conftest.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L67). |
| [`requirements/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/requirements) and [`uv.lock`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/uv.lock) | Requirement source/constraints and a lockfile for development resolution. | [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L175). |
| [`dev/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/dev) | Build, release, code generation, dependency, lint, benchmark, and developer automation. | [`dev/README.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/dev/README.md). |
| [`docs/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/docs) | Docusaurus main docs plus generated/API-doc tooling. | [`docs/package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/docs/package.json#L5). |
| [`.github/workflows/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/.github/workflows) | CI, review, release-note, docs, triage, benchmark, and housekeeping automation. | [`master.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L1). |

### Python distributions and generated configuration

The main package uses setuptools (`[build-system]`) and declares Python `>=3.10` in [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L6). That file says it is generated by `dev/pyproject.py`, represents development metadata, and is replaced with [`pyproject.release.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.release.toml#L1) for a release. It also excludes tests from packaged discovery ([`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L165)); [`MANIFEST.in`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/MANIFEST.in#L1) excludes UI `node_modules` and tests from the source distribution.

The main project has optional dependencies and named development groups (`lint`, `test`, `build`, etc.) ([`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L82), [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L175)). This keeps basic installation, optional integrations, test dependencies, and tooling distinguishable.

The wheel workflow demonstrates the packaged product boundary rather than merely running code from a checkout. [`build-wheel.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/build-wheel.yml#L1) has a `dev`/`skinny`/`tracing` matrix, builds the UI for the dev package, builds source and wheel distributions, runs `twine check`, and tests installation from the tarball, wheel, and a GitHub archive ([workflow build steps](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/build-wheel.yml#L44)).

### Frontend and documentation builds

The server UI uses a separate JavaScript package with `test`, `test:ci`, `lint`, `type-check`, and `build` scripts ([`mlflow/server/js/package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/package.json#L4)). The TypeScript SDK is another workspace with core and integration package builds/tests ([`libs/typescript/package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/libs/typescript/package.json#L5)).

The contributor guide describes two documentation systems: Sphinx-generated API reference and Docusaurus main docs ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L785)). The Docusaurus scripts include build, API-documentation generation, links, formatting, and lint commands ([`docs/package.json`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/docs/package.json#L5)).

## 3. Testing strategy: layers, fixtures, and CI evidence

### Test layers visible in source

The test tree mixes focused tests with cross-boundary checks. Examples include `tests/tracking`, `tests/store`, `tests/server`, `tests/tracing`, `tests/evaluate`, `tests/genai`, framework-specific directories, `tests/db`, `tests/examples`, and `tests/integration`. This is not an assertion that every directory is a pure “unit” or “integration” category; use the actual test body and fixtures to determine that.

The root pytest configuration is deliberate:

- strict markers, warning-as-error rules, and a 1200-second timeout are configured in [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L567);
- `tests/conftest.py` identifies paths that must not run under xdist ([line 67](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L67)), supplies custom markers ([line 190](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L190)), and can split the suite into groups ([line 227](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L227));
- autouse fixtures isolate tracking URI/global state and catch leaked runs/spans: [`tracking_uri_mock`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L881), [`reset_tracing`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L954), [`validate_trace_finish`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L993), and [`clean_up_leaked_runs`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/conftest.py#L1024).

The contributor guide asks tests to live in the relevant `tests/` path and explains the default temporary tracking URI fixture ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L577)). That is a project-scale lesson: fixtures are part of the test architecture. A feature can pass in isolation but still contaminate suite state if it creates active runs, sets global URIs, starts background logging, or leaks spans.

### Actual GitHub workflow configuration in this pinned checkout

The source includes many workflows. The following are concrete, source-verified examples—not a claim that they passed for this checkout or that these are GitHub branch-protection requirements:

- [`master.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L1), named “MLflow tests,” runs on pull requests and pushes. Its jobs include skinny Python, split Python, database, Java, flavors, models, evaluation, GenAI, and PyFunc tests ([job declarations](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L50)). The main Python job splits test groups and executes xdist-safe tests in parallel and the marked serial paths afterward ([lines 73–138](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L73)).
- The database job starts PostgreSQL/MySQL/MSSQL test services and separately runs migration checks ([`master.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L140)).
- [`lint.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/lint.yml#L1) runs on pull requests, pushes, and merge-group events; [`js.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/js.yml#L1) exercises UI JavaScript; [`typescript.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/typescript.yml#L1) exercises the TypeScript SDK.
- [`build-wheel.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/build-wheel.yml#L1) validates distributable artifacts, as described above.
- [`docs.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/docs.yml#L1) has check, build, example-test, and R jobs.
- [`cross-version-tests.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/cross-version-tests.yml#L1) supports PR, dispatch, and scheduled runs. Its matrix selection reacts to `enable-dev-tests` and `only-latest` labels ([lines 95–108](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/cross-version-tests.yml#L95)).
- [`nightly.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/nightly.yml#L1) has scheduled and manual entry points.
- [`protect.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/protect.yml#L1) is explicitly designed to prevent accidental auto-merge when conditionally triggered checks are running or failing. [`approval.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/approval.yml#L1) executes an approval check for pull requests.

A local composite action pins the Python/uv setup behavior. In particular, [`setup-python/action.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/actions/setup-python/action.yml#L1) reads the minimum Python version, configures uv without a cache to avoid cross-workflow cache poisoning, and sets a seven-day dependency age cutoff ([lines 45–83](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/actions/setup-python/action.yml#L45)).

## 4. Contribution, review, ownership, and governance

### What the checked-in policy says

The project’s contributor guide says governance is conducted by a Technical Steering Committee and lists current members in the pinned file ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L43)). It recommends filing an issue, waiting for committer/community feedback before implementing a feature or patch, and discussing significant changes with a committer before investing heavily ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L70)).

The PR template requires proposed-change and test information, documentation consideration, affected components, user-facing/release-note classification, and minor-vs-patch consideration ([`.github/pull_request_template.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/pull_request_template.md#L12)). The checked-in template says noncritical work ordinarily targets the next minor release; patch releases are for a major regression/latest-release bug or exceptionally low-risk work ([lines 83–98](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/pull_request_template.md#L83)).

The guide requires a Developer Certificate of Origin sign-off on every contribution, shows `git commit -s`, and says unsigned commits cannot merge ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L801)). The repository's `COMMITTER.md` additionally documents nomination, consensus, and onboarding criteria ([`COMMITTER.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/COMMITTER.md#L1)).

These are **documented conventions in the pinned source**, not an independent audit of present upstream maintainer behavior, every historical PR, or all GitHub repository settings.

### Review-ready change design

For a large codebase, scope the proposal by contracts and user impact:

1. Identify affected public API, REST/protobuf surface, model/artifact format, database schema, plugin contract, and UI contract.
2. State compatibility behavior: preserve it, deprecate it with an alternative, version it, or reject invalid input.
3. List test layers needed: function/store, client/server, migration, package/install, UI, cross-version, docs/examples.
4. Record release-note category and whether the change could be a patch candidate.
5. Keep unrelated cleanup out of the change.

This is an engineering recommendation derived from the project's stated design/review boundaries; it is not quoted as an upstream policy beyond the linked contribution and PR-template requirements.

## 5. Releases, migrations, dependencies, and security

### Version and release evidence

The pinned checkout has `3.18.0` in [`mlflow/version.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/version.py#L5), [`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L10), and [`pyproject.release.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.release.toml#L10). The release helper validates exactly three release components ([`validate_release_version.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/dev/validate_release_version.py#L14)), creates `branch-<major>.<minor>` from `master` ([`create_release_branch.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/dev/create_release_branch.py#L8)), and tags a release as `v<version>` ([`create_release_tag.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/dev/create_release_tag.py#L28)).

This verifies conventions encoded in scripts. It does not prove how every past release was cut or imply that these scripts alone publish a release.

### Database migrations are reviewed product behavior

Tracking schema changes use Alembic. The contributor guide gives the revision/update-schema commands ([`CONTRIBUTING.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/CONTRIBUTING.md#L685)); migration scripts live in [`mlflow/store/db_migrations/versions/`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db/mlflow/store/db_migrations/versions), and the migration README directs users to `mlflow db upgrade` ([`db_migrations/README.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/db_migrations/README.md#L1)).

The test harness captures a pre-migration database state, performs the upgrade externally, then checks retained data after migration in [`tests/db/check_migration.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/tests/db/check_migration.py#L1). The database workflow runs migration service checks in CI ([`master.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/master.yml#L178)).

The migration README also contains migration-specific operational caveats, including a potentially expensive latest-metrics migration and downgrade data-loss warnings for a particular migration. Read the migration you would change; never assume all migrations are cheap, reversible, or safe to retry without a backup.

### Dependency maintenance and supply-chain posture

The source describes several concrete practices:

- `pyproject.toml` declares that version ranges express compatibility, not CVE exclusion, and says applications are responsible for pinning patched versions within supported ranges ([`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L28)).
- uv resolution excludes packages newer than seven days, except the stated torch/torchvision exception ([`pyproject.toml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/pyproject.toml#L258)).
- [`dev/update_requirements.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/dev/update_requirements.py#L1) avoids yanked, prerelease, development, and younger-than-seven-day releases when updating allowed major versions.
- [`.github/dependabot.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/dependabot.yml#L1) updates GitHub Actions dependencies in workflows and composite actions with the same cooldown; the companion workflow auto-enables squash auto-merge only for qualifying Dependabot minor/patch PRs ([`.github/workflows/dependabot.yml`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/workflows/dependabot.yml#L1)).
- CI actions are SHA-pinned in the workflow files, for example [`setup-python`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/.github/actions/setup-python/action.yml#L45).

This describes visible controls, not a claim of complete supply-chain coverage or the absence of vulnerabilities.

### Security reporting policy

[`SECURITY.md`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/SECURITY.md#L1) says the latest MLflow version has continued support and critical fixes may be backported. It directs vulnerability reporters to GitHub private vulnerability reporting and says regular public issues should not be used for vulnerabilities ([lines 19–26](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/SECURITY.md#L19)). Follow that policy rather than reproducing sensitive details in an ordinary issue or PR.

## 6. Proposed follow-one-feature exercises

### Exercise A — follow “add a tracking field” without writing code

**Goal:** see why a seemingly small feature crosses contracts.

1. Choose a currently existing field handled by one REST operation, for example the metric path in [`_log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/handlers.py#L2085).
2. Trace outward: handler → `_get_tracking_store()` → [`AbstractStore`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/abstract_store.py#L63) → concrete `FileStore`/`SqlAlchemyStore`/`RestStore` behavior.
3. Trace inward from the SDK: [`log_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracking/fluent.py#L1144) → client → tracking service client → store.
4. Find tests in `tests/tracking`, `tests/store/tracking`, and `tests/server` that cover the selected operation. Identify which test proves serialization/transport, which proves store semantics, and which proves database behavior.
5. Write a design note naming all compatibility surfaces a new field would affect: Python signature, entities/protobuf, REST handler, abstract/concrete stores, database migration, UI rendering/filtering, docs, and cross-version tests.

**Learning outcome:** distinguish “the field exists in Python” from “the field round-trips through every supported deployment.”

### Exercise B — follow a trace feature from instrumentation to UI

**Goal:** understand a modern cross-cutting feature without reading all tracing code.

1. Start at [`start_span()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L545) and list data attached at the instrumentation boundary.
2. Continue through [`TracingClient.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L113) and the store's trace methods.
3. Inspect the SQL trace location decision in [`SqlAlchemyStore._get_trace_artifact_location_tag()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L3912): identify what belongs in SQL versus artifact storage.
4. Read [`ExperimentTracesPage`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/server/js/src/experiment-tracking/pages/experiment-traces/ExperimentTracesPage.tsx#L6) and then its imported component. Identify which server API/data shape it needs before proposing a UI change.
5. Choose one test from `tests/tracing` and one from `tests/store/tracking` that protect the behavior. Note global-state cleanup fixtures that the test depends on.

**Learning outcome:** identify observability feature boundaries: instrumentation, in-memory assembly, persistence/indexing, query, and presentation.

## 7. Proposed follow-one-bug exercise

**Goal:** practice an evidence-first fix plan without changing MLflow.

1. Pick an existing, non-security bug report only after checking the current upstream issue tracker separately. This pinned checkout contains issue policy, not current issue status.
2. Reduce the symptom to the smallest public API call and expected observable result.
3. Find the nearest existing test before editing implementation. Reuse its fixtures; do not set global tracking URI or tracing state ad hoc.
4. Trace one happy path and one failure path through the relevant client/store/server boundary. State whether reproduction requires local store, REST server, a database engine, artifact storage, or optional integration dependencies.
5. Propose the smallest regression test at the layer where the contract was violated. Add boundary/integration coverage only if the bug crosses that boundary.
6. If persistence changed, determine whether it needs an Alembic migration and pre/post-migration preservation check. If a public stable API changed, state a compatibility/deprecation plan.
7. Before proposing a PR, complete the facts requested by the checked-in PR template: affected component, test evidence, documentation, user-facing release note, and release category.

**Learning outcome:** a bug fix is complete when its reproduction, contract, regression test, compatibility impact, and release communication agree—not merely when a local symptom disappears.

## Study checklist

For each feature or bug you explore, be able to answer:

- What is the public entry point and which layer owns its contract?
- Which URI, registry, or entry-point mechanism selects the concrete implementation?
- Which data is metadata, artifact payload, trace data, or UI-only state?
- What package(s) and optional dependency groups must support it?
- What test fixture isolates it, and which CI job would exercise it?
- Does it change a stable API, persisted schema, protocol, or package/install behavior?
- What compatibility, migration, security, release-note, and ownership questions remain?

A large project becomes tractable when every change begins with these boundaries and ends with evidence at the appropriate layer.
