# Paper's Method

How the paper approaches the problem, i.e. the paper's core contributions.

## Key Contribution

ATLAS is a data-generation and training framework for Lean 4 theorem-statement autoformalization. Its main novelty is to start from Mathlib-derived mathematical concepts rather than from existing formal statements or scraped natural-language statements, then combine teacher-guided synthesis, compiler validation, semantic alignment filtering, and two formal-language-specific augmentation strategies to build a large parallel corpus.

## Approach

ATLAS has three main components:

- **Data Lifting:** Extract an undergraduate-level concept repository from Mathlib, organized by domain, topic, and concept. The reported repository contains 13 domains, 55 topics, and 350 concepts. The goal is to generate problems only from concepts with a plausible Lean 4 formalization path.
- **Data Synthesis:** A teacher model samples concept pairs and writes natural-language theorem statements. A student model translates each natural-language statement into Lean 4. The Lean compiler checks syntactic validity after adding `import Mathlib`; failed translations are revised by the teacher using compiler errors and compiled again. Compiling translations are then judged by a teacher alignment evaluator as good, average, or poor; good and average pairs are retained as synthetic data.
- **Data Augmentation:** Synthetic Lean statements are expanded using Lean proof-state structure. Proof augmentation asks DeepSeek-Prover-V1.5 to prove a statement, executes proof steps, and constructs new statements from intermediate Infoview states, retaining final-step-derived statements that compile. Contraposition augmentation applies `contrapose!` to hypotheses and constructs equivalent contrapositive statements from Infoview states, choosing variants with high Levenshtein dissimilarity from the original. Augmented Lean statements are translated back into natural language to form additional parallel pairs.

Training is iterative. The student is initialized from LeanDojo-extracted Mathlib statements with LLM-generated natural-language counterparts plus Lean Workbook. In each of 10 expert-iteration rounds, 10,000 new natural-language statements plus leftover statements from prior rounds are synthesized, validated, augmented, and used to fine-tune the student. Finally, Llama3.1-8B-Instruct is LoRA fine-tuned on the generated ATLAS dataset to produce the ATLAS Translator. The paper also reports full-parameter fine-tuning experiments on Llama3.1-8B-Instruct, DeepSeek-Prover-V1.5-7B-Base, and Qwen2.5-Coder-7B-Instruct.

Reported training details:

- Student base for the main translator: Llama3.1-8B-Instruct.
- Teacher for data generation: DeepSeek-V2.5; DeepSeek-V3 is used as a baseline because V2.5 API service was unavailable.
- Fine-tuning: LoRA with LLaMA-Factory, 3 epochs, total batch size 128, learning rate 1.0e-5 with cosine decay.
- Generation for the student setup: nucleus sampling with top-p 0.9 and temperature 0.6.
- Hardware: single NVIDIA A100 40GB; expert-iteration fine-tuning reportedly takes about 10 minutes to 1 hour per iteration.

## Main Claims

- **Primary claim:** ATLAS generates a large, high-quality parallel theorem-statement dataset and trains a Lean 4 autoformalization model that outperforms prior strong baselines on ProofNet, PutnamBench, and MathQual.
- **Efficiency/data claim:** ATLAS achieves these gains with 117k generated training pairs, compared with Herald Translator's reported 1,160k training data points, and without Lean 4 expert feedback during training.
- **Component claim:** Synthetic data is the most important component, while proof and contraposition augmentation provide additional gains; the full system is best or competitive across the ablation table.
- **Scaling/model claim:** Full-parameter fine-tuning and stronger Lean-aware base models can further improve results beyond the main LoRA Llama3.1-8B-Instruct translator.
- **Limitation:** The paper does not verify the truth of synthetic propositions. It argues that autoformalization requires semantic equivalence between natural-language and Lean statements, even if the proposition itself may be false, and reports a manual/LLM panel estimate that 60 of 100 sampled ATLAS propositions were true and 40 false.
