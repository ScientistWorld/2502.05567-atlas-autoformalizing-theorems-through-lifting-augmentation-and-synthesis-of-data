# ATLAS: Autoformalizing Theorems through Lifting, Augmentation, and Synthesis of Data

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2502.05567"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2502.05567-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2502.05567](https://arxiv.org/abs/2502.05567) |
|:---|:---|
| **Domain** | Formal Methods / Mathematical Autoformalization / Lean 4 |
| **TL;DR** | ATLAS builds a large Lean 4 theorem-statement autoformalization dataset through concept-driven synthesis and formal-language augmentations, then trains a translator that improves pass@k on ProofNet, PutnamBench, and MathQual. |

## Summary

The paper addresses theorem-statement autoformalization: translating natural-language mathematical theorem statements into syntactically valid and semantically faithful Lean 4 statements. Its central contribution is ATLAS, a framework for generating parallel natural-language/formal-language statement pairs from a Mathlib-derived concept repository, iteratively improving a student translator with teacher-model revision and alignment checks, and expanding data through proof-state and contraposition-based augmentations. Running ATLAS for 10 iterations produces 117,145 undergraduate-level parallel statements: 54,641 synthetic, 22,103 proof-augmented, and 40,401 contraposition-augmented. A LoRA fine-tuned Llama3.1-8B-Instruct ATLAS Translator achieves state-of-the-art results over strong baselines on ProofNet, PutnamBench, and the paper's new graduate-level MathQual benchmark.

## Problem

Can a system reliably translate undergraduate- and graduate-level natural-language theorem statements into Lean 4 formal statements that are both syntactically valid and semantically faithful?

The gap is that formal mathematical libraries and high-quality parallel corpora are limited, while raw mathematical text is difficult to filter into statements that can be formalized. A good solution should generalize across mathematical domains and difficulty levels, not only memorize existing formal-library statements.

## The paper's method

ATLAS is a data-generation and training framework for Lean 4 theorem-statement autoformalization. Its main novelty is to start from Mathlib-derived mathematical concepts rather than from existing formal statements or scraped natural-language statements, then combine teacher-guided synthesis, compiler validation, semantic alignment filtering, and two formal-language-specific augmentation strategies to build a large parallel corpus.

## Key results of the paper

- ATLAS Translator reaches 39.46/67.28/78.71 pass@1/8/32 on ProofNet, 23.16/55.51/72.93 on PutnamBench, and 22.75/45.85/58.23 on MathQual.
- It outperforms Herald Translator on all reported ProofNet, PutnamBench, and MathQual metrics, with statistically significant gains except ProofNet pass@32.
- The paper reports that Herald used about 1,160k training pairs while ATLAS uses 117k pairs and no Lean 4 expert feedback during training; MathQual comparison also beats Kimina-Autoformalizer, which uses expert feedback.

## Run it

```bash
pip install sciworld
sw research 2502.05567 --mode innovate --agent claude-code
sw evaluate 2502.05567
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

