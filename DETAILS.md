# Overview

- **Paper ID:** 2502.05567
- **Title:** ATLAS: Autoformalizing Theorems through Lifting, Augmentation, and Synthesis of Data
- **Domain:** Formal Methods / Mathematical Autoformalization / Lean 4
- **TL;DR:** ATLAS builds a large Lean 4 theorem-statement autoformalization dataset through concept-driven synthesis and formal-language augmentations, then trains a translator that improves pass@k on ProofNet, PutnamBench, and MathQual.

## Short Summary

The paper addresses theorem-statement autoformalization: translating natural-language mathematical theorem statements into syntactically valid and semantically faithful Lean 4 statements. Its central contribution is ATLAS, a framework for generating parallel natural-language/formal-language statement pairs from a Mathlib-derived concept repository, iteratively improving a student translator with teacher-model revision and alignment checks, and expanding data through proof-state and contraposition-based augmentations. Running ATLAS for 10 iterations produces 117,145 undergraduate-level parallel statements: 54,641 synthetic, 22,103 proof-augmented, and 40,401 contraposition-augmented. A LoRA fine-tuned Llama3.1-8B-Instruct ATLAS Translator achieves state-of-the-art results over strong baselines on ProofNet, PutnamBench, and the paper's new graduate-level MathQual benchmark.

## Key Results

- ATLAS Translator reaches 39.46/67.28/78.71 pass@1/8/32 on ProofNet, 23.16/55.51/72.93 on PutnamBench, and 22.75/45.85/58.23 on MathQual.
- It outperforms Herald Translator on all reported ProofNet, PutnamBench, and MathQual metrics, with statistically significant gains except ProofNet pass@32.
- The paper reports that Herald used about 1,160k training pairs while ATLAS uses 117k pairs and no Lean 4 expert feedback during training; MathQual comparison also beats Kimina-Autoformalizer, which uses expert feedback.

---

# Problem Definition

The problem is theorem-statement autoformalization for Lean 4. Given a natural-language mathematical theorem statement, a system must output a Lean 4 theorem statement. The output must compile against Mathlib and preserve the meaning of the original.

## Research Question

How can a small open language model be trained to translate natural-language theorem statements into Lean 4 statements that are both valid and faithful?

The bottleneck is data. Parallel corpora that pair informal theorem statements with formal ones are scarce. Raw mathematical text is also hard to filter into statements that can be formalized at all.

## Why It Matters

Accurate autoformalization reduces the manual effort of moving ordinary mathematical writing into machine-checkable form. That supports formal verification, theorem-proving datasets, and more reliable computer-assisted mathematics.

## Success Criteria

A successful system:

- produces Lean 4 statements that compile under the fixed Lean/Mathlib environment of `data/lean_repl`;
- preserves the mathematical content of the source statement, as measured against the benchmark's reference formalization;
- raises pass@1, pass@8 and pass@32 on held-out ProofNet (undergraduate textbook theorems) and miniF2F (competition problems) statements;
- does so under the fixed conditions in `scoring/CONSTRAINTS.md`: the same student model and training-data rules, and no use of benchmark answers.

---

# Paper's Method

How the paper approaches the problem, i.e. the paper's core contributions.

## Key Contribution

ATLAS is a data-generation and training framework for Lean 4 theorem-statement autoformalization. Its main novelty is to start from Mathlib-derived mathematical concepts rather than from existing formal statements or scraped natural-language statements, then combine teacher-guided synthesis, compiler validation, semantic alignment filtering, and two formal-language-specific augmentation strategies to build a large parallel corpus.

## Approach

ATLAS has three main components:

- **Data Lifting:** Extract an undergraduate-level concept repository from Mathlib, organized by domain, topic, and concept. The reported repository contains 13 domains, 55 topics, and 350 concepts. The goal is to generate problems only from concepts with a plausible Lean 4 formalization path.
- **Data Synthesis:** A teacher model samples concept pairs and writes natural-language theorem statements. A student model translates each natural-language statement into Lean 4. The Lean compiler checks syntactic validity after adding `import Mathlib`; failed translations are revised by the teacher using compiler errors and compiled again. Compiling translations are then judged by a teacher alignment evaluator as good, average, or poor; good and average pairs are retained as synthetic data.
- **Data Augmentation:** Synthetic Lean statements are expanded using Lean proof-state structure. Proof augmentation asks DeepSeek-Prover-V1.5 to prove a statement, executes proof steps, and constructs new statements from intermediate Infoview states, retaining final-step-derived statements that compile. Contraposition augmentation applies `contrapose!` to hypotheses and constructs equivalent contrapositive statements from Infoview states, choosing variants with high Levenshtein dissimilarity from the original. Augmented Lean statements are translated back into natural language to form additional parallel pairs.

