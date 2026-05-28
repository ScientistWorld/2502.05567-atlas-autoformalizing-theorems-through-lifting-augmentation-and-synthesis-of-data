# Research Direction

## Research Problem

This gym studies theorem-statement autoformalization: translating natural-language mathematics into Lean 4 theorem statements that are syntactically plausible and semantically aligned with the source statement.

## Core Contribution

The paper's contribution is a concept-driven synthetic-data pipeline for improving an autoformalization student. Future work should improve the same kind of contribution: how parallel theorem-statement data is generated, filtered, augmented, or used to train a Lean translator.

## Approach Scope

In-scope changes include better concept sampling, higher-quality synthetic statement generation, improved compiler/error-feedback filtering, stronger formal-language augmentations, better curriculum or mixture design, and fine-tuning changes that use the fixed student and allowed data.

## Out of Bounds

- Replacing the task with proof search, theorem proving, or retrieval over benchmark answers.
- Beating the score by switching to a substantially larger or already specialized autoformalization model.
- Training on ProofNet held-out references or external labeled autoformalization corpora.
- Reporting success from hardcoded templates or memorized benchmark outputs rather than generated formal statements.
