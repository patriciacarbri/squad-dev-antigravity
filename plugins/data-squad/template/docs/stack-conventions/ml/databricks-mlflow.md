# ML Stack Convention: Databricks + MLflow (platform, tracking, registry, serving)

> Consulted by the ML Engineer before ANY task that trains, registers, serves or monitors a model. Same authority rules as other stack conventions.
> Platform APIs move fast: when in doubt, verify against the live Databricks and MLflow docs instead of trusting memory.

---

## When to use this stack

- The project already runs on Databricks (data in Delta tables, Unity Catalog governance)
- Data volume needs Spark for feature computation or batch scoring
- Several models share governance needs: lineage, access control, audit of promotions
- Team wants managed tracking, registry and serving instead of operating them

## When NOT to use

- Small data that fits in memory, single model, no Databricks footprint: plain MLflow (local or self-hosted tracking server) + a container is simpler
- Hard real-time latency (single-digit ms) at the edge: export the model (ONNX, native booster) and serve it inside the application
- No budget or ownership for the platform: record the alternative in a project ADR

---

## Versions and tooling

| Item | Convention |
|------|-----------|
| MLflow | ≥ 2.16 (3.x preferred); pin the same version in training and serving |
| Python | ≥ 3.12 on the cluster runtime chosen by the Architect |
| Dependencies | `uv` with lockfile; `pyproject.toml` is the single source |
| Registry | Unity Catalog: models named `catalog.schema.model` |
| Deployment | Databricks Asset Bundles (`databricks.yml`) for jobs, endpoints and permissions |
| Features | Unity Catalog feature tables (Feature Engineering client) when features are shared across models |
| Monitoring | Inference tables on serving endpoints + Lakehouse Monitoring profiles |

---

## Project layout

```
ml/
├── pyproject.toml
├── databricks.yml                 # bundle: jobs, endpoints, targets (dev/staging/prod)
├── src/<model_name>/
│   ├── features.py                # pure feature functions (unit tested)
│   ├── pipeline.py                # preprocessing + estimator (one object)
│   ├── train.py                   # entry point: reads versioned data, logs the run
│   ├── evaluate.py                # holdout evaluation (see ml/evals.md)
│   ├── register.py                # registers + sets alias after the gate
│   └── predict.py                 # batch scoring entry point
├── tests/
│   ├── unit/                      # feature functions, contract, fallback
│   └── integration/               # small-sample training smoke, reproducibility
└── notebooks/                     # exploration only; never the production artifact
```

The serving application (backend) consumes the model through a port (ADR-002); it does not import training code.

---

## Idiomatic patterns

### Every run is reproducible

```python
import mlflow

mlflow.set_registry_uri("databricks-uc")
mlflow.set_experiment("/Shared/<project>/<model_name>")

with mlflow.start_run(run_name=f"{model_name}-{git_sha[:8]}"):
    mlflow.set_tags({"git_sha": git_sha, "data_table": table, "data_version": str(delta_version)})
    mlflow.log_params({**params, "seed": seed})
    train_df = spark.read.option("versionAsOf", delta_version).table(table)
    mlflow.log_input(mlflow.data.from_spark(train_df, table_name=table, version=str(delta_version)), context="training")
    ...
    mlflow.log_metrics(metrics)                        # global + per segment
```

- Data version (Delta `versionAsOf`), code version (git SHA) and seed are mandatory on every run
- Log evaluation artifacts (confusion matrix, calibration plot, per-segment table), never raw PII

### Register with signature, promote with aliases

```python
from mlflow.models import infer_signature

signature = infer_signature(X_sample, model.predict(X_sample))
mlflow.sklearn.log_model(model, name="model", signature=signature,  # MLflow 3; on 2.x use artifact_path= input_example=X_sample.head(5),
                         registered_model_name=f"{catalog}.{schema}.{model_name}")

client = mlflow.MlflowClient()
client.set_registered_model_alias(full_name, "challenger", version)   # after the eval gate
# promotion to champion only after QA gate + approval recorded
```

- Unity Catalog requires a signature; the input example must be synthetic or anonymized
- Consumers load by alias: `models:/catalog.schema.model@champion`; never by hard-coded version
- Promotion = moving an alias; the previous champion stays registered for rollback

### Point-in-time features

- Training sets are built with point-in-time lookups (timestamp key) so no feature value from after the prediction moment leaks in
- Transformations that are not in the feature table live inside the logged pipeline, so training and serving run the same code

### Serving

- **Batch**: job in the bundle loads `@champion` (e.g. `mlflow.pyfunc.spark_udf`) and writes predictions with `model_version` and `scored_at` columns
- **Online**: Model Serving endpoint with inference table enabled; traffic split between champion and challenger is driven by the feature flag decision in the application (ADR-003)
- The application keeps a deterministic fallback (baseline) for timeout, error or out-of-domain input

### Monitoring

- Inference table + ground truth join when labels arrive; monitor profiles for feature drift, prediction drift and quality metrics per window and segment
- Thresholds and retraining triggers come from the ML Engineer; alerts are wired by DevOps

---

## Standard commands

```bash
uv sync                                        # install
uv run pytest tests/unit                       # fast tests
uv run pytest tests/integration                # training smoke + reproducibility (small sample)
uv run ruff check . && uv run ruff format --check .
databricks bundle validate -t dev              # bundle config
databricks bundle deploy -t dev                # deploy jobs/endpoints to dev
databricks bundle run -t dev train_job         # run training in dev
```

---

## Testing standards

- Unit: every feature function, input contract (schema accepts valid, rejects invalid), fallback path
- Integration: training on a small fixed sample finishes and logs the expected params, tags and artifacts
- Reproducibility: two runs with the same data version, code and seed produce the metric within the declared tolerance
- Evaluation: `ml/evals.md` gate on the frozen holdout before any alias moves

---

## Stack-specific security

- Tokens and service principals via secret scopes or environment; never in code, notebooks or bundle files
- Unity Catalog grants: training identity reads source tables; serving identity reads only the model and feature tables it needs
- No PII in run params, tags, artifacts, input examples or inference-table payloads without masking

---

## Anti-patterns (block)

- Notebook as the production artifact or run started by hand without git SHA
- Training on "latest" data without logging the Delta version
- Loading models by version number in consumers; overwriting a version instead of moving an alias
- Preprocessing re-implemented in the serving code (training-serving skew)
- Registering a model without signature or with a real customer row as input example
- Promotion to champion without evaluation evidence and recorded approval

---

## References

- ML Engineer spec: `${PLUGIN_ROOT}/agents/ml-engineer.md`
- Model lifecycle: `${PLUGIN_ROOT}/template/memory/ADR/ADR-007-ciclo-de-vida-de-modelos.md`
- Evaluation gate: `${PLUGIN_ROOT}/template/docs/stack-conventions/ml/evals.md`
