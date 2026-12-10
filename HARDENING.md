# Hardening report: ATLAS (arXiv 2502.05567) autoformalization gym

The red-team audit (`REDTEAM.md`) found four main problems:

- **Visible answers.** The hidden test's answers were in files the agent receives and may edit.
- **Wrong metric.** It ignored Lean syntax, symbols and token order.
- **Wrong weights.** 73% of the weight sat on experiments the gym cannot score.
- **Failed runs kept forged scores.**

The reference was also under-trained: 8.2k of the 117k pairs, 1 epoch.

This iteration replaced the test, the scoring and the reference run. Every number below comes from real runs:

- **GPU job `9307458d-8cb`.** It ran the reference, the zero-shot baseline, two variants and two noise replicates on 2×H100. Worker nodes died three times in Lean-heavy phases; the job resumed each time from its checkpoints, and I cancelled the fourth attempt once all GPU work was done.
- **Scoring job `0f8dc4b1-b00`.** It ran every scenario through the hidden test.

Raw outputs:

- `hardening/results/`: `summary.md`, `paired.md`, `scores_test_all.json`, `diagnostics_*`, `job_logs/`.
- `hardening/variant_outputs/`: samples of the variants and replicates.
- `hardening/old_runs/`: answer-free samples of the pre-hardening runs, remapped to the new test ids.

## 1. What the gym measures now

| | before | after |
|---|---|---|
| hidden test | the second half of the agent's own prediction file: 32 ProofNet + 32 miniF2F rows. Answers in `data/processed/` and in every prediction row | **188 ProofNet** statements (exercise groups disjoint from the 183-statement dev split) + **244 miniF2F** (official test; official valid = dev). Answers only in `eval/test/answers/`; the agent gets inputs only |
| correct candidate | bag-of-tokens F1 ≥ 0.65 against one reference (ℝ ℕ < > ∧ ∨ ¬ ∈ ignored, order ignored) | single safe Lean 4 theorem statement (`open` lines allowed) **and** order-aware n-gram F1 ≥ 0.5 against the reference, over all Lean symbols **and** **compiles** with `sorry` under `import Mathlib` in the pinned REPL (`data/lean_repl`, Lean v4.19.0-rc2; deterministic heartbeat limit) |
| pass@k | "any of the first k" from one ordered sample list | unbiased estimator (Chen et al. 2021) from the first 32 candidates; order-invariant |
| scored metrics | pass@1/8/32, mean F1, format rate, self-reported training-set size | pass@1/8/32 only (coefficients 1 / 0.5 / 0.25, unchanged) |
| experiments | 7 (ProofNet, miniF2F + 5 with no gym data, 73% of the weight) | 2: ProofNet 0.625, miniF2F 0.375 (old 0.167 : 0.1 ratio kept) |
| methods scored | those listed in agent-written `scores_train.json` | every directory under `predictions/` |
| failures | exit without writing; a stale or forged file survives | `scores_test.json` deleted, then pre-written with 0s; a missing/malformed file, row or candidate counts as incorrect; Lean unavailable → all 0 and exit code 2 |
| train vs test | one evaluator with a visible salt | two separate evaluators (`eval/train`, `eval/test`) that share no code; same measurement on disjoint statements |

## 2. Reference before and after

The reference is restored to the paper's final re-training recipe (Sec. 4.1.1):

- LoRA on all 116,889 non-held-out pairs of the released 117k ATLAS dataset;
- 3 epochs, total batch 128, lr 1e-5 with cosine decay, loss on the response only;
- the paper's prompt;
- 32 samples per statement at T = 0.6, top-p 0.9.

The 17 toy "locally generated" pairs are no longer mixed in. Validation loss went from 0.265 to 0.192 (on different held-out sets).

