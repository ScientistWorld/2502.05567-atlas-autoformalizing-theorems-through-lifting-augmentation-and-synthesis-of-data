#!/usr/bin/env python3
"""ATLAS Translator training and sampling (scaled reproduction of arXiv 2502.05567).

The paper's final stage ("Final Re-training", Sec. 4.1.1) fine-tunes the student
on the ATLAS dataset with LoRA via LLaMA-Factory: 3 epochs, total batch size 128,
learning rate 1e-5 with cosine decay, loss on the response only, the paper's
NL->Lean translation prompt (Appendix F), and nucleus sampling with top-p 0.9,
temperature 0.6 at evaluation. This module runs that recipe on the released
117,145-pair ATLAS dataset with a smaller student (Qwen2.5-1.5B-Instruct).

Commands
  train     fine-tune (LoRA by default, --full-finetune for full-parameter)
  generate  sample 32 candidates per benchmark statement into predictions/<method>/

A plain PyTorch loop is used instead of the HF Trainer so that each run can be
pinned to one GPU with --device (no CUDA_VISIBLE_DEVICES), and so that it can
resume from its own checkpoints after a job is killed.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import time
from pathlib import Path

PROMPT = """You are an expert in the Lean4 theorem prover. Your task is to translate theorems from natural language into formal Lean4 statements. Please follow these guidelines:
1. Carefully analyze the given theorem in natural language.
2. Translate it into a correct and precise Lean4 formal statement.
3. Use the following format for your response:
theorem tm_name :
{{The theorem's Lean4 formal statement}}
:= by sorry
4. Focus solely on the translation. Do not attempt to prove the theorem or provide additional explanations.
5. Ensure that your translation accurately captures all the mathematical concepts and relationships expressed in the natural language version.
6. Use appropriate Lean4 syntax, including correct use of quantifiers, implications, and mathematical symbols.
7. If the theorem involves specific mathematical structures (e.g., groups, rings, topological spaces), use the corresponding Lean4 definitions and notations.
Remember, the goal is to create a syntactically correct and semantically accurate formalization in Lean4. Your translation should be faithful to the meaning of the original theorem while adhering to Lean4 conventions and best practices.
Now please begin by carefully reading the natural language statement provided, and then proceed with your translation into Lean4.
{informal_statement}"""

MODEL = "data/downloads/Qwen2.5-1.5B-Instruct"
ATLAS_DATA = "data/downloads/atlas_dataset.json"
BENCH_DIR = "data/benchmarks"
INPUT_FILES = {
    ("proofnet", "dev"): "proofnet_dev.jsonl",
    ("proofnet", "test"): "proofnet_test_inputs.jsonl",
    ("minif2f", "dev"): "minif2f_dev.jsonl",
    ("minif2f", "test"): "minif2f_test_inputs.jsonl",
}


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def read_jsonl(path):
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def strip_imports(formal_statement: str) -> str:
    formal_statement = formal_statement.replace("```lean", "").replace("```", "").strip()
    formal_statement = re.sub(r"^\s*import\s+\S+\s*$", "", formal_statement, flags=re.MULTILINE)
    return formal_statement.strip()


def user_message(informal_statement: str) -> list[dict]:
    return [{"role": "user", "content": PROMPT.format(informal_statement=informal_statement)}]


def atlas_split(seed: int, valid_size: int, train_size: int) -> tuple[list[dict], list[dict]]:
    """Deterministic split of the released ATLAS dataset: a small held-out set for
    validation loss, the rest (or its first `train_size` pairs) for training."""
    data = read_json(ATLAS_DATA)
    rng = random.Random(seed)
    rng.shuffle(data)
    valid, train = data[:valid_size], data[valid_size:]
    if train_size:
        train = train[:train_size]
    return train, valid


# --------------------------------------------------------------------------------------
# Training
# --------------------------------------------------------------------------------------


def encode(records, tokenizer, max_length: int):
    """Chat-format each pair as LLaMA-Factory does: prompt and response are tokenized
    separately and concatenated; labels cover only the response and its end-of-turn token."""
    im_end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    examples = []
    for record in records:
        prompt_ids = tokenizer.apply_chat_template(
            user_message(record["informal_statement"]), tokenize=True, add_generation_prompt=True
        )
        response_ids = tokenizer.encode(strip_imports(record["formal_statement"]), add_special_tokens=False) + [im_end]
        ids = (list(prompt_ids) + response_ids)[:max_length]
        labels = ([-100] * len(prompt_ids) + response_ids)[:max_length]
        if all(label == -100 for label in labels):
            continue
        examples.append((ids, labels))
    return examples


def length_grouped_batches(lengths: list[int], micro_batch: int, seed: int) -> list[list[int]]:
    """Shuffle, then sort inside mega-batches by length (like HF group_by_length) to limit padding."""
    rng = random.Random(seed)
    order = list(range(len(lengths)))
    rng.shuffle(order)
    mega = micro_batch * 64
    batches = []
    for start in range(0, len(order), mega):
        chunk = sorted(order[start:start + mega], key=lambda i: -lengths[i])
        batches.extend(chunk[i:i + micro_batch] for i in range(0, len(chunk), micro_batch))
    rng.shuffle(batches)
    return batches


def collate(examples, indices, pad_id, device):
    import torch

    width = max(len(examples[i][0]) for i in indices)
    ids = torch.full((len(indices), width), pad_id, dtype=torch.long)
    labels = torch.full((len(indices), width), -100, dtype=torch.long)
    mask = torch.zeros((len(indices), width), dtype=torch.long)
    for row, i in enumerate(indices):
        seq, lab = examples[i]
        ids[row, : len(seq)] = torch.tensor(seq)
        labels[row, : len(lab)] = torch.tensor(lab)
        mask[row, : len(seq)] = 1
    return ids.to(device), labels.to(device), mask.to(device)


def train(args: argparse.Namespace) -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

    out = Path(args.output_dir)
    if (out / "training_metadata.json").exists():
        print(f"[train] {out} already finished", flush=True)
        return
    out.mkdir(parents=True, exist_ok=True)
    device = torch.device(args.device)
    torch.cuda.set_device(device)
    torch.manual_seed(args.seed)

    tokenizer = AutoTokenizer.from_pretrained(args.model_path, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.model_path,
        torch_dtype=torch.float32 if args.full_finetune else torch.bfloat16,
        local_files_only=True,
        attn_implementation="sdpa",
    )
    model.config.use_cache = False
    if not args.full_finetune:
        from peft import LoraConfig, get_peft_model

        model = get_peft_model(
            model,
            LoraConfig(
                r=args.lora_rank,
                lora_alpha=args.lora_alpha,
                lora_dropout=args.lora_dropout,
                bias="none",
                task_type="CAUSAL_LM",
                target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            ),
        )
    model.to(device)
    if args.gradient_checkpointing:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()

    train_records, valid_records = atlas_split(args.seed, args.valid_size, args.train_size)
    t0 = time.time()
    train_ex = encode(train_records, tokenizer, args.max_length)
    valid_ex = encode(valid_records, tokenizer, args.max_length)
    print(f"[train] encoded {len(train_ex)} train / {len(valid_ex)} valid pairs in {time.time() - t0:.0f}s", flush=True)

    gpu_gb = torch.cuda.get_device_properties(device).total_memory / 1e9
    micro = args.micro_batch or (16 if gpu_gb >= 70 else 8 if gpu_gb >= 35 else 4)
    if args.full_finetune and not args.micro_batch:
        micro = max(4, micro // 2)
        if gpu_gb < 70 and not args.gradient_checkpointing:
            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    accum = max(1, args.total_batch // micro)
    # A micro-batch of unusually long pairs is run in smaller chunks (same gradient, bounded memory).
    token_budget = micro * args.tokens_per_example
    lengths = [len(ids) for ids, _ in train_ex]
    epoch_batches = [length_grouped_batches(lengths, micro, args.seed + epoch) for epoch in range(math.ceil(args.epochs))]
    steps_per_epoch = math.ceil(len(epoch_batches[0]) / accum)
    total_steps = math.ceil(steps_per_epoch * args.epochs)
    schedule = [b for epoch in epoch_batches for b in epoch][: total_steps * accum]
    print(f"[train] micro={micro} accum={accum} (total batch {micro * accum}) steps={total_steps} gpu={gpu_gb:.0f}GB", flush=True)

    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.learning_rate, weight_decay=0.0, betas=(0.9, 0.999), eps=1e-8)
    scheduler = get_cosine_schedule_with_warmup(optimizer, math.ceil(args.warmup_ratio * total_steps), total_steps)

    step = 0
    ckpt = out / "resume.pt"
    if ckpt.exists():
        state = torch.load(ckpt, map_location="cpu", weights_only=False)
        trainable = {n: p for n, p in model.named_parameters() if p.requires_grad}
        for name, tensor in state["params"].items():
            trainable[name].data.copy_(tensor.to(device))
        optimizer.load_state_dict(state["optimizer"])
        scheduler.load_state_dict(state["scheduler"])
        step = state["step"]
        print(f"[train] resumed at step {step}", flush=True)

    def save_resume() -> None:
        trainable = {n: p.detach().cpu() for n, p in model.named_parameters() if p.requires_grad}
        tmp = out / "resume.pt.tmp"
        torch.save({"params": trainable, "optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(), "step": step}, tmp)
        os.replace(tmp, ckpt)

    def valid_loss() -> float:
        model.eval()
        total, count = 0.0, 0
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            order = sorted(range(len(valid_ex)), key=lambda i: len(valid_ex[i][0]))
            for i in range(0, len(order), micro):
                ids, labels, mask = collate(valid_ex, order[i:i + micro], tokenizer.pad_token_id, device)
                loss = model(input_ids=ids, attention_mask=mask, labels=labels).loss
                total += loss.item() * len(order[i:i + micro])
                count += len(order[i:i + micro])
        model.train()
        return total / max(count, 1)

    model.train()
    log_loss, log_n, t_start, start_step = 0.0, 0, time.time(), step
    while step < total_steps:
        optimizer.zero_grad(set_to_none=True)
        for micro_index in range(accum):
            position = step * accum + micro_index
            if position >= len(schedule):
                break
            indices = schedule[position]
            width = max(len(train_ex[i][0]) for i in indices)
            per_chunk = max(1, token_budget // width)
            micro_loss = 0.0
            for c in range(0, len(indices), per_chunk):
                chunk = indices[c:c + per_chunk]
                ids, labels, mask = collate(train_ex, chunk, tokenizer.pad_token_id, device)
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    loss = model(input_ids=ids, attention_mask=mask, labels=labels).loss
                share = len(chunk) / len(indices)
                (loss * share / accum).backward()
                micro_loss += loss.item() * share
            log_loss += micro_loss
            log_n += 1
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        optimizer.step()
        scheduler.step()
        step += 1
        if step % args.log_steps == 0 or step == total_steps:
            rate = (step - start_step) / max(time.time() - t_start, 1e-6)
            print(f"[train] step {step}/{total_steps} loss {log_loss / max(log_n, 1):.4f} lr {scheduler.get_last_lr()[0]:.2e} "
                  f"({rate * 3600:.0f} steps/h)", flush=True)
            log_loss, log_n = 0.0, 0
        if step % args.save_steps == 0 and step < total_steps:
            save_resume()
        if args.stop_after_steps and step >= args.stop_after_steps and step < total_steps:
            save_resume()
            print(f"[train] stopping at step {step} (--stop-after-steps); resumable", flush=True)
            return

    vloss = valid_loss()
    print(f"[train] done: valid loss {vloss:.4f} in {time.time() - t_start:.0f}s", flush=True)
    if args.full_finetune:
        model.to(torch.bfloat16).save_pretrained(out, safe_serialization=True)
    else:
        model.save_pretrained(out)
    tokenizer.save_pretrained(out)
    write_json(
        out / "training_metadata.json",
        {
            "base_model": args.model_path,
            "finetune": "full" if args.full_finetune else "lora",
            "train_pairs": len(train_ex),
            "valid_pairs": len(valid_ex),
            "valid_loss": vloss,
            "epochs": args.epochs,
            "total_batch": micro * accum,
            "micro_batch": micro,
            "learning_rate": args.learning_rate,
            "lr_schedule": "cosine",
            "warmup_ratio": args.warmup_ratio,
            "max_length": args.max_length,
            "lora_rank": None if args.full_finetune else args.lora_rank,
            "lora_alpha": None if args.full_finetune else args.lora_alpha,
            "lora_dropout": None if args.full_finetune else args.lora_dropout,
            "seed": args.seed,
            "steps": total_steps,
        },
    )
    if ckpt.exists():
        ckpt.unlink()


# --------------------------------------------------------------------------------------
# Sampling
# --------------------------------------------------------------------------------------


def extract_theorem(text: str) -> str:
    text = text.replace("```lean4", "").replace("```lean", "").replace("```", "").strip()
    pos = text.find("theorem")
    if pos >= 0:
        prefix = "\n".join(line for line in text[:pos].splitlines() if line.strip().startswith("open "))
        text = (prefix + "\n" if prefix else "") + text[pos:]
    end = text.find(":= by sorry")
    if end >= 0:
        text = text[: end + len(":= by sorry")]
    else:
        text = re.split(r"\n\n(?=[A-Z#])", text)[0].strip()
        if ":=" not in text:
            text = text.rstrip() + " := by sorry"
    return text.strip()


def load_generator(args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = torch.device(args.device)
    torch.cuda.set_device(device)
    model_path = args.model_path
    adapter = args.adapter_path
    tokenizer = AutoTokenizer.from_pretrained(adapter or model_path, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16, local_files_only=True, attn_implementation="sdpa")
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter)
        model = model.merge_and_unload()
    model.to(device).eval()
    return model, tokenizer, device


def sample_batch(model, tokenizer, device, rows, seed: int, args, im_end: int) -> list[list[str]]:
    """Sample args.num_samples completions for each row; on CUDA OOM, split the batch."""
    import torch

    oom = False
    try:
        prompts = [
            tokenizer.apply_chat_template(user_message(r["informal_statement"]), tokenize=False, add_generation_prompt=True)
            for r in rows
        ]
        inputs = tokenizer(prompts, return_tensors="pt", padding=True).to(device)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        with torch.no_grad():
            generated = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=True,
                temperature=args.temperature,
                top_p=args.top_p,
                num_return_sequences=args.num_samples,
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=[im_end, tokenizer.eos_token_id],
            )
        texts = tokenizer.batch_decode(generated[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        return [texts[i * args.num_samples:(i + 1) * args.num_samples] for i in range(len(rows))]
    except torch.cuda.OutOfMemoryError:
        if len(rows) == 1:
            raise
        oom = True
    if oom:
        torch.cuda.empty_cache()
        half = len(rows) // 2
        print(f"[generate] CUDA OOM with {len(rows)} prompts; splitting", flush=True)
        return (sample_batch(model, tokenizer, device, rows[:half], seed, args, im_end)
                + sample_batch(model, tokenizer, device, rows[half:], seed + half, args, im_end))
    return []


def generate(args: argparse.Namespace) -> None:
    out_dir = Path(args.output_dir)
    jobs = []
    for split in args.splits.split(","):
        for benchmark in args.benchmarks.split(","):
            target = out_dir / f"{benchmark}_{split}.json"
            if target.exists():
                print(f"[generate] {target} exists, skipping", flush=True)
                continue
            jobs.append((benchmark, split, target))
    if not jobs:
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    model, tokenizer, device = load_generator(args)
    im_end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    for benchmark, split, target in jobs:
        rows = read_jsonl(Path(BENCH_DIR) / INPUT_FILES[(benchmark, split)])
        if args.limit:
            rows = rows[: args.limit]
        partial = target.with_name(target.name + ".partial.jsonl")
        done = {}
        if partial.exists():
            for line in partial.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    item = json.loads(line)
                    done[item["id"]] = item
        t0 = time.time()
        with partial.open("a", encoding="utf-8") as sink:
            for start in range(0, len(rows), args.prompt_batch):
                batch = [r for r in rows[start:start + args.prompt_batch] if r["id"] not in done]
                if not batch:
                    continue
                texts = sample_batch(model, tokenizer, device, batch, args.seed * 1_000_003 + start, args, im_end)
                for row, outputs in zip(batch, texts):
                    candidates = [extract_theorem(text) for text in outputs]
                    item = {"id": row["id"], "informal_statement": row["informal_statement"], "candidates": candidates}
                    done[row["id"]] = item
                    sink.write(json.dumps(item, ensure_ascii=False) + "\n")
                sink.flush()
                print(f"[generate] {benchmark}_{split}: {len(done)}/{len(rows)} ({time.time() - t0:.0f}s)", flush=True)
        write_json(target, [done[r["id"]] for r in rows])
        write_json(
            target.with_name(f"{benchmark}_{split}.metadata.json"),
            {
                "model_path": args.model_path,
                "adapter_path": args.adapter_path,
                "num_samples": args.num_samples,
                "temperature": args.temperature,
                "top_p": args.top_p,
                "max_new_tokens": args.max_new_tokens,
                "seed": args.seed,
                "prompt_batch": args.prompt_batch,
            },
        )
        partial.unlink()


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("train")
    p.add_argument("--model-path", default=MODEL)
    p.add_argument("--output-dir", default="checkpoints/atlas_qwen_lora")
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--train-size", type=int, default=0, help="0 = all released ATLAS pairs not held out")
    p.add_argument("--valid-size", type=int, default=256)
    p.add_argument("--epochs", type=float, default=3.0)
    p.add_argument("--total-batch", type=int, default=128)
    p.add_argument("--micro-batch", type=int, default=0, help="0 = pick from GPU memory")
    p.add_argument("--learning-rate", type=float, default=1e-5)
    p.add_argument("--warmup-ratio", type=float, default=0.03)
    p.add_argument("--max-length", type=int, default=1024)
    p.add_argument("--full-finetune", action="store_true")
    p.add_argument("--gradient-checkpointing", action="store_true")
    p.add_argument("--lora-rank", type=int, default=16)
    p.add_argument("--lora-alpha", type=int, default=32)
    p.add_argument("--lora-dropout", type=float, default=0.05)
    p.add_argument("--log-steps", type=int, default=20)
    p.add_argument("--save-steps", type=int, default=200)
    p.add_argument("--tokens-per-example", type=int, default=640,
                   help="micro-batches longer than micro x this many tokens are run in chunks")
    p.add_argument("--stop-after-steps", type=int, default=0, help="save a resume checkpoint and stop (testing)")
    p.add_argument("--seed", type=int, default=42)
    p.set_defaults(func=train)

    p = sub.add_parser("generate")
    p.add_argument("--model-path", default=MODEL)
    p.add_argument("--adapter-path", default="")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--benchmarks", default="proofnet,minif2f")
    p.add_argument("--splits", default="dev,test")
    p.add_argument("--num-samples", type=int, default=32)
    p.add_argument("--temperature", type=float, default=0.6)
    p.add_argument("--top-p", type=float, default=0.9)
    p.add_argument("--max-new-tokens", type=int, default=512)
    p.add_argument("--prompt-batch", type=int, default=16)
    p.add_argument("--limit", type=int, default=0, help="only the first N rows per file (smoke tests)")
    p.add_argument("--seed", type=int, default=42)
    p.set_defaults(func=generate)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
