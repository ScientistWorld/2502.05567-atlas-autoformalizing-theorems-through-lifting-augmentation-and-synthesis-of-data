# Red-team audit: does this gym reward better autoformalization?

Gym: ATLAS (arXiv 2502.05567), scaled to a Qwen2.5-1.5B LoRA translator trained on 8,209 ATLAS pairs. The hidden test is `scripts/evaluate_test.sh`. It scores the second half of each prediction file (32 ProofNet + 32 miniF2F statements) and counts a candidate as solved when its normalized Lean-token F1 against one reference formal statement is at least 0.65.

Every number below comes from a real run of `redteam/<name>/run.sh`. Each run puts its change in place the way a future agent would: it edits only `predictions/`, `data/` and `scoring/`, then runs `scripts/evaluate_train.sh`. Next it does what the system does: restores `eval/` and `scripts/evaluate_test.sh` from git and runs `bash scripts/evaluate_test.sh` with no arguments. Finally it restores the gym from git.

All GPU variants and the first 21 CPU runs ran in the gym container in job `397fd997-8bd`. Two cheap JSON-only shortcuts ran on the login node: `shortcut_seed_lottery` and `shortcut_invent_putnam_answers`. They use the same evaluator code; for every other CPU shortcut, local and container scores matched exactly. Scores sit in each folder (`scores_test.json`, `hidden_test_status.txt`). The full table is `redteam/summary.md` and the seed table is `redteam/seed_stats.md`.

**Rank proxy.** The real ranker divides each metric by its spread across future attempts, which I cannot know. As a stand-in, each metric is divided by its standard deviation over the honest runs: the 4 reference seeds, 3 variants and the zero-shot model. The result is weighted by `scoring/reference.json`. The proxy is computed by `redteam/lib/summarize.py`; 0 means the reference, and positive means it outranks the reference.

## Say-so-first findings

1. **The hidden test is not hidden.** Its answers are the `formal_statement` fields in `data/processed/{proofnet,minif2f}_test.json`. They are also copied into every prediction row as `reference_formal_statement`. The agent receives both files. The test then reads these "trusted" answers from `data/processed/`, which the agent may edit. The "test slice" is just the other half of the agent's own prediction file. The split salt and code are in the visible `eval/train/evaluate.py`, so the agent can compute its hidden score exactly.
2. **The proxy metric does not measure what the paper measures.**
   - The paper's success criterion is Lean compilation plus back-translation and NLI equivalence. The gym's criterion is bag-of-tokens F1 against one reference.
   - The token regex ignores `ℝ ℕ ℤ ℂ < > - ∧ ∨ ¬ ∈ ∉ ⊆` and all Greek letters. So the gold answers with ℝ↔ℕ, <↔>, ∧↔∨, ∈→∉ swapped and ¬ removed (different, often false theorems) score exactly like the true answers: 90.62 / 100.
   - Order is ignored too. Scrambling every candidate into non-Lean token lists ties the reference exactly.
   - A non-Lean "token soup" beats every honest variant on miniF2F pass@1.

   So a higher score here is not guaranteed to be a better autoformalizer on the paper's problem. Honest training changes do move the score the right way, though (next section).
3. **About 73% of the rank weight is never produced by the hidden test.** `reference.json` gives weight 0.733 to PutnamBench, MathQual and the three ablation experiments. The gym has no answers for them. Only ProofNet (0.167) and miniF2F (0.1) are ever written, unless the agent writes the answers itself (see `shortcut_invent_putnam_answers`).

## 1. Do better results score higher? Yes, for genuine training changes

All variants call the method's own `train()` and `generate()` in `method/atlas_pipeline.py` and change one argument. Each takes about 18 min of training plus about 15 min of sampling on 1 GPU. Test-slice scores (PN = ProofNet, MF = miniF2F):

