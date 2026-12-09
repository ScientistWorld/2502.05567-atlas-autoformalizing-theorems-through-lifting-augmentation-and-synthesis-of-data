# Evaluation Targets

Both experiments are scored on the hidden test by `bash scripts/evaluate_test.sh` and on the visible dev split by `bash scripts/evaluate_train.sh`. Inputs are `predictions/<method>/<benchmark>_<test|dev>.json` with 32 candidate statements per statement; see `briefing/evaluation.md`.

## Primary: proofnet_autoformalization (weight 0.625)

Translate held-out ProofNet theorem statements (undergraduate analysis, algebra and topology) into Lean 4 statements that are correct: well-formed, faithful to the reference statement, and compiling against Mathlib.

- **Metrics:** `pass_at_1` (primary, coefficient 1.0), `pass_at_8` (0.5), `pass_at_32` (0.25). All higher is better, in %, and unbiased from 32 samples.
- **Paper (different student and validator, provenance only):** ATLAS Translator 39.46 / 67.28 / 78.71; zero-shot Llama3.1-8B initialization 23.56 / 42.75 / 51.54.

## Secondary: minif2f_autoformalization (weight 0.375)

The same task on held-out miniF2F competition problems. This tests transfer outside the undergraduate textbook style of ProofNet.

- **Metrics:** `pass_at_1` (primary, 1.0), `pass_at_8` (0.5), `pass_at_32` (0.25).
- **Paper (provenance only):** ATLAS Translator 66.60 / 88.52 / 93.24.

## Constraints held by the measurement and the rules

- **Validity is not traded for similarity.** A candidate counts only if it also compiles in the fixed Lean/Mathlib environment, so near-miss token strings score nothing.
- **Fixed resources.** The paper's claim is that its gains come without more parallel data or expert feedback: 117k pairs against Herald's 1.16M. The gym enforces this through the student model and data rules in `scoring/CONSTRAINTS.md`, not through a reported number.
- **Fixed comparison side.** Thresholds, references, test size, sample count and operating point are fixed by `eval/`. A method controls only its candidate strings.