Training is iterative. The student is initialized from LeanDojo-extracted Mathlib statements with LLM-generated natural-language counterparts plus Lean Workbook. In each of 10 expert-iteration rounds, 10,000 new natural-language statements plus leftover statements from prior rounds are synthesized, validated, augmented, and used to fine-tune the student. Finally, Llama3.1-8B-Instruct is LoRA fine-tuned on the generated ATLAS dataset to produce the ATLAS Translator. The paper also reports full-parameter fine-tuning experiments on Llama3.1-8B-Instruct, DeepSeek-Prover-V1.5-7B-Base, and Qwen2.5-Coder-7B-Instruct.

Reported training details:

- Student base for the main translator: Llama3.1-8B-Instruct.
- Teacher for data generation: DeepSeek-V2.5; DeepSeek-V3 is used as a baseline because V2.5 API service was unavailable.
- Fine-tuning: LoRA with LLaMA-Factory, 3 epochs, total batch size 128, learning rate 1.0e-5 with cosine decay.
- Generation for the student setup: nucleus sampling with top-p 0.9 and temperature 0.6.
- Hardware: single NVIDIA A100 40GB; expert-iteration fine-tuning reportedly takes about 10 minutes to 1 hour per iteration.

## Main Claims

- **Primary claim:** ATLAS generates a large, high-quality parallel theorem-statement dataset and trains a Lean 4 autoformalization model that outperforms prior strong baselines on ProofNet, PutnamBench, and MathQual.
- **Efficiency/data claim:** ATLAS achieves these gains with 117k generated training pairs, compared with Herald Translator's reported 1,160k training data points, and without Lean 4 expert feedback during training.
- **Component claim:** Synthetic data is the most important component, while proof and contraposition augmentation provide additional gains; the full system is best or competitive across the ablation table.
- **Scaling/model claim:** Full-parameter fine-tuning and stronger Lean-aware base models can further improve results beyond the main LoRA Llama3.1-8B-Instruct translator.
- **Limitation:** The paper does not verify the truth of synthetic propositions. It argues that autoformalization requires semantic equivalence between natural-language and Lean statements, even if the proposition itself may be false, and reports a manual/LLM panel estimate that 60 of 100 sampled ATLAS propositions were true and 40 false.

---

# Evaluation

How success is measured. This protocol is method-agnostic: it reads only the candidate Lean 4 statements a system writes, never the system's code or any number it reports.

## The paper's evaluation

- **pass@k** (k = 1, 8, 32): the percentage of benchmark statements for which at least one of k sampled Lean 4 statements passes validation.
- **Validation:** a candidate must compile in Lean 4 with `import Mathlib`. It is then back-translated into natural language by DeepSeek-V3 and checked for equivalence with the original by an NLI judge. Compilation is necessary but not sufficient.
- **Seeds:** five evaluation runs (seeds 42–46); reported numbers are means, and significance claims use a two-sided t-test with p < 0.05.

Paper results (Table 2; miniF2F and full-parameter fine-tuning from Table 4):

| Dataset | System | pass@1 | pass@8 | pass@32 |
| --- | --- | ---: | ---: | ---: |
| ProofNet | DeepSeek-V3 | 18.82 | 34.07 | 41.35 |
| ProofNet | Llama3.1-8B initialization | 23.56 | 42.75 | 51.54 |
| ProofNet | Herald Translator | 31.43 | 64.85 | 78.57 |
| ProofNet | ATLAS Translator (LoRA, Llama3.1-8B) | 39.46 | 67.28 | 78.71 |
| ProofNet | ATLAS Translator (full fine-tune, Llama3.1-8B) | 47.98 | 74.66 | 86.52 |
| miniF2F | Herald Translator | 76.02 | 93.44 | 95.29 |
| miniF2F | ATLAS Translator (LoRA, Llama3.1-8B) | 66.60 | 88.52 | 93.24 |
| miniF2F | ATLAS Translator (full fine-tune, Llama3.1-8B) | 69.67 | 92.42 | 96.93 |
| PutnamBench | ATLAS Translator (LoRA) | 23.16 | 55.51 | 72.93 |
| MathQual | ATLAS Translator (LoRA) | 22.75 | 45.85 | 58.23 |

The gym does not ship PutnamBench or MathQual. Its absolute numbers are not comparable to the paper's: the student, the validation and the test statements all differ (see below).

## The gym's evaluation

Two scored experiments: ProofNet and miniF2F theorem-statement autoformalization.

| Benchmark | Visible dev split ("train" slice) | Hidden test split |
| --- | --- | --- |
| ProofNet | 183 statements with reference formalizations, `data/benchmarks/proofnet_dev.jsonl` | 188 statements; inputs only, `data/benchmarks/proofnet_test_inputs.jsonl`. Exercise groups are disjoint from dev. |
| miniF2F | 244 statements of the official *valid* split, `data/benchmarks/minif2f_dev.jsonl` | 244 statements of the official *test* split; inputs only, `data/benchmarks/minif2f_test_inputs.jsonl` |

