# Evaluation Targets

## Primary: proofnet_autoformalization

Tests whether a system translates held-out natural-language theorem statements into Lean-style formal theorem statements that match the benchmark reference formalizations closely enough to support autoformalization. The lightweight gym evaluator uses a strict normalized Lean-token F1 threshold (`0.65`) as a local proxy for the paper's Lean/NLI validation pipeline.

- **Metric**: `pass_at_1`, `pass_at_8`, and `pass_at_32` (higher is better).
- **How to run**: generate prediction artifacts in `predictions/<run>/proofnet_test.json`, then run `bash scripts/evaluate.sh`.

## Constraint: proofnet_autoformalization

Tracks whether the improvement is data-efficient rather than obtained by scaling to substantially more parallel training data than the paper emphasizes.

- **Metric**: `training_parallel_statements_k` (lower is better, subject to maintaining pass@k).
- **How to run**: the evaluator infers this from `data/processed/train.json` when writing `scoring/scores.json`.

## Secondary: minif2f_autoformalization

Checks whether the same autoformalization behavior transfers to a second reference-backed benchmark rather than overfitting the ProofNet distribution.

- **Metric**: `pass_at_1`, `pass_at_8`, and `pass_at_32` (higher is better).
- **How to run**: generate `predictions/<method>/minif2f_test.json`, then run `bash scripts/evaluate.sh --method-minif2f predictions/<method>/minif2f_test.json --score-optional-benchmarks`. A baseline artifact can be supplied with `--baseline-minif2f` for diagnostics.

## Constraint: minif2f_autoformalization

Uses the same fixed student model and training-data accounting as the primary ProofNet target.

- **Metric**: `training_parallel_statements_k` (lower is better, subject to maintaining pass@k).
- **How to run**: the evaluator reads this from the prediction sidecar or infers it from `data/processed/train.json`.
