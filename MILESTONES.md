# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-28 22:17] - method_runs
- Built a scaled ATLAS translator pipeline using the released ATLAS parallel theorem dataset, local Qwen2.5-1.5B-Instruct student model, LoRA fine-tuning, and ProofNet generation artifacts.
- The method executed end-to-end on GPU: data preparation, LoRA training, theorem generation, and artifact-based evaluation.

### [2026-05-28 22:44] - core_claim
- Expanded training to 8,192 ATLAS pairs and evaluated 64 held-out ProofNet examples.
- The scaled ATLAS-trained translator improved over the zero-shot local student on the same evaluator (`pass_at_1` 32.81 versus 7.81 in diagnostics), supporting the paper's central claim that ATLAS-generated parallel data improves autoformalization.

### [2026-05-28 23:20] - method_runs
- Generated eight sampled candidates per theorem for ProofNet and miniF2F using the ATLAS-trained LoRA checkpoint.
- ProofNet improved from the deterministic run to `pass_at_8 = 56.25`.
- miniF2F was retained only as an optional diagnostic because `pass_at_1 = 25.00` is too far below the paper's `66.60` to support `core_claim_plus`.

## Stop Justification
- Completed at `core_claim`. Further progress would require improving the scaled model enough to match an additional benchmark within validator tolerance, or wiring the paper's full Lean/back-translation/NLI validation pipeline.
