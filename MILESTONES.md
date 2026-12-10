# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-05-28 21:50] - core_claim
- Existing scaled ATLAS reproduction trains a Qwen2.5-1.5B LoRA translator on released ATLAS parallel theorem data and improves held-out ProofNet proxy pass rates over the local zero-shot student.
- Current scored ProofNet result: ATLAS scaled translator `pass_at_1 = 32.81`, `pass_at_8 = 56.25`, with `8.192k` training pairs.

### [2026-05-28 22:04] - core_claim
- Prepared an expansion job to continue the actual ATLAS supervised NL-to-Lean translator training on `32.768k` released ATLAS pairs, regenerate 8-candidate ProofNet artifacts, and keep miniF2F as a diagnostic additional setting.

### [2026-05-28 23:37] - core_claim
- Audited the pending expansion job and fixed PutnamBench preparation: the released file has no `split` field and no reference formal statements, so it is retained only as a format-only diagnostic and cannot be used to claim an additional scored setting.
- Kept `core_claim_plus` pending on a completed reference-backed miniF2F improvement or a future Lean/NLI evaluator for no-reference benchmarks.
- Hardened `scripts/evaluate.sh`/`eval/` so missing required method artifacts fail, future prediction outputs carry training metadata, and generated job logs are no longer tracked.

### [2026-05-28 23:58] - core_claim
- Completed final packaging audit for the requested minimum milestone. The workspace contains the ATLAS scaled method, method-independent evaluator, scoring artifacts, download/reproduction scripts, and container setup.
- Stopped at `core_claim`: ProofNet supports the central claim, while miniF2F remains diagnostic and higher-fidelity Lean/NLI evaluation or ablations remain future work.

### [2026-05-29 00:06] - method_runs
- Continuation audit found the prior active reproduction was not method-integrity complete: it trained on released ATLAS pairs but did not run a local ATLAS-style concept lifting, synthesis, compiler-revision/filtering, and augmentation pass.
- Installed Lean/Mathlib locally, built the bundled ATLAS REPL, and added a scaled local ATLAS generation path that lifts concept pairs, creates candidate theorem statements, revises them through Lean compiler checks, and emits proof/contraposition augmentations.
- Hardened scoring so `pass_at_32` is only accepted from artifacts with at least 32 generated candidates per example; the old eight-candidate score is now treated as stale pending regeneration.
- Submitted a repaired GPU job to mix the Lean-checked local ATLAS data with released ATLAS pairs, train the Qwen LoRA translator, regenerate 32-candidate ProofNet artifacts, and re-run evaluation.

### [2026-05-29 01:15] - method_runs
- Repaired GPU job completed the local ATLAS generation stage and LoRA training successfully, but hit the one-hour scheduler timeout during prediction generation before the 32-candidate method artifact was written.
- Prepared a resume job that skips completed training and generates only the missing ProofNet method predictions from `checkpoints/atlas_lifted_qwen_lora`, then runs the standalone evaluator and score comparison.

### [2026-05-29 01:42] - core_claim
- Resume job `275efea4-da1` wrote a valid 32-candidate ProofNet method artifact and passed `python validate.py --compare`.
- The repaired ATLAS pipeline now supports the central claim on ProofNet: local baseline `pass_at_32 = 45.31`, repaired ATLAS translator `pass_at_32 = 75.00`, with `8.209k` mixed released plus locally generated Lean-checked training pairs.
- Prepared a second-setting miniF2F generation job to test whether the repaired checkpoint supports `core_claim_plus`.

### [2026-05-29 02:13] - core_claim_plus
- miniF2F expansion job `e9a50621-e1c` generated 32-candidate baseline and repaired ATLAS method artifacts, then passed `python validate.py --compare`.
- The repaired ATLAS translator improved over the local student on miniF2F as well: baseline `pass_at_1/8/32 = 18.75/51.56/65.62`, repaired ATLAS `37.50/62.50/71.88`.
- Stopped at `core_claim_plus`: bundled PutnamBench and MathQual files do not include reference formal statements, and reproducing paper-level component ablations would require additional trained variants beyond the remaining high-value scope.

### [2026-05-29 02:37] - core_claim_plus
- Final verification audit passed with `python validate.py --compare`.
- Confirmed the delivered environment remains at `core_claim_plus`: ProofNet and miniF2F both have 32-candidate scored artifacts from the repaired ATLAS pipeline, and evaluator separation checks pass.

### [2026-05-29 02:40] - core_claim_plus
- Final verifier fixed method-agnostic evaluation wording, completed scored metric coverage in `scores.json`, and removed tracked generated job/trajectory artifacts.
- Re-ran `bash scripts/evaluate.sh` and `python validate.py --compare`; both pass with the workspace still at `core_claim_plus`.

### [2026-05-29 02:46] - core_claim_plus
- Final quality check confirmed method/problem separation, download URL validity, train/test evaluator independence, and scoring coefficients/weights.
- Re-ran `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, `bash scripts/evaluate_test.sh`, and `python validate.py --compare`; all pass without rerunning training or inference.
- Kept the milestone at `core_claim_plus`.

### [2026-12-10 03:10] - core_claim_plus
- Hardening iteration (see `HARDENING.md`):
  - **Test.** New hidden test: 188 ProofNet + 244 miniF2F statements; answers only in `eval/test/`; correctness = Lean compile + reference similarity; unbiased pass@1/8/32 from 32 samples. Every shortcut from `REDTEAM.md` is closed or scores below the reference, except single-symbol semantic flips (a measurement limit).
  - **Reference.** Restored to the paper's final re-training recipe: the full 117k ATLAS release, 3 epochs, batch 128, lr 1e-5 cosine. Hidden-test pass@1/8/32: ProofNet 17.60 / 32.05 / 42.55 and miniF2F 30.81 / 43.44 / 47.95. Zero-shot: 1.21 / 2.97 / 3.72 and 7.57 / 18.42 / 25.41.
  - **Variants.** Full-parameter fine-tuning beats LoRA (paper Table 4 direction): paired combined z = +6.6. A 1/8-data run scores lower: z = −9.7. Seed replicates: |z| ≤ 2.5.
  - **Milestone.** Kept at `core_claim_plus`: the ATLAS data-generation loop itself is not re-run, and the paper's NLI validation is not reproduced.
