# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-28 21:39] - none
- Audited the inherited workspace and confirmed there are no completed run artifacts yet.
- Verified the released ATLAS dataset and local Qwen2.5-1.5B model are present.
- Validated workspace structure with `python validate.py`; still no milestone claimed until a compute job succeeds.
- Prepared a normal GPU job for the zero-shot baseline, scaled ATLAS LoRA fine-tuning, ProofNet generation, and artifact-based evaluation.

### [2026-05-28 22:09] - core_claim
- Job `7503e477-95b` ran the zero-shot baseline, ATLAS-data LoRA fine-tuning, ProofNet generation, and evaluation end-to-end.
- The scaled ATLAS translator improved `pass_at_1` from 31.25 to 34.38 on 32 held-out ProofNet examples.
- `python validate.py --compare` passes after correcting the evaluator output schema to match `scoring/reference.json`.

## Stop Justification
- Not stopped; submitting the first reproduction job.