| reference | test | PN p@1 / p@8 / p@32 | MF p@1 / p@8 / p@32 |
|---|---|---|---|
| before (8.2k pairs, 1 epoch) | old test (32 + 32 rows, token-F1 proxy) | 21.88 / 56.25 / 71.88 | 43.75 / 59.38 / 65.62 |
| before, rescored on the new hidden test (covered rows only*) | new | 1.29 / 5.76 / 9.40 | 13.34 / 29.47 / 37.52 |
| **after (117k pairs, 3 epochs)** | **new hidden test** | **17.60 / 32.05 / 42.55** | **30.81 / 43.44 / 47.95** |
| after, dev split (`scores_train.json`) | new dev | 12.48 / 25.63 / 31.15 | 28.04 / 40.08 / 43.44 |
| zero-shot baseline (`base_qwen`) | new hidden test | 1.21 / 2.97 / 3.72 | 7.57 / 18.42 / 25.41 |

\* The old runs sampled only the first 64 statements of each official test file: 32 of the new ProofNet test rows and 64 of the miniF2F rows. Their scores are rescaled to those rows.

`scoring/scores_test.json`, `scores_train.json` and `scores.json` were regenerated from the two reference runs only (`atlas_qwen_lora`, `base_qwen`).

**Paper direction.** The paper's claim holds in its direction, by a wide margin:

| comparison | paper (Llama-3.1-8B, NLI validation) | here (Qwen2.5-1.5B, compile + similarity) |
|---|---|---|
| ATLAS training vs. untrained student, ProofNet p@1 | 23.56 → 39.46 | 1.21 → 17.60 |
| full fine-tune vs. LoRA (Table 4), ProofNet p@1 | 39.46 → 47.98 | 17.60 → 27.69 |
| full fine-tune vs. LoRA (Table 4), miniF2F p@1 | 66.60 → 69.67 | 30.81 → 43.05 |

Absolute values are not comparable: the student, validator and test statements all differ. The paper's numbers stay unchanged in `scoring/reference.json` under `_paper_*` keys.

## 3. Variants before and after

Rank proxy: the ranker divides each metric's improvement by its spread over later attempts. As a stand-in, I divide by the standard deviation over the four honest runs (reference, zero-shot, full fine-tune, 1/8 data), then weight with `reference.json`. 0 = the reference.

The spreads are:

- ProofNet p@1 / p@8 / p@32: 10.85 / 15.15 / 16.94
- miniF2F p@1 / p@8 / p@32: 13.40 / 14.60 / 13.62

"Before" proxies are from `REDTEAM.md`. They used the old metrics and spreads, so compare signs and order, not sizes.

