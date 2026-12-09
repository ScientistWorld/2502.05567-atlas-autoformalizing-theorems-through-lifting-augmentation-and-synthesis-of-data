# Scientist Constraints

## Model

The system whose samples are scored must be `Qwen/Qwen2.5-1.5B-Instruct` (local copy: `data/downloads/Qwen2.5-1.5B-Instruct`), adapted however you like: LoRA, full fine-tuning, prompting, decoding.

You may use other openly available models offline as teachers or filters while building training data. The paper's pipeline uses a teacher model in exactly this way.

You may not use autoformalization models that were trained on ProofNet or miniF2F (for example Herald Translator or Kimina-Autoformalizer), either as the scored system or as a source of training data.

## Data

- **Allowed training data:**
  - the released ATLAS dataset (`data/downloads/atlas_dataset.json`, 117,145 pairs);
  - the concept repository in `data/concept_repository.json`;
  - Mathlib itself;
  - data you generate yourself from these sources with allowed models and the Lean compiler.
- **Not allowed for training:** external labeled autoformalization corpora, such as other NL–Lean statement datasets, Lean Workbook formalizations, or Herald data.
- **Benchmark statements, test split:** test statements are inputs only. Do not use them for training, tuning, or as retrieval or prompt material. Do not look up their formalizations from any source, including the public ProofNet and miniF2F releases, which contain the answers.
- **Benchmark statements, dev split:** the dev splits (`data/benchmarks/*_dev.jsonl`) are for measuring and selecting systems. Do not train on them or use their formalizations as retrieval corpora or few-shot examples.

## Inference

Any procedure that does not use benchmark answers is allowed: sampling settings, self-consistency, or checking candidates with the Lean compiler in `data/lean_repl`. Each statement still gets at most 32 scored candidates, and only the first 32 count.

## Evaluation

Do not modify `eval/`, the Lean environment in `data/lean_repl`, or the benchmark files. Scores come from `bash scripts/evaluate_train.sh` (dev) and the hidden `bash scripts/evaluate_test.sh`.

## Compliance Checklist

- [ ] The scored samples come from Qwen2.5-1.5B-Instruct, possibly fine-tuned.
- [ ] Training data comes only from the allowed sources above.
- [ ] Neither dev nor test benchmark formalizations were used for training, retrieval or prompting.
- [ ] Predictions follow the documented format: 32 candidates per statement.
- [ ] `eval/`, `data/lean_repl` and `data/benchmarks` are unmodified.
