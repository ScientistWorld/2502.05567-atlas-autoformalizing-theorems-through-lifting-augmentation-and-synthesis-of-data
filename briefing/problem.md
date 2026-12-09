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
