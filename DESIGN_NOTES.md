# Train/Test Evaluation Design Notes

> **Superseded.** This file describes the gym before the hardening iteration (2026-12-09/10). The evaluator, splits, metrics and reference run described here were replaced; see `HARDENING.md` for the current gym and `REDTEAM.md` for the audit that motivated the change.

## Checks and Changes

- Checked `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh`; both point to their own slice evaluator and write `scores_train.json` / `scores_test.json` through the Python defaults.
- Checked for early `scoring/scores_train.json` and `scoring/scores_test.json` stubs; none are present.
- Fixed an answer-key leakage bug: both slice evaluators now resolve `formal_statement` from trusted benchmark files under `data/processed/` or `data/benchmarks/` instead of trusting `reference_formal_statement` embedded in method-owned prediction artifacts.
- Added scored triangulation metrics already computed by the evaluators: `mean_reference_token_f1` and `format_success_rate`. These make it harder to game only the pass threshold or pass@k ordering.
- Added required `description` fields to all metric entries in `scoring/reference.json`.
- Rechecked train/test leakage with grep; there are no Python imports between `eval/train/` and `eval/test/`. The only textual references are script paths and the test evaluator comment/defaults that identify the train score file used to select the same methods for held-out scoring.
- Ran `bash -n` on both evaluator wrapper scripts.

## Runtime Concerns for Next Iteration

- The held-out design now intentionally fails if a scored prediction artifact has no matching trusted reference row. This is correct for anti-shortcut scoring but means PutnamBench and MathQual require trusted formal-reference files before their scored artifacts can be evaluated safely. The current local processed references cover ProofNet and miniF2F.
- The train/test split is a deterministic hash split over each prediction artifact's rows. If an artifact omits stable `id` or `name` fields, rows fall back to positional keys; future artifacts should preserve benchmark identifiers.
- `jq` is not installed on the login node, so JSON validation was limited to the Python parse/write step used for `scoring/reference.json`.

## Final Run Assessment

- Ran `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` in CPU jobs. The final successful run is mirrored under `jobs/83eb9832-40d/`.
- Fixed the training-data constraint fallback after the first run: unadapted base artifacts with empty `adapter_path` now score `training_parallel_statements_k = 0.0` instead of inheriting the ATLAS training set size.
- Final scored coverage is ProofNet and miniF2F for local split methods `atlas_qwen_lora` and `base_qwen`, matching the experiments present in `scoring/scores.json`. These local split ids are registered separately from the paper's `atlas_translator` row so small-slice train/test scores are not treated as paper-reported full-result reproductions. PutnamBench, MathQual, and ablation rows in `scoring/reference.json` remain unscored because no corresponding trusted references plus prediction artifacts exist in this workspace.
- Train/test method sets match exactly and all scored metrics are numeric. The slices are not byte-identical: atlas ProofNet pass@1 is 43.75 train vs 21.88 test, atlas miniF2F pass@1 is 31.25 train vs 43.75 test, and token-F1 gaps are within a few points.
- The adapted method beats the base model on the benefit metrics across the scored slices while preserving the explicit training-data constraint metric. `format_success_rate` is high and reaches 100.0 only for atlas ProofNet test, but it is not saturated across methods or experiments.
