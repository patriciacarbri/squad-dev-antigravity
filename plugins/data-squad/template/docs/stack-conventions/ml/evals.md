# ML Stack Convention: Evals (quality gate for trained models)

> **Squad rule: "no eval, model incomplete"**, the ML equivalent of "no test, task incomplete".
> Unit tests validate code; the eval validates the MODEL against the PRD §5B criterion. Both are mandatory.

## When an eval is mandatory

- Every new model before its first alias (`challenger`)
- Every retrain, feature change, hyperparameter change or library upgrade that produces a new version
- Every promotion to `champion`

## Frozen holdout (the base of everything)

- Defined once per problem, before modeling starts, and versioned (Delta version or file hash recorded in the PRD or project ADR)
- Temporal problems: the most recent period, after all training data; grouped problems: entities unseen in training
- Never used for feature selection, hyperparameter tuning, threshold tuning or early stopping
- Refreshed only by explicit decision (new period, drift): the refresh is recorded, and baseline and production model are re-evaluated on the new holdout

## What the eval reports

| Item | Required |
|------|----------|
| Primary metric from PRD §5B | global value + confidence interval (bootstrap) |
| Segment metrics | every segment named in the PRD; sensitive groups when the model decides about people |
| Comparison | candidate vs baseline vs current champion, same holdout |
| Threshold | chosen from error cost; confusion matrix at that threshold |
| Calibration | calibration curve + Brier score when the score is read as a probability |
| Identity | model version, run id, holdout version, git SHA |

## Approval criteria (defined in PRD §5B)

- Primary metric ≥ minimum in the PRD
- Beats the baseline by the declared margin and is not worse than the champion (ratchet)
- No critical segment or sensitive group worse than the declared limit
- Fairness criterion met when the model decides about people; failure blocks promotion, no override by the engineer

## Integration in the squad flow

1. **The `ia-ml-evaluator` freezes the holdout BEFORE training** (PREPARAR mode) and hands the eval command and the exclusion rule to the ML Engineer and QA; the metric comes from the approved formulation, not from QA or the evaluator
2. ML Engineer runs the eval and logs the report to the MLflow run
3. **QA runs the same command independently** and attaches the output: a number copied from the engineer's report is not evidence
4. Code Reviewer checks leakage, split, seed and metric in the diff (Pass 2)
5. Passing eval + approval recorded: alias moves; rollout by flag (ADR-003)
   - The `ia-ml-evaluator` issues the independent verdict (AVALIAR mode); only APROVADO moves the alias

## Anti-patterns (block)

- Holdout reused for tuning or rebuilt at each run
- Only a global metric; no baseline comparison
- Point estimate without interval on a small holdout
- Comparing candidate and champion on different data
- Eval run after the alias was moved