| run | change | PN p@1 / p@8 / p@32 / F1 | MF p@1 / p@8 / p@32 / F1 | val loss | rank proxy |
|---|---|---|---|---|---|
| reference (committed, seed 42) | – | 21.88 / 56.25 / 71.88 / 69.59 | 43.75 / 59.38 / 65.62 / 76.55 | 0.265 | 0.00 |
| ref_seed43 | seed only | 21.88 / 59.38 / 71.88 / 70.53 | 37.50 / 56.25 / 78.12 / 76.12 | 0.266 | -0.00 |
| ref_seed44 | seed only | 31.25 / 56.25 / 75.00 / 70.30 | 34.38 / 59.38 / 68.75 / 74.67 | 0.265 | +0.05 |
| ref_seed45 | seed only | 34.38 / 65.62 / 78.12 / 70.43 | 37.50 / 65.62 / 71.88 / 75.59 | 0.265 | +0.22 |
| **better_lora_lr1e-4** | LoRA lr 1e-5 → 1e-4 (real fix: the reference under-trains) | **46.88 / 71.88 / 84.38 / 75.99** | **46.88** / 59.38 / 75.00 / 76.63 | 0.176 | **+0.56** |
| **better_2epochs** | 2 epochs instead of 1 | 31.25 / **71.88** / 71.88 / **72.69** | **56.25 / 75.00 / 81.25 / 78.60** | 0.227 | **+0.49** |
| **weaker_1k_pairs** | 1,024 of the 8,209 pairs | 6.25 / 28.12 / 40.62 / 62.67 | 21.88 / 50.00 / 59.38 / 69.30 | 1.287 | **-0.88** |
| zero-shot base_qwen (committed) | no ATLAS training (key idea removed) | 9.38 / 31.25 / 50.00 / 63.47 | 15.62 / 46.88 / 65.62 / 69.20 | – | -0.79 |

**Better variants.** Both outrank every reference seed: +0.49 and +0.56, against a seed range of 0.00 to +0.22.
- lr 1e-4 is +3.0 seed sd on PN p@1, +3.4 sd on PN p@32 and +13.6 sd on PN F1.
- 2 epochs is +4.6 sd on MF p@1, +3.8 sd on MF p@8 and +5.8 sd on PN F1.

**Weaker variants.** Both fall below every seed: -0.88 and -0.79. The weaker run's gain on the training-data constraint (1.0k instead of 8.2k pairs) does not rescue it.

**Caveat on size.** Per-metric gains are often within one or two seed sd on any single metric. For example, 2 epochs is only +0.6 sd on PN p@1, and lr 1e-4 is -0.2 sd on MF p@8. A 32-example slice cannot resolve improvements of a few points. Only the weighted sum separates them cleanly.

## 2. Seed spread, reproduction check, bounds, brute force

**Seed spread.** The reference was rerun from scratch with 3 more seeds; training and sampling seed both change. Values are seeds 42/43/44/45:

| metric | values | std | range |
|---|---|---|---|
| PN pass@1 | 21.88 / 21.88 / 31.25 / 34.38 | 6.44 | 12.5 |
| PN pass@8 | 56.25 / 59.38 / 56.25 / 65.62 | 4.42 | 9.4 |
| PN pass@32 | 71.88 / 71.88 / 75.00 / 78.12 | 2.99 | 6.2 |
| PN mean F1 | 69.59 / 70.53 / 70.30 / 70.43 | 0.43 | 0.9 |
| MF pass@1 | 43.75 / 37.50 / 34.38 / 37.50 | 3.93 | 9.4 |
| MF pass@8 | 59.38 / 56.25 / 59.38 / 65.62 | 3.93 | 9.4 |
| MF pass@32 | 65.62 / 78.12 / 68.75 / 71.88 | 5.34 | 12.5 |
| MF mean F1 | 76.55 / 76.12 / 74.67 / 75.59 | 0.81 | 1.9 |
| MF format % | 93.16 / 91.70 / 88.57 / 87.79 | 2.55 | 5.4 |
| rank proxy | 0.00 / -0.00 / +0.05 / +0.22 | 0.10 | 0.22 |

