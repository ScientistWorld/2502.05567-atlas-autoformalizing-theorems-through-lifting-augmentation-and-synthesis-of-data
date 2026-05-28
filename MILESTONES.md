# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-28 22:17] - method_runs
- Built a scaled ATLAS translator pipeline using the released ATLAS parallel theorem dataset, local Qwen2.5-1.5B-Instruct student model, LoRA fine-tuning, and ProofNet generation artifacts.
- The method executed end-to-end on GPU: data preparation, LoRA training, theorem generation, and artifact-based evaluation.

### [2026-05-28 22:44] - core_claim
- Expanded training to 8,192 ATLAS pairs and evaluated 64 held-out ProofNet examples.
- The scaled ATLAS-trained translator improved over the zero-shot local student on the same evaluator (`pass_at_1` 32.81 versus 7.81 in diagnostics), supporting the paper's central claim that ATLAS-generated parallel data improves autoformalization.

## Stop Justification
- Not stopped. Current workspace is at `core_claim`; a follow-up job is queued to measure multi-candidate pass@8 with sampled decoding.