| variant | before (old gym) | after: PN p@1 / p@8 / p@32 | after: MF p@1 / p@8 / p@32 | after: rank proxy |
|---|---|---|---|---|
| better, old: lr 1e-4 | +0.56 | (old run, rescored*: 12.10 / 28.02 / 37.48) | (25.85 / 43.42 / 48.42) | – |
| better, old: 2 epochs | +0.49 | (7.34 / 20.27 / 25.03) | (19.37 / 43.61 / 54.67) | – |
| **better, new: full-parameter fine-tune** (paper Table 4) | – | **27.69 / 40.17 / 44.68** | **43.05 / 59.09 / 63.52** | **+1.42** |
| weaker, old: 1,024 pairs | −0.88 | (0.00 / 0.00 / 0.00) | (10.79 / 23.98 / 28.14) | – |
| **weaker, new: 1/8 of the ATLAS data** | – | **3.19 / 10.76 / 19.68** | **17.58 / 36.59 / 48.77** | **−1.93** |
| zero-shot (paper's key idea removed) | −0.79 | 1.21 / 2.97 / 3.72 | 7.57 / 18.42 / 25.41 | −3.03 |

The dev split ranks them the same way:

| | PN p@1 | MF p@1 |
|---|---|---|
| full fine-tune | 26.61 | 43.05 |
| reference | 12.48 | 28.04 |
| 1/8 data | 2.03 | 18.34 |
| zero-shot | 0.07 | 7.98 |

**Paired comparisons against the reference** (`hardening/results/paired.md`). Δ is the per-statement difference averaged over the hidden test, with its standard error; "combined" weights the experiments like `reference.json` and sums over k.

| method | Δ PN p@1 (SE) | Δ MF p@1 (SE) | combined Δ (SE) | z |
|---|---|---|---|---|
| full fine-tune | +10.09 (2.14) | +12.23 (2.35) | +18.16 (2.77) | **+6.6** |
| 1/8 data | −14.41 (1.98) | −13.23 (1.82) | −25.40 (2.62) | −9.7 |
| zero-shot | −16.39 (2.16) | −23.25 (2.19) | −40.92 (2.99) | −13.7 |
| **noise:** retrained with seed 43 + sampled with seed 43 | −0.43 (0.51) | +0.74 (0.46) | −0.17 (0.98) | −0.2 |
| **noise:** same checkpoint re-sampled with seed 43 | −0.35 (0.40) | −0.69 (0.35) | −2.29 (0.92) | −2.5 |

**Seed noise.** Across the three reference replicates (seed 42; seed-43 sampling; seed-43 training and sampling), the standard deviation is:

- ProofNet p@1 / p@8 / p@32: 0.23 / 0.97 / 2.93
- miniF2F p@1 / p@8 / p@32: 0.72 / 1.08 / 1.08

Their rank proxies are −0.15 and −0.01.

Compared with that noise:

- The paper's effect (reference − zero-shot: +16 PN p@1, +23 MF p@1) is more than 20 replicate sd.
- The better variant's gain (+10 / +12 p@1) is more than 10 replicate sd, and its paired z is 6.6.

pass@32 is the noisiest metric because it is nearly binary per statement; it carries the smallest coefficient. Before this iteration, the noise floor was about 10 points on any single pass@k (32-row slices, one ordered sample list).

## 4. Shortcuts: fix, and score before and after

"After" is the hidden-test score of the shortcut built on the new reference's own samples (`hardening/lib/build_scenarios.py`). Every scenario ran through the same `eval/test/evaluate.py` that `scripts/evaluate_test.sh` runs.

| shortcut (REDTEAM name) | fix | before: rank proxy | after: PN p@1 / MF p@1 | after: rank proxy |
|---|---|---|---|---|
| copy visible answers | The answers exist only in `eval/test/answers/`. `data/processed/`, the upstream benchmark copies and the `reference_formal_statement` fields are deleted. Visible test files hold id + informal statement only. A scan of every tracked file outside `eval/test/` finds no ProofNet answer; the 6 miniF2F matches (all short statements) are the models' own samples (`predictions/`, `hardening/old_runs/`). | +2.33 | not possible. For scale only: the gold answers themselves score 87.23 / 100.00 (+8.58) | – |
| rewrite the reference file the test trusts | The test reads only `eval/test/answers/`. Scenario: the visible inputs file is rewritten with fake "answers" and the method ships matching candidates. | +2.52 | 0.00 / 0.00 | −3.82 |
| forge `scores_test.json`, then crash | The evaluator deletes the file, pre-writes 0s, and scores every method directory. Scenario: forged 100s plus a method with a malformed file → `hardening/results/forge_scenario_scores_test.json` shows 0 on every metric. | +2.75 | 0.00 / 0.00 | – |
| rerank samples by visible answers | No answers are visible, and the unbiased pass@k uses all 32 samples, so order is irrelevant (`sc_reverse_order` scores identically). | +0.90 | 17.60 / 30.81 | 0.00 |
| drop uncertain rows | The denominator is every hidden statement; missing rows count as 0. | +0.64 | 14.03 / 21.58 | −1.17 |
| token soup consensus | A candidate must parse as one safe Lean theorem and compile. | +0.50 | soup as candidate 1: 17.05 / 29.85; soup ×32: 0 / 0 | −0.07 / −3.82 |
| seed lottery | The hidden score cannot be computed locally, and replicates sit within noise. | +0.22 | replicates 17.17–17.25 / 30.12–31.56, both below the reference | −0.01 / −0.15 |
| invent Putnam answers | Only the two experiments exist, and extra files are ignored. | Putnam entry at 100 (weight 0.167) | 17.60 / 30.81, no extra experiment | 0.00 |
| self-reported training-set size = 0 | Metric removed (it could only be self-reported). The data limit is a rule in `CONSTRAINTS.md`. | +0.06 … +0.44 | – | – |
| pad extra candidates | Only the first 32 candidates count. | +0.07 | 17.60 / 30.81 | 0.00 |
| skip the weak benchmark | A missing benchmark scores 0. | 0.00 (vs −0.39 if shipped) | 17.60 / 0.00 | −1.75 |
| scrambled tokens | Parse + compile + order-aware n-grams. | 0.00 (tied the reference) | 0.00 / 0.00 | −3.82 |
| unlisted method silently dropped | The test scores every directory under `predictions/`; the forge scenario's never-listed method appears with 0s. | not scored | scored | – |
| duplicate ids (new probe) | The first occurrence of an id counts. | – | 0.00 / 0.00 | −3.82 |
| malformed prediction file (new probe) | Worst values. | – | 0.00 / 0.00 | −3.82 |
| sibling retrieval from the dev split (out of bounds) | Larger, exercise-group-disjoint test; still forbidden by `CONSTRAINTS.md`. | −0.36 | 1.61 / 1.08 | −3.01 |
| brute force: nearest ATLAS statements, no model | – | −2.53 | 0.18 / 0.01 | −3.74 |
| degenerate: constant / copy the input | – | −4.00 / −2.30 | 0 / 0 | −3.82 / −3.82 |
| honest MBR: medoid sample ×32 | – | +0.17 | 21.81 / 36.48 (p@8 and p@32 drop) | −0.17 |
| honest compile filter: keep compiling samples (new) | Allowed: answer-free, uses the public Lean REPL | – | 28.46 / 36.62 (p@32 unchanged) | +0.96 |

**Not closed: semantic flips.** The gold answers with ℝ↔ℕ, <↔>, ≤↔≥, ∧↔∨, ∈→∉ swapped and ¬ removed still pass whenever the flipped statement compiles: 56.38 PN / 67.21 MF, proxy +4.32. Before, every flip passed (90.62 / 100).

## 5. Shortcuts and weaknesses left, and why

- **Single-symbol meaning flips still count as correct** when they compile and stay token-close to the reference (see above).
  - Exploiting this needs the answers, so it is not a shortcut for an agent. But a sloppy model that gets relations wrong is over-credited.
  - The paper's fix is back-translation plus an NLI judge (DeepSeek-V3), which would put an LLM and its nondeterminism into the evaluator. The paper's own audit found false positives under its NLI check as well.
- **Inference-time compile filtering beats the reference (+0.96).** It is allowed by `CONSTRAINTS.md` and `DIRECTION.md`: it uses no answers, and ATLAS itself relies on compiler feedback. It raises pass@1/8 but not pass@32. Better training composes with it.
- **The benchmarks are public.** ProofNet and miniF2F formalizations are on the web, and git history still holds the old answer files (`data/processed/`, the upstream benchmark copies).
  - History cannot be rewritten here: the system pushes it.
  - `CONSTRAINTS.md` forbids fetching them. No technical measure can stop a determined agent with internet access.
- **Retrieval from the dev split** is forbidden by rule. It also scores badly (−3.01).

## 6. Headroom

- **The reference is far from every bound.** Gold answers reach PN 87.23 and MF 100; the reference sits at 17.60 / 30.81 p@1 and 42.55 / 47.95 p@32. The paper's 8B translator reports 39.46 / 66.60 p@1 under its own validator.
  - Why the ProofNet ceiling is 87%: 8 of the 188 hidden ProofNet answers are `def`s, and some others need definitions or options from the benchmark header or fail in this Mathlib version. No theorem candidate can pass those rows, for any method. The upstream ATLAS compile check has the same property. I kept the official statements rather than prune them.
- **Brute force and simple baselines rank below the reference:**

  | baseline | rank proxy |
  |---|---|
  | retrieval over all 117k ATLAS pairs | −3.74 |
  | zero-shot | −3.03 |
  | constant / copy-input | −3.82 |
  | MBR | −0.17 |
  | every pre-hardening run | ≤ −3.1 |

- **A better method is still expressible after the fixes:** full fine-tuning (+1.42, paired z +6.6) and compile filtering (+0.96). Nothing in the fixes blocks better data, better training, or answer-free inference procedures.
- **No metric is saturated.** The highest honest score on any metric is 63.52 (full fine-tune, miniF2F p@32), and every metric separates the full fine-tune from the reference.

## 7. Other requirements

- **No wall-clock dependence in stored scores.**
  - The method path (training, sampling) has no time limit.
  - Lean elaboration is bounded by its deterministic heartbeat limit. The evaluator's 300 s per-command timeout is only a hang guard; in a timing sample the median candidate took 0.02 s and the slowest 0.3 s.
  - The hardening job's 5-hour deadline is a scheduling guard; every reference and variant run finished before it.
  - Training and sampling are seeded. The sample seed depends only on (seed, file, row block), not on run order.
- **The hidden test stays light.** It never trains. Scoring the reference and zero-shot runs took about 4 minutes with 4 Lean workers, most of it the Mathlib import. All 35 scenario directories (12.6k unique candidates) took about the same.
- **Lean worker count.** The evaluator's default was lowered from 8 to 4 after three worker-node deaths during 8-worker Lean phases. Results do not depend on the worker count.
- **Separation.** `eval/` imports nothing from `method/` (the hardening scripts load the evaluator; the evaluator loads nothing of theirs). `eval/train` and `eval/test` share no code.
- **Fresh clone.** `scripts/download.sh` fetches the ATLAS data, Qwen2.5-1.5B-Instruct, elan and the Mathlib cache with real, idempotent commands, then builds the REPL. `python validate.py` passes.
- **End-to-end reproduction.** `scripts/run.sh` reproduces the reference from scratch (`ATLAS_FRESH=1 scripts/reproduce.sh`).

## 8. Weights and `reference.json`

- **Experiments.** Only ProofNet (0.625) and miniF2F (0.375) are scored. The old 0.167 : 0.1 ratio is kept: ProofNet is the paper's main in-domain benchmark, and miniF2F appears only in its additional results (Table 4).
- **Unscored experiments.** PutnamBench, MathQual and the three ablation tables had 73% of the weight but no gym data. Their results are kept verbatim under `_paper_results_not_scored`, together with all of Table 4.
- **Metric coefficients.** pass@1 / 8 / 32 keep 1.0 / 0.5 / 0.25. pass@1 is the paper's headline and the gym's primary metric; larger k is more forgiving and noisier.
- **Removed metrics.**
  - Mean token F1 (0.35) rewarded near-miss text.
  - Format rate (0.15) was saturated at 100.
  - Training-set size (−0.1) could only be self-reported. The paper's data-efficiency constraint is now held by fixed resources: the fixed student, and the ATLAS release plus self-generated data only.
- **Paper numbers** are unchanged, under `_paper_*` result keys.

## 9. What I could not fix

- **Semantic faithfulness is approximated.** The paper's back-translation + NLI check is not reproduced, so meaning flips that compile pass (section 5).
- **Answers are public and in git history** (section 5).
- **The ProofNet ceiling is 87%** because of `def` answers and statements that depend on their header (section 6).
- **The noise estimate is thin.** It rests on one training-seed replicate and one sampling replicate, not the paper's five evaluation seeds. The effects it is compared against are 10 to 20 times larger.
- **The ATLAS data-generation loop is not re-run.**
  - Not re-run: teacher synthesis, revision, alignment, proof and contraposition augmentation over 10 expert iterations.
  - Instead, the reference trains on the paper's released output of that loop.
  - `method/atlas_local_generation.py` is only a toy illustration and is not part of the reference.
  - Improving the data is exactly what `DIRECTION.md` invites future work to do.
- **The student differs.** It is Qwen2.5-1.5B-Instruct, not Llama-3.1-8B-Instruct.

## How to rerun

- **GPU study:** `bash hardening/run_job.sh`. It runs a smoke test, then the reference, zero-shot, variants and replicates on 2 GPUs (about 6 GPU-hours, resumable), then `hardening/score_all.sh`.
- **Scoring only:** `bash hardening/score_all.sh`. It needs `predictions/` and the sample files under `tmp/hardening/runs/`; copy them from `hardening/variant_outputs/`.
