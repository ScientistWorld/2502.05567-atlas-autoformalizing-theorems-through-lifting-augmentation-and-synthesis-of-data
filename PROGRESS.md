# Progress

State after the hardening iteration (iteration 11, 2026-12-09/10). The history of earlier iterations is in `MILESTONES.md`, `DETAILS.md` (reproduction log) and git; the red-team audit is `REDTEAM.md`; this iteration's report is `HARDENING.md`.

## What Works

- **Reference.** `method/atlas_pipeline.py` runs the paper's final re-training recipe (Sec. 4.1.1) with a smaller student, Qwen2.5-1.5B-Instruct:
  - LoRA on the released ATLAS dataset (116,889 training pairs, 256 held out);
  - 3 epochs, total batch 128, lr 1e-5 with cosine decay;
  - loss on the response only, with the paper's prompt;
  - then 32 samples per statement at T = 0.6, top-p 0.9.

  Training takes about 2.1 h on one H100; sampling all dev and test statements takes about 40 min. Both are resumable.
- **Baseline.** The same student zero-shot, with the same prompt and sampling (`scripts/baseline.sh`).
- **Hidden test** (`eval/test/`). It covers 188 ProofNet statements (exercise-group split; the other 183 statements form the dev split) and 244 miniF2F statements (official test; official valid = dev). Answers exist only in `eval/test/answers/`.
  - A candidate is correct when it is one safe Lean 4 theorem statement, reaches order-aware n-gram F1 ≥ 0.5 against the reference, and compiles under `import Mathlib` in `data/lean_repl` (Lean v4.19.0-rc2).
  - pass@1/8/32 is the unbiased estimator from 32 samples.
  - Every directory under `predictions/` is scored; failures get 0.
- **Dev evaluator.** `eval/train/` is a separate copy of the same measurement on the visible dev split.
- **Fresh clone.** `scripts/download.sh` fetches the ATLAS data, the model, elan and the Mathlib cache, then builds the REPL.
- **End to end.** `scripts/run.sh` reproduces the reference from scratch.

## Results (hidden test, pass@1 / pass@8 / pass@32)

| run | ProofNet | miniF2F |
|---|---|---|
| zero-shot `base_qwen` | 1.21 / 2.97 / 3.72 | 7.57 / 18.42 / 25.41 |
| reference `atlas_qwen_lora` | 17.60 / 32.05 / 42.55 | 30.81 / 43.44 / 47.95 |
| full-parameter fine-tune (paper Table 4 direction) | 27.69 / 40.17 / 44.68 | 43.05 / 59.09 / 63.52 |
| 1/8 of the ATLAS data | 3.19 / 10.76 / 19.68 | 17.58 / 36.59 / 48.77 |

The dev split gives the same ordering (pass@1):

| | ProofNet | miniF2F |
|---|---|---|
| full fine-tune | 26.61 | 43.05 |
| reference | 12.48 | 28.04 |
| 1/8 data | 2.03 | 18.34 |
| zero-shot | 0.07 | 7.98 |

Seed replicates of the reference move pass@1 by less than 1 point.

The paper's two claims tested here hold in the paper's direction, well beyond noise:

- ATLAS training ≫ untrained student;
- full fine-tuning > LoRA.

## Remaining

- The ATLAS data-generation loop is not re-run; the reference trains on the paper's released output of it. Running it needs a teacher LLM (the paper uses DeepSeek-V2.5 through an API) and 10 expert iterations. `method/atlas_local_generation.py` is a toy illustration only.
- PutnamBench, MathQual and the component ablations are not scored; their paper numbers are kept in `scoring/reference.json` under `_paper_results_not_scored`.

## Issues

- **Semantic faithfulness is approximated** by reference similarity. The paper's back-translation + NLI is not reproduced, so statements with a single flipped relation that still compile can count as correct (`HARDENING.md` §5).
- **ProofNet ceiling.** 8 of the 188 hidden ProofNet answers are `def`s, and a few need header definitions, so the ProofNet ceiling is 87%.
- **Unstable nodes.** In the hardening GPU job, worker nodes died three times during 8-process Lean phases. The evaluator now defaults to at most 4 Lean workers.

## Deviations from Paper

- **Student:** Qwen2.5-1.5B-Instruct, versus Llama-3.1-8B-Instruct (and the 7B models of Table 4).
- **Validation:** Lean compile + reference similarity, versus Lean compile + DeepSeek-V3 back-translation + NLI.
- **Benchmarks:** ProofNet and miniF2F; PutnamBench and MathQual are not shipped.
- **Seeds:** one reference seed plus one training-seed and one sampling-seed replicate, versus 5 evaluation seeds.