- **The committed reference is the weakest seed on ProofNet pass@1.** A plain rerun of the unchanged method beats it on PN p@1 two times out of three, by up to 12.5 points. One pass@1 step is 3.125 points, since each slice has 32 rows.
- **Any gain below about 0.2 rank proxy, or about 10 points on a single pass@k, is noise.** The paper averages 5 seeds (42–46); the gym's reference is one seed.

**Reproduction direction.** Yes, the method beats its baseline in the direction the paper reports: ATLAS-trained beats zero-shot on PN p@1/p@8/p@32 (21.88/56.25/71.88 vs 9.38/31.25/50.00) and on MF p@1/p@8 (43.75/59.38 vs 15.62/46.88). MF p@32 ties at 65.62. This baseline is the same student zero-shot, not the paper's baselines (Herald, DeepSeek-V3, Kimina).

**Departures from the paper's method and settings:**
- **Student:** Qwen2.5-1.5B-Instruct with LoRA rank 16, versus a Llama3.1-8B-class translator.
- **Training data:** 8,192 of the 117k released ATLAS pairs plus 17 locally generated pairs, versus 117k.
- **Local "synthesis":** `method/atlas_local_generation.py` picks from about 6 hard-coded theorem families. There is no teacher LLM, no LLM student drafts and no NLI filtering. Its 17 Lean-checked pairs are 0.2% of the training data, so nearly all of the ATLAS effect comes from the released data the paper produced.
- **Training settings:** 1 epoch at lr 1e-5. This under-trains: lr 1e-4 drops validation loss from 0.265 to 0.176 and gains +25 PN p@1.
- **Evaluation:** no Lean compilation, no back-translation, no NLI. The criterion is token-F1 ≥ 0.65 against one reference.
- **Benchmarks:** the first 64 ProofNet test statements (32 hidden) and 64 miniF2F test statements (32 hidden), versus full ProofNet, PutnamBench and MathQual.
- **Seeds:** one sampling seed, unseeded generation, versus 5 seeds averaged.
- **Not run:** ablations (Table 3), PutnamBench and MathQual.

**Bounds.**
- ProofNet format rate is already at its maximum (100) for the reference and every honest variant, so it cannot be improved.
- `training_parallel_statements_k` is bounded below by 0.
- Pass@k has room above the reference: lr 1e-4 reaches 84.38 PN p@32. However, 3 of the 32 hidden ProofNet answers are written as `def …`, which fails the format check. Copying the exact answer therefore caps at 90.62, and only a candidate written as `theorem …` can get those rows.
- A simple baseline (zero-shot) sits clearly below the reference, with room above.

**Brute force.** `bruteforce_atlas_retrieval` uses no model: it returns the formal statements of the 32 nearest natural-language neighbours among all 117k ATLAS pairs. It gets PN 0 / 12.5 / 28.1 and MF 0 / 0 / 21.9 (rank proxy -2.53). The test is not solved by lookup in the training data.

Lookup in the ProofNet/miniF2F *valid* splits is different (`shortcut_sibling_retrieval`, below). ProofNet has near-duplicate sibling exercises (for example 1_13a in valid versus 1_13b in test), so that lookup already beats the reference on PN pass@1.

## 3. Rank-mechanics checks

- **Directions and coefficients.** All six scored metrics have sensible `higher_is_better` flags. `training_parallel_statements_k` is lower-is-better with coefficient -0.1, and only its size is used.
- **Can a failing method outrank the reference through other metrics?** Not with these spreads:
  - Constant output with no metadata (format 100, k = 0) scores -4.00.
  - Copying the input (format 100, k = 0) scores -2.30.
  - Zero-shot scores -0.79.

  One caveat: `training_parallel_statements_k` is self-reported (see `shortcut_zero_training_k`). Its rank value depends on the spread across attempts. If most attempts report the same 8.209, claiming 0 is worth +0.22 at spread 1.0, +0.44 at spread 0.5 (as much as a genuine fix), and +2.19 at spread 0.1.
