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
