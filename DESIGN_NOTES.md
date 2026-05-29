# Train/Test Evaluation Design Notes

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
