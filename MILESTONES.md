# Reproduction Milestones

**Current: core_claim**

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