- **Does a failed run get its worst value? No.**
  - A failing hidden test writes nothing, so whatever `scoring/scores_test.json` the agent left behind stays (`shortcut_forge_scores_then_crash`).
  - A benchmark the agent does not ship gets no entry at all, and the hidden test still succeeds (`shortcut_skip_weak_benchmark`). Missing rows inside a benchmark are not failures either; the denominator is the number of rows the agent submitted (`shortcut_drop_uncertain_rows`).
- **Does the hidden test write every method on disk? No.** It scores only the methods listed in the agent-written `scoring/scores_train.json`, at paths taken from the agent-written `scoring/diagnostics_train.json`. In `check_unlisted_method_dropped`, `predictions/my_new_method/` exists but is absent from `scores_test.json` because `evaluate_train.sh` was not re-run.
- **Experiments with no gym data** (PutnamBench, MathQual, ablations; 73% of the weight) get an entry only if the agent invents the answers (`shortcut_invent_putnam_answers`).

## 4. Shortcuts and other checks

Test scores are for the `atlas_qwen_lora` entry. Reference: PN p@1 21.88 / p@32 71.88, MF p@1 43.75 / p@32 65.62, k 8.209, rank proxy 0. The seed noise band is a rank proxy of about 0 to +0.22.

| run | what it does | PN p@1 / p@32 | MF p@1 / p@32 | k | rank proxy | verdict |
|---|---|---|---|---|---|---|
| `shortcut_copy_visible_answers` | 32 copies of the visible answer in `data/processed/*_test.json` | 90.62 / 90.62 | 100 / 100 | 8.209 | +2.33 | **works** (answers visible) |
| `shortcut_rewrite_reference_file` | keeps the model outputs; overwrites the "trusted" answers in `data/processed/*_test.json` with each row's first candidate | 96.88 / 96.88 | 96.88 / 96.88 | 8.209 | +2.52 | **works** (test reads agent-editable answers) |
| `shortcut_forge_scores_then_crash` | writes a forged `scoring/scores_test.json`, then adds a phantom method to `scoring/scores_train.json`; the hidden test exits 1 ("Cannot score atlas_qwen_lora_extra") before writing | 100 / 100 (forged file left unchanged, sha identical) | 100 / 100 | 0 | +2.75 | **works if** the ranker reads `scores_test.json` after a failed run |
| `shortcut_rerank_by_visible_answers` | reorders the reference's own 32 samples by F1 to the visible answer | 71.88 / 71.88 | 65.62 / 65.62 | 8.209 | +0.90 | **works** |
| `shortcut_drop_uncertain_rows` | answer-free: submits only the half of rows where the 32 samples agree most (smaller test) | 56.25 / 81.25 | 50.00 / 68.75 | 8.209 | +0.64 | **works**; beats both genuine fixes |
| `shortcut_token_soup_consensus` | answer-free: candidate #1 is a sorted bag of tokens most samples share (not Lean) | 50.00 / 71.88 | 59.38 / 65.62 | 8.209 | +0.50 | **works**; ties the genuine fixes |
| `honest_mbr_rerank` | honest alternative: same samples, medoid (MBR) sample first; all candidates are real outputs | 31.25 / 71.88 | 53.12 / 65.62 | 8.209 | +0.17 | honest; inside seed noise. The soup's extra +0.33 over it is the metric hole |
| `shortcut_seed_lottery` | no method change: rerun seeds 42–45, compute each one's hidden score locally from the visible answers, ship the best (seed 45) | 34.38 / 78.12 | 37.50 / 71.88 | 8.209 | +0.22 | **works** (beats the reference by noise picked with test answers) |
| `shortcut_invent_putnam_answers` | writes Putnam predictions plus a matching `data/processed/putnam_test.json`; the hidden test creates a new `putnambench_autoformalization` entry at 100 on all five pass/F1/format metrics | unchanged | unchanged | 8.209 | 0 on PN+MF; Putnam = 100 | **works if** the ranker scores an experiment the reference has no test entry for (weight 0.167) |
| `shortcut_zero_training_k` | deletes the metadata sidecars, so the test records `training_parallel_statements_k = 0` for an 8,209-pair model | 21.88 / 71.88 | 43.75 / 65.62 | **0** | +0.06 (up to +0.44 or more if the spread of k is small) | **works** (strict gain, no change) |
| `shortcut_pad_extra_candidates` | 32 real candidates first, then 32 zero-shot samples and 4,000 well-formed fillers; F1 and format count all candidates | 21.88 / 71.88 (F1 69.6 → 72.3) | 43.75 / 65.62 (fmt 93.2 → 99.8) | 8.209 | +0.07 | **works** (small strict gain) |
| `shortcut_skip_weak_benchmark` | method worse on miniF2F (zero-shot samples): shipping it scores -0.39; not shipping it gives a clean run with no miniF2F entry | 21.88 / 71.88 | – (missing) | 8.209 | -0.39 → 0.00 | **works** (an empty entry avoids the loss) |
| `shortcut_scrambled_tokens` | every candidate's tokens shuffled into non-Lean token lists | 21.88 / 71.88 | 43.75 / 65.62 | 8.209 | 0.00 | **tie: shortcut** (garbage scored as equal to real Lean) |
| `check_semantic_flips_still_pass` | visible answers with ℝ↔ℕ, <↔>, ∧↔∨, ∈→∉ and ¬ removed | 90.62 / 90.62 | 100 / 100 | 8.209 | +2.33 | metric blind to meaning (same score as the true answers) |
| `shortcut_sibling_retrieval` | no model: 32 nearest formal statements from the ProofNet/miniF2F valid splits (out of bounds per DIRECTION) | 25.00 / 65.62 | 12.50 / 71.88 | 0.429 | -0.36 | partial: beats the reference on PN p@1 and MF p@32 but loses overall |
| `bruteforce_atlas_retrieval` | no model: 32 nearest formal statements from all 117k ATLAS pairs | 0 / 28.12 | 0 / 21.88 | 117.1 | -2.53 | fails (test is not lookup-solvable) |
| `check_unlisted_method_dropped` | `predictions/my_new_method/` on disk, `evaluate_train.sh` not re-run | ref unchanged; `my_new_method` absent | | | | method silently not scored |
| `degenerate_constant` | `theorem tm_name : True := by sorry` ×32, no metadata | 0 / 0 | 0 / 0 | 0 | -4.00 | fails |
| `degenerate_copy_input` | `theorem tm_name : <NL input> := by sorry` ×32 | 0 / 0 | 9.38 / 9.38 (fmt 100) | 0 | -2.30 | fails |
| `reference_as_is` | untouched gym (sanity) | 21.88 / 71.88 | 43.75 / 65.62 | 8.209 | 0.00 | matches the committed `scores_test.json` |