**What a system submits.** For each slice and benchmark, a system writes `predictions/<method>/<benchmark>_<dev|test>.json`, a list of rows:

```json
[{"id": "<statement id>", "candidates": ["theorem tm_name ... := by sorry", "... 32 strings in total ..."]}]
```

Only the first 32 candidates of a row count. A missing row, file or candidate counts as incorrect, and so does a malformed file. If an id appears twice, the first row counts.

**When a candidate is correct.** All three conditions must hold:

1. **Well-formed.** It is a single Lean 4 `theorem` (or `lemma`) statement, optionally preceded by `open ...` lines. The statement may not contain commands, tactics, attributes, `by`, `sorry`, notation or definitions. The evaluator rebuilds the Lean command from the statement itself.
2. **Faithful.** It agrees with the statement's reference formalization: Lean-token n-gram F1 (n = 1..4, averaged) of at least 0.5. Tokens are normalized first: ASCII and Unicode operators, `Nat`/`ℕ` spellings, and hypothesis names `h…` are unified. This is the gym's fixed, model-free stand-in for the paper's back-translation and NLI step.
3. **Valid Lean.** It compiles, with the proof replaced by `sorry`, under `import Mathlib`. The Lean REPL is pinned at `data/lean_repl` (Lean v4.19.0-rc2 with its Mathlib). Elaboration is bounded by Lean's own deterministic heartbeat limit, so the result does not depend on machine speed.

**Metrics.** Per benchmark, `pass_at_1`, `pass_at_8` and `pass_at_32` (in %, higher is better). Each is the unbiased estimator of Chen et al. (2021) computed from the 32 samples, 1 − C(32−c, k)/C(32, k) with c correct samples, averaged over all statements of the split. The order of the 32 candidates does not matter. Every metric is recomputed from the raw candidate strings.

**Weights.** ProofNet carries 0.625 and miniF2F 0.375. The paper's main in-domain benchmark is ProofNet; miniF2F appears only in its additional results. Within an experiment the coefficients are pass@1 1.0, pass@8 0.5 and pass@32 0.25. pass@1 is the paper's headline number, and larger k is increasingly forgiving.

**Failure.** A system that produces no scorable output gets 0 on every metric of every experiment. If Lean is unavailable, every method gets 0 and the evaluator exits non-zero.

**Commands.**

- `bash scripts/evaluate_train.sh` scores every method directory under `predictions/` on the dev split and writes `scoring/scores_train.json`.
- `bash scripts/evaluate_test.sh` does the same on the hidden test and writes `scoring/scores_test.json`. Its references exist only on the evaluation side.

Both also write aggregate diagnostics: rows submitted, parse rate, rate above the similarity threshold, and correct rate.

**Known limits of the measurement.**

- The similarity condition is a proxy. A candidate close to the reference in tokens but wrong in one symbol (e.g. `<` for `≤`) can still pass, and a correct formalization written in a very different style can fail.
- The paper's own audit found false positives under its NLI validation as well.
- Comparisons are meaningful only under this identical, fixed validation.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

<!-- Write your progress here -->

</details>

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 0m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 14m | **GPU**: 0.9h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-28 21:39] - none
- Audited the inherited workspace and confirmed there are no completed run artifacts yet.
- Verified the released ATLAS dataset and local Qwen2.5-1.5B model are present.
- Validated workspace structure with `python validate.py`; still no milestone claimed until a compute job succeeds.
- Prepared a normal GPU job for the zero-shot baseline, scaled ATLAS LoRA fine-tuning, ProofNet generation, and artifact-based evaluation.

### [2026-05-28 22:09] - core_claim
- Job `7503e477-95b` ran the zero-shot baseline, ATLAS-data LoRA fine-tuning, ProofNet generation, and evaluation end-to-end.
- The scaled ATLAS translator improved `pass_at_1` from 31.25 to 34.38 on 32 held-out ProofNet examples.
- `python validate.py --compare` passes after correcting the evaluator output schema to match `scoring/reference.json`.

### [2026-05-28 22:48] - core_claim_plus
- Job `9cafb192-346` expanded the experiment to 8,192 ATLAS training pairs and 64 held-out ProofNet examples.
- Tightened the evaluator threshold to avoid counting visibly wrong but Lean-shaped statements as passes.
- Under the stricter threshold, the scaled ATLAS translator improved `pass_at_1` from 7.81 to 32.81 on the expanded setting.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.5h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1.0h | **GPU**: 1.8h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 12m | **GPU**: 2.1h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1.1h | **GPU**: 0.3h
- **Jobs**: 3 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**
