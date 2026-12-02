# Metrics and evaluation study guide

This guide targets the pinned MLflow `v3.18.0` source in [`../upstream/mlflow`](https://github.com/mlflow/mlflow/tree/ba41106d110b67096384da12b6b85473457598db). It explains what to measure in the learning lab and where the relevant APIs and metric implementations live. It does not treat a high score as proof that a model or agent is safe, factual, or useful outside the evaluation set.

## Two evaluation APIs, two data shapes

### Traditional ML: `mlflow.models.evaluate`

Use [`mlflow.models.evaluate`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/__init__.py#L33) for the offline scikit-learn classification and regression exercises. Its implementation, [`evaluate()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1101), evaluates a PyFunc model or callable (or already-produced outputs) and logs metrics and artifacts to Tracking. The default evaluator supports `model_type="classifier"` and `model_type="regressor"`.

Prefer this namespace in new lab code. The top-level `mlflow.evaluate` import is a deprecated wrapper in [`mlflow/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/__init__.py#L265) and [`mlflow/models/evaluation/deprecated.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/deprecated.py#L8).

For a traditional custom metric, [`make_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L324) wraps an evaluation function over predictions, targets, built-in metrics, and optional inputs. It makes the metric definition explicit and lets the evaluator log it with the rest of the result.

### GenAI applications: `mlflow.genai.evaluate`

Use [`mlflow.genai.evaluate`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/evaluation/base.py#L72) for a retrieval/agent application. It accepts:

- previously captured traces;
- rows containing `inputs`, `outputs`, and optional `expectations`; or
- input rows plus `predict_fn`, which generates outputs (and traces when instrumented).

It evaluates with built-in or custom `Scorer` objects and returns aggregate metrics plus detailed per-row assessments. The custom [`@scorer`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/base.py#L1685) decorator deliberately accepts a subset of `inputs`, `outputs`, `expectations`, `trace`, or `session`—only request the fields the score genuinely needs.

The two APIs are complementary, not interchangeable: classic evaluation assumes labels/predictions and standard model types; GenAI evaluation can inspect the application trace and richer structured expectations.

## Classification metrics

Let `TP`, `TN`, `FP`, and `FN` be counts from the chosen positive-class decision threshold.

| Metric | Definition | What it answers | Important caution |
| --- | --- | --- | --- |
| Accuracy | `(TP + TN) / (TP + TN + FP + FN)` | How often was the final label correct? | Can look excellent when one class dominates. |
| Precision | `TP / (TP + FP)` | When the model says positive, how often is it right? | A model can increase precision by predicting positive very rarely. |
| Recall | `TP / (TP + FN)` | Of real positives, how many did it find? | High recall can come with many false positives. |
| F1 | `2 × precision × recall / (precision + recall)` | Is there a balance between precision and recall? | It ignores true negatives and is not a business cost function. |
| Log loss | Mean negative log probability assigned to the true class | Are predicted probabilities calibrated and confident for correct labels? | Requires probabilities; confidently wrong predictions are heavily penalized. |
| ROC-AUC | Probability a random positive ranks above a random negative | Does the score rank classes across thresholds? | It does not select an operating threshold and may be optimistic for rare positives. |

MLflow's default evaluator documents the binary-classifier keys as `recall`, `precision`, `f1_score`, `accuracy_score`, `log_loss`, and `roc_auc`; it also logs ROC and precision–recall plots. See [`evaluate()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1101) and the concrete implementation in [`_get_binary_classifier_metrics()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/evaluators/classifier.py#L502). For multiclass evaluation, inspect the distinct default keys (`accuracy_score`, `f1_score_micro`, `f1_score_macro`, `log_loss`) at [`evaluate()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1150); do not silently treat a binary F1 as the multiclass result.

### Binary examples versus the Wine multiclass lab

The definitions above use a single positive class, so they are the right mental model for a binary task. The starter Wine exercise has three classes. Its primary classification scorecard should therefore report **macro precision**, **macro recall**, **macro F1**, accuracy, log loss, and **one-vs-rest (OVR) macro ROC-AUC**. Macro averaging gives each class equal weight; it avoids letting a larger class dominate an aggregate precision, recall, or F1.

The Wine baseline is a prior-probability dummy classifier: its label prediction is the training majority class, while its per-class probabilities are constant training priors. On the lab's fixed test split, that constant-probability baseline has OVR macro ROC-AUC `0.5`; treat that as the no-ranking baseline, not evidence of useful discrimination. Keep the binary metrics/examples when studying a binary problem, but do not report their positive-class forms as the Wine lab's main aggregate.

### Choose the threshold after stating the error cost

Report threshold-free ROC-AUC beside threshold-dependent precision/recall/F1. Then select a threshold using a validation set and an explicit question, such as “recall must be at least 0.90 while precision is maximized.” Freeze that rule before final test reporting. Do not tune the threshold repeatedly against the test set.

## Regression metrics

For target values `y` and predictions `ŷ`, with `n` examples:

| Metric | Definition | What it answers | Important caution |
| --- | --- | --- | --- |
| MAE | `mean(abs(y - ŷ))` | Typical absolute miss in target units | Less sensitive to very large errors than MSE. |
| MSE | `mean((y - ŷ)²)` | Squared-error performance | Its units are squared; large errors dominate. |
| RMSE | `sqrt(MSE)` | Error magnitude in target units, with extra weight on large misses | Still outlier-sensitive. |
| R² | `1 - SSE/SST` | Improvement over predicting the evaluation-set mean | Can be negative; it is not an absolute quality score. |

The MLflow default regressor evaluator logs `mean_absolute_error`, `mean_squared_error`, `root_mean_squared_error`, and `r2_score` among other values. The documented list is at [`evaluate()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L1139); the calls to scikit-learn metrics are in [`_get_regressor_metrics()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/evaluators/regressor.py#L70).

For a custom aggregate such as a domain-weighted MAE, use `make_metric()` rather than calculating a number outside the evaluation record. The API can also return a `MetricValue` with per-row scores and justifications; read its contract at [`make_metric()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/models/evaluation/base.py#L324).

## Baselines are mandatory context

A model metric has meaning only against a comparison that could have been deployed instead.

- **Classification:** compare with a majority-class predictor; when appropriate, also compare a simple rule or prior-probability classifier. For imbalance, report class prevalence and precision–recall behavior.
- **Regression:** compare with a training-set mean predictor; use median when MAE is the primary objective. For time-series-like data, a previous-value or seasonal-naive baseline may be more honest.
- **Retrieval/agent:** compare the deterministic retrieval policy with a no-retrieval response, a fixed answer, or a previous prompt/version. Keep the same evaluation questions and expectations for each candidate.

Log baseline identity, dataset version/digest, split policy, seed, and threshold selection rule as run metadata. Otherwise a later run comparison can confuse a changed dataset with a better model.

## Splits, leakage, and repeatable claims

Use a split that matches the deployment boundary:

- **IID classification/regression:** stratified train/validation/test where classes need preserving; fit preprocessing only on training data.
- **Time-ordered data:** train before validation before test. Never let future values create features for past predictions.
- **Groups/entities:** keep a user, customer, document family, or near-duplicate cluster in one split when deployment encounters unseen groups.
- **Retrieval:** keep paraphrases and source-document siblings from crossing splits. Otherwise an agent can “generalize” by recalling a nearly identical answer or chunk.

Leakage is any information unavailable at prediction time that reaches features, labels, prompts, retrieval index, or threshold selection. Common forms include fitting a scaler before splitting, target-derived features, duplicate records across splits, and judging an answer with expected text copied into the agent context.

A final test result should be produced once from a frozen model/prompt/retriever/threshold and held-out data. Use validation data for feature choices, hyperparameters, prompts, scoring rules, and threshold selection.

## GenAI: useful deterministic proxies, not semantic proof

The synthetic retrieval agent can begin with cheap, repeatable checks. Define expectations per example and name exactly what each score measures.

### Exact match

An exact-match scorer returns true only when the output equals the expected answer after the normalization you explicitly choose. It is strong for stable IDs, controlled answers, or a deterministic synthetic corpus; it is weak for natural-language answers with acceptable paraphrases.

```python
from mlflow.genai.scorers import scorer

@scorer
# Add a documented normalization policy before relying on this for text.
def exact_match(outputs, expectations) -> bool:
    return outputs == expectations["expected_response"]
```

This mirrors the source example in [`scorer()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/base.py#L1805). If whitespace, case, JSON key order, or multiple valid answers matter, test and document a deterministic normalization function rather than calling raw string equality “correctness.”

### Keyword or required-fact coverage

A custom scorer can compute the fraction of expected keywords/facts represented in the output. It is useful as a regression signal for a fixed synthetic corpus. It is only a proxy:

- a response can contain all keywords and still negate or misstate them;
- a response can be correct using synonyms and score poorly;
- matching retrieved text does not establish that the answer is grounded in it;
- keyword lists can leak expected answer text into the evaluation design.

Call the metric `keyword_coverage` or `required_fact_coverage`, not `groundedness` or `semantic_correctness`.

### Trace-aware checks

When traces are available, a scorer may request `trace` and inspect spans, such as retrieval/tool-call structure. The decorator documents how `inputs`, `outputs`, `expectations`, and `trace` are derived at [`scorer()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/base.py#L1685). A structural check can prove that a retrieval span exists or that the selected document ID is expected; it cannot prove that generated prose faithfully follows the source.

## LLM judges and human review

MLflow ships judge-oriented scorer classes including `Correctness`, `RelevanceToQuery`, `RetrievalGroundedness`, and `Safety`; the public exports are listed in [`mlflow/genai/scorers/__init__.py`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/genai/scorers/__init__.py#L31). These can broaden evaluation beyond exact strings, but an LLM judge is another model with prompt, provider, latency, cost, availability, and bias failure modes.

Use an LLM judge responsibly:

1. Pin and log the judge model, prompt/rubric version, temperature-like settings, and score aggregation.
2. Give the judge enough evidence—question, answer, expected answer, and retrieved context—without accidentally including hidden labels in the agent input.
3. Measure agreement with independently reviewed examples; inspect failures rather than only the mean.
4. Treat ties, low confidence, safety-sensitive categories, and production changes as review queues, not automatic truth.

Human review remains the strongest check for nuanced factuality, harm, policy compliance, and user usefulness. Use a written rubric, randomized/blinded candidate ordering where possible, representative hard cases, and at least a small adjudicated sample. Humans can disagree and be inconsistent, so retain examples, reviewer guidance, and disagreement rates.

## Trace performance metrics: what they do and do not say

A traced request supports operational measurements such as end-to-end latency, span latency, retrieval/tool-call counts, and provider-reported token counts/cost. [`start_span()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/fluent.py#L545) records root/nested lifecycle; [`TracingClient.log_spans()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/tracing/client.py#L113) persists spans. SQL trace persistence promotes selected analytics fields, including token usage and cost when supplied, as seen around [`SqlAlchemyStore.start_trace()`](https://github.com/mlflow/mlflow/blob/ba41106d110b67096384da12b6b85473457598db/mlflow/store/tracking/sqlalchemy_store.py#L3952).

Interpret them carefully:

- **Latency** includes the chosen span boundary; decide whether it includes queueing, retries, streaming completion, and client rendering. Report percentiles (for example p50/p95), not only an average.
- **Tokens** are not a universal quality measure and may be unavailable or estimated for some providers/frameworks. Tool/retrieval tokens and cached tokens may not mean the same thing across integrations.
- **Cost** is provider/model/pricing/version dependent. A trace can only report reliable cost when the instrumentation has reliable usage and price information; missing costs are not zero costs.
- **Shorter/fewer tokens** can reduce cost while harming correctness or grounding. Pair operational metrics with quality metrics on the same cases.

## Minimum scorecard for this lab

| Exercise | Report at minimum | Also retain |
| --- | --- | --- |
| Wine multiclass classifier | macro precision, macro recall, macro F1, accuracy, log loss, OVR macro ROC-AUC; prior-probability dummy baseline | class balance, confusion matrix, fixed split seed; baseline majority-label prediction and `0.5` OVR macro ROC-AUC |
| Binary classifier (when applicable) | accuracy, positive-class precision/recall/F1, log loss, ROC-AUC; majority baseline | class balance, confusion matrix, chosen threshold, split seed |
| Regressor | MAE, MSE, RMSE, R²; mean/median baseline | target units/distribution, residual examples, split policy |
| Deterministic retrieval agent | exact match and/or clearly named keyword coverage; retrieval-structure check | question, expected facts, retrieved IDs/context, output, scorer version |
| Optional OpenAI path | the same deterministic metrics plus sampled judge/human review | provider/model settings, unavailable/failed cases, latency/tokens/cost provenance |

The success criterion is not “one big metric.” It is a repeatable, leak-resistant comparison with metrics that match the failure cost and examples that let a reader inspect why the aggregate changed.
