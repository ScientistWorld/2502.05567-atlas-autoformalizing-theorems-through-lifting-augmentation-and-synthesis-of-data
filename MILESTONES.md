# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-05-28 22:17] - method_runs
- Built a scaled ATLAS translator pipeline using the released ATLAS parallel theorem dataset, local Qwen2.5-1.5B-Instruct student model, LoRA fine-tuning, and ProofNet generation artifacts.
- The method executed end-to-end on GPU: data preparation, LoRA training, theorem generation, and artifact-based evaluation.

### [2026-05-28 22:44] - core_claim
- Expanded training to 8,192 ATLAS pairs and evaluated 64 held-out ProofNet examples.
- The scaled ATLAS-trained translator improved over the zero-shot local student on the same evaluator (`pass_at_1` 32.81 versus 7.81 in diagnostics), supporting the paper's central claim that ATLAS-generated parallel data improves autoformalization.

### [2026-05-28 23:20] - core_claim_plus
- Generated eight sampled candidates per theorem for ProofNet and miniF2F using the ATLAS-trained LoRA checkpoint.
- ProofNet improved from the deterministic run to `pass_at_8 = 56.25`; miniF2F added a second benchmark setting with `pass_at_1 = 25.00` and `pass_at_8 = 64.06`.
- `python validate.py --compare` passes with both reproduced experiments in `scoring/scores.json`.

## Stop Justification
- Completed at `core_claim_plus`. Further progress would require higher-fidelity Lean/Mathlib validation or ablation retraining, both larger follow-up efforts beyond the current packaged reproduction.
