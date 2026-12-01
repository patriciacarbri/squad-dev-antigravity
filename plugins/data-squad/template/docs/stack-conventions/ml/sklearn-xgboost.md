# ML Stack Convention: scikit-learn + XGBoost (tabular models)

> Default for tabular problems (classification, regression, ranking, forecasting with engineered features). Consulted by the ML Engineer before ANY training task on tabular data.

---

## When to use this stack

- Tabular data (rows = entities or events, columns = features): gradient boosting is the strongest default
- Baselines and simple models: logistic/linear regression, decision rules, `DummyClassifier`/`DummyRegressor`
- Need for explainability per prediction (tree SHAP, coefficients)
- Small to medium data on a single node; larger data trains on a sample or with distributed XGBoost

## When NOT to use

- Images, audio, free text, sequences where representation learning matters: see `pytorch.md`
- Problems solved by an LLM call (text classification with few labels, extraction): AI Engineer, `ai/` conventions
- A business rule already meets the PRD criterion: ship the rule

---

## Versions and tooling

| Item | Convention |
|------|-----------|
| scikit-learn | ≥ 1.5 (1.6+ preferred) |
| XGBoost | ≥ 2.0 (`early_stopping_rounds` and `eval_metric` in the constructor) |
| Tuning | Optuna, with a fixed trial budget and seed |
| Explainability | SHAP (`TreeExplainer` for boosting) |
| Tracking | MLflow (`mlflow.sklearn` / `mlflow.xgboost` flavors), see `databricks-mlflow.md` |
| Lint/format/types | ruff + mypy, same as `backend/python.md` |

---

## Project layout

Same as `databricks-mlflow.md`. The single rule: **preprocessing and estimator are one `Pipeline` object**, logged as one model.

---

## Idiomatic patterns

### One pipeline, fitted only on training data

```python
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

pre = ColumnTransformer([
    ("num", StandardScaler(), numeric_cols),
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
])
model = Pipeline([
    ("pre", pre),
    ("clf", XGBClassifier(n_estimators=2000, learning_rate=0.05, early_stopping_rounds=50,
                          eval_metric="aucpr", random_state=SEED)),
])
```

- Never call `fit` or `fit_transform` on data that includes validation or test rows
- Early stopping uses a validation split carved from training, never the holdout

### Split that matches reality

| Data shape | Splitter |
|-----------|----------|
| Events over time | temporal split for the holdout; `TimeSeriesSplit` for CV |
| Repeated entities (same customer, same device) | `GroupKFold` / `StratifiedGroupKFold` |
| Independent rows, imbalanced target | `StratifiedKFold` |

The final holdout is frozen and defined once (see `evals.md`).

### Baseline first

```python
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
```

Measure the business-rule baseline and a trivial model before tuning anything. The candidate must beat them by the margin in PRD §5B.

### Decision threshold from error cost

- Use `TunedThresholdClassifierCV` or an explicit cost function built from PRD §5B (false positive x false negative cost)
- Never ship the default 0.5 threshold without justification

### Calibration

- When the score is read as a probability or feeds a threshold: check the calibration curve and Brier score; calibrate with `CalibratedClassifierCV` on data not used for training the estimator

### Imbalance

- Prefer class weights (`scale_pos_weight`, `class_weight`) and the right metric (PR-AUC, recall at precision) over resampling
- If resampling, apply it inside CV folds on training data only

---

## Standard commands

```bash
uv run pytest tests/unit
uv run pytest tests/integration -k "train_smoke or reproducibility"
uv run python -m src.<model_name>.train --data-version <n> --seed 42
uv run python -m src.<model_name>.evaluate --run-id <run_id>
```

---

## Testing standards

- Feature functions: pure, unit tested with edge cases (nulls, unseen categories, extreme values)
- Pipeline contract: missing column fails loudly; unknown category does not crash (`handle_unknown="ignore"`)
- Leakage test: a synthetic feature built from the target must be rejected or flagged by the feature checks
- Reproducibility: same seed, same data version, metric within tolerance

---

## Anti-patterns (block)

- Scaling/encoding/imputation fitted before the split
- Random split on temporal data; same entity in train and test
- Tuning hyperparameters or the threshold on the holdout
- Reporting only accuracy on imbalanced data
- `predict_proba` read as probability without calibration check
- Feature importance from impurity used as explanation for individual decisions (use SHAP)

---

## References

- Evaluation gate: `${PLUGIN_ROOT}/template/docs/stack-conventions/ml/evals.md`
- Platform, tracking and registry: `${PLUGIN_ROOT}/template/docs/stack-conventions/ml/databricks-mlflow.md`
- Python tooling: `${PLUGIN_ROOT}/template/docs/stack-conventions/backend/python.md`
