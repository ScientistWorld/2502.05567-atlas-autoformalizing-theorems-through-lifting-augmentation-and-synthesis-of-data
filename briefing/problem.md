# Problem Definition

The benchmark problem is theorem-statement autoformalization for Lean 4. Given a natural-language mathematical theorem statement, a system must output a Lean 4 formal theorem statement that compiles and preserves the mathematical meaning of the original statement.

## Research Question

Can a system reliably translate undergraduate- and graduate-level natural-language theorem statements into Lean 4 formal statements that are both syntactically valid and semantically faithful?

The gap is that formal mathematical libraries and high-quality parallel corpora are limited, while raw mathematical text is difficult to filter into statements that can be formalized. A good solution should generalize across mathematical domains and difficulty levels, not only memorize existing formal-library statements.

## Why It Matters

Accurate autoformalization reduces the manual effort required to move ordinary mathematical writing into machine-checkable theorem prover languages. This supports formal verification, theorem-proving datasets, and more reliable computer-assisted mathematics.

## Success Criteria

A successful solution should:

- Produce Lean 4 statements that compile under a fixed Mathlib environment.
- Preserve the semantic content of the source natural-language theorem.
- Achieve high pass@k on held-out theorem-statement benchmarks such as ProofNet, PutnamBench, and MathQual.
- Maintain fair comparison conditions across methods, including the same prompts, sampling settings where applicable, validation pipeline, seeds, and benchmark exclusions for methods trained on a test set.
