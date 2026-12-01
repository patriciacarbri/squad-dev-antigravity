# ML Stack Convention: PyTorch (deep learning)

> Used when representation learning is required. Consulted by the ML Engineer before ANY deep learning task. Tabular problems start with `sklearn-xgboost.md`.

---

## When to use this stack

- Unstructured inputs: images, audio, sensor sequences, long event sequences
- Custom architectures or losses that boosting cannot express (multi-task, embeddings for retrieval, sequence models)
- Transfer learning from a pretrained backbone gives a clear gain over tabular features

## When NOT to use

- Tabular data without evidence that deep learning beats gradient boosting on the frozen holdout
- Text tasks an LLM already solves at acceptable cost: AI Engineer (`ai/` conventions)
- No GPU budget or no one to maintain training code: record the trade-off in a project ADR

---

## Versions and tooling

| Item | Convention |
|------|-----------|
| PyTorch | ≥ 2.4 |
| Training loop | plain PyTorch or Lightning; pick one per project |
| Distributed on Databricks | `TorchDistributor` |
| Tracking | MLflow (`mlflow.pytorch`), see `databricks-mlflow.md` |
| Export for serving | MLflow pyfunc; TorchScript or ONNX only when latency requires |

---

## Idiomatic patterns

### Determinism

```python
import random, numpy as np, torch

def seed_everything(seed: int) -> None:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)

torch.use_deterministic_algorithms(True, warn_only=True)
g = torch.Generator().manual_seed(SEED)
loader = DataLoader(ds, batch_size=bs, shuffle=True, generator=g, worker_init_fn=seed_worker)
```

- GPU training is not bit-exact: declare the reproducibility tolerance and test against it

### Training discipline

- Train, validation and holdout split with the same rules as `sklearn-xgboost.md` (temporal, grouped)
- Early stopping and checkpoint selection on validation, never on the holdout
- Log per-epoch metrics, final checkpoint, config and seed to MLflow
- Normalization statistics computed on training data and shipped with the model

### Serving

- Log the model with signature and a synthetic input example; preprocessing lives inside the logged pyfunc
- Measure latency on the target hardware before choosing online serving; batch when the PRD allows
- CPU fallback or baseline for GPU unavailability, per the deterministic fallback rule

---

## Standard commands

```bash
uv run pytest tests/unit
uv run pytest tests/integration -k "overfit_one_batch or reproducibility"
uv run python -m src.<model_name>.train --data-version <n> --seed 42 --max-epochs 50
```

---

## Testing standards

- Shapes and dtypes of model input and output (contract)
- Overfit-one-batch test: loss goes near zero on a tiny batch (catches wiring bugs)
- Preprocessing parity: the logged pyfunc and the training transform give the same tensor for the same row
- Reproducibility within tolerance; fallback path tested

---

## Anti-patterns (block)

- Deep learning chosen for tabular data without beating the boosting baseline on the holdout
- Checkpoint picked by holdout score
- Normalization computed on the whole dataset
- Unpinned CUDA/PyTorch versions between training and serving
- Model saved as a bare `state_dict` with the architecture only in a notebook

---

## References

- Evaluation gate: `${PLUGIN_ROOT}/template/docs/stack-conventions/ml/evals.md`
- Platform, tracking and registry: `${PLUGIN_ROOT}/template/docs/stack-conventions/ml/databricks-mlflow.md`
