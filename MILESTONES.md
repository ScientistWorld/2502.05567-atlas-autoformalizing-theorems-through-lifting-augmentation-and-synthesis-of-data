# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-28 21:50] - core_claim
- Existing scaled ATLAS reproduction trains a Qwen2.5-1.5B LoRA translator on released ATLAS parallel theorem data and improves held-out ProofNet proxy pass rates over the local zero-shot student.
- Current scored ProofNet result: ATLAS scaled translator `pass_at_1 = 32.81`, `pass_at_8 = 56.25`, with `8.192k` training pairs.

### [2026-05-28 22:04] - core_claim
- Prepared an expansion job to continue the actual ATLAS supervised NL-to-Lean translator training on `32.768k` released ATLAS pairs, regenerate 8-candidate ProofNet artifacts, and keep miniF2F as a diagnostic additional setting.
