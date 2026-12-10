# Verification Report

> **Superseded.** This file describes the gym before the hardening iteration (2026-12-09/10). The evaluator, splits, metrics and reference run described here were replaced; see `HARDENING.md` for the current gym and `REDTEAM.md` for the audit that motivated the change.

## Initial Assessment

The workspace entered this final verification at `core_claim_plus`. The claimed milestone is justified: the repaired reproduction has scored 32-candidate artifacts for ProofNet and miniF2F, the method output improves over the local baseline in the train/test diagnostics, and `python validate.py --compare` passes.

## Issues Found

- **Minor:** `scoring/TARGETS.md` used the reproduced method's concrete miniF2F artifact path in one instruction line. This was not an evaluator dependency, but it was unnecessarily method-specific for a gym-facing target document.
- **Cosmetic:** `scoring/EXPERIMENTS.md` referred to "the reproduced system" in a method-agnostic experiment description.

## Fixes Applied

- Made the miniF2F target instructions use a generic `predictions/<method>/...` artifact path.
- Reworded the ProofNet experiment description to describe a candidate system instead of the reproduced method.
- Re-ran `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, `bash scripts/evaluate_test.sh`, and `python validate.py --compare`; all passed without rerunning training or inference.
- Verified the external download endpoints used by `scripts/download.sh`: the ATLAS dataset URL, Qwen Hugging Face model page, and Lean elan installer all returned successful HTTP responses.

## Final Judgment

The workspace is ready to serve as a research gym in both improve and from-scratch modes. The strict method-agnostic files describe the task and scoring without exposing the paper implementation, evaluation reads prediction artifacts rather than method code, train/test evaluators are independent and lightweight, and scoring incentives reward pass@k quality while retaining a data-efficiency constraint.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: high
- Key limitation: local scoring uses a fixed reference-token proxy rather than the paper's full Lean compilation plus back-translation/NLI validation stack.
