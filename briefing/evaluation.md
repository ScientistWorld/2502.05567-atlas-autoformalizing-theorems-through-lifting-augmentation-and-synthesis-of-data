# Evaluation

How success is measured. This is a method-agnostic evaluation protocol for theorem-statement autoformalization systems targeting Lean 4.

## Metrics

- **pass@k:** Percentage of natural-language theorem statements for which at least one of `k` sampled candidate Lean 4 statements passes the validation pipeline. The paper reports `k = 1, 8, 32`; higher is better.
- **Compilation success:** A candidate must compile in Lean 4 with Mathlib available. Compilation is necessary but not sufficient for success.
- **Semantic agreement:** A compiling candidate is back-translated into natural language and compared with the original statement by an NLI-style mathematical equivalence check. The candidate is counted as successful only if it passes both compilation and semantic agreement.
- **Statistical significance:** The paper runs five evaluations with seeds 42, 43, 44, 45, and 46, reports mean pass@k, and uses a two-sided t-test with `p < 0.05` for significance claims.

## Baselines and Targets

Primary benchmark targets from the paper's Table 2:

| Dataset | Model | pass@1 | pass@8 | pass@32 |
| --- | --- | ---: | ---: | ---: |
| ProofNet | DeepSeek-V3 | 18.82 | 34.07 | 41.35 |
| ProofNet | Llama3.1-Initialization | 23.56 | 42.75 | 51.54 |
| ProofNet | Herald Translator | 31.43 | 64.85 | 78.57 |
| ProofNet | Paper target | 39.46 | 67.28 | 78.71 |
| PutnamBench | DeepSeek-V3 | 11.53 | 27.74 | 37.33 |
| PutnamBench | Llama3.1-Initialization | 19.30 | 45.58 | 62.16 |
| PutnamBench | Herald Translator | 20.36 | 52.56 | 71.35 |
| PutnamBench | Paper target | 23.16 | 55.51 | 72.93 |
| MathQual | DeepSeek-V3 | 4.90 | 13.42 | 17.29 |
| MathQual | Llama3.1-Initialization | 6.97 | 15.61 | 22.02 |
| MathQual | Herald Translator | 10.92 | 31.83 | 45.33 |
| MathQual | Kimina-Autoformalizer | 19.01 | 38.97 | 50.71 |
| MathQual | Paper target | 22.75 | 45.85 | 58.23 |

The paper target is the reported ATLAS Translator result. Kimina-Autoformalizer is not evaluated on ProofNet or PutnamBench because those datasets were used during its training.

Constraint and fairness targets:

- Compare under the same benchmark splits and validation pipeline.
- Report all three pass@k values, not only pass@1.
- Track data-efficiency or external-supervision constraints where relevant, such as number of parallel training statements and whether human Lean expert feedback is used.
- Treat validation as approximate: the paper's human audit of ProofNet validation-passed examples found false positives for all evaluated systems, so comparisons should rely on identical validation conditions.

## Evaluation Protocol

Use the three evaluation datasets from the paper:

- **ProofNet:** Undergraduate-level mathematical statements; the paper uses the version sourced from DeepSeek.
- **PutnamBench:** Competition-style mathematical statements.
- **MathQual:** 465 graduate-level natural-language statements collected from qualification examinations at multiple universities and categorized by Mathematics Subject Classification.

For each benchmark statement:

1. Generate candidate Lean 4 theorem statements from the natural-language input using the method being evaluated.
2. Compile each candidate in the fixed Lean 4 and Mathlib environment.
3. For compiling candidates, produce a natural-language back-translation using the fixed back-translation model/prompt.
4. Compare the original statement and back-translation with the fixed NLI-style semantic equivalence check.
5. Count the example as solved for pass@k if any of the first `k` candidates passes both compilation and semantic agreement.

Run the evaluation five times with seeds 42 through 46 and report mean pass@1, pass@8, and pass@32. Exclude or clearly mark benchmark/model combinations where the model was trained on that benchmark. For fair reproduction, keep decoding settings, prompt format, theorem naming conventions, Lean imports, and validation models consistent across compared systems.

## Local Gym Proxy

The packaged evaluator is artifact-based and method-agnostic: it reads generated Lean-style theorem statements from `predictions/<method>/<benchmark>.json` and writes `scoring/scores.json` without importing solution code. The scored local benchmarks are ProofNet and miniF2F, because both packaged benchmark slices include trusted reference formal statements.

Because the paper's full validation stack depends on external back-translation and NLI models, the local gym uses a lightweight proxy: a candidate must have theorem-like Lean structure and at least `0.65` normalized Lean-token F1 against the held-out reference statement to count as passing. This proxy is not a replacement for Lean/NLI validation in a full reproduction; it is the fixed, reusable scoring rule for this benchmark environment.
