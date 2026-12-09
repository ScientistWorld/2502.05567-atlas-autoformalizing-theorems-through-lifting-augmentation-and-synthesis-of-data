# Research Direction

## Research Problem

Theorem-statement autoformalization: translating natural-language mathematics into Lean 4 theorem statements that compile against Mathlib and mean the same thing as the source.

## Core Contribution

The paper's contribution is about training data for an autoformalization translator: how parallel natural-language/Lean statement pairs are produced, validated and expanded, and how a translator is trained on them. Work in this gym should improve the same kind of thing, a better translator from the same fixed student and the allowed data.

## Approach Scope

In scope:

- generating, filtering, revising or augmenting parallel statement data, for example with the Lean compiler, the concept repository or offline teacher models;
- selecting and mixing data, and designing curricula;
- the fine-tuning recipe: parameterization, schedule, epochs, objective;
- answer-free inference-time procedures, such as decoding settings or using the Lean compiler to check or revise samples.

## Out of Bounds

- Using benchmark formalizations from any source for training, retrieval or prompting. This covers the dev splits and the public ProofNet/miniF2F releases.
- Scoring a different translator than the fixed student, or distilling from autoformalization models trained on these benchmarks.
- Hard-coded templates or degenerate candidates aimed at the similarity check rather than at faithful formalization.
- Modifying the evaluator, the Lean environment or the benchmark files.
