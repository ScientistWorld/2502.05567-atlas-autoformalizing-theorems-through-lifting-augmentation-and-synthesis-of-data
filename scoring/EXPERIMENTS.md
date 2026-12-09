# Experiment Overview

## proofnet_autoformalization

Establishes whether a system translates unseen undergraduate-level theorem statements into Lean 4 statements that are both valid (they compile against Mathlib) and faithful (they agree with the benchmark's reference formalization).

pass@1 measures how often a single sample is right. pass@8 and pass@32 measure how often a small or larger budget of samples contains a right one.

This is the main test of the paper's claim: a translator trained on better parallel data should formalize textbook mathematics it has never seen more reliably than the untrained model.

## minif2f_autoformalization

The same question on unseen competition problems, a different style and domain from the textbook theorems. It establishes whether gains transfer beyond one benchmark's distribution rather than fitting it.
