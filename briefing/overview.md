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