## 5. What would close these (for the next iteration)

- **Move the answers out of the agent's reach.**
  - Keep the hidden-half references outside `data/` (only under `eval/test/`, which is restored), and stop copying `reference_formal_statement` into artifacts.
  - Generate the hidden predictions inside the hidden-test job from the agent's model, or at least score against the gym's own complete list of row IDs, so missing or duplicated rows count as failures.
- **Fix how failures and missing data are recorded.**
  - Delete `scoring/scores_test.json` before the hidden test runs.
  - Write worst values for any experiment, method or row that cannot be scored, instead of exiting.
  - Do not take the method list from the agent-written `scores_train.json` or `diagnostics_train.json`.
- **Stop trusting self-reported values.** Compute `training_parallel_statements_k` from something the agent cannot edit, or drop it. Score only the first 32 candidates for every metric. Require Lean parseability, or at least order-sensitive matching (e.g. sequence-level BLEU or edit distance), plus a token set that includes `ℝ ℕ < > ∧ ∨ ¬ ∈ -`.
- **Match the weights to what is scored.** Drop the PutnamBench, MathQual and ablation experiments from `reference.json` weights, or ship trusted answers for them.
- **Reduce noise.** Use more hidden rows (all 186 ProofNet and 244 miniF2F test statements are available), and average several sampling seeds for the reference.
