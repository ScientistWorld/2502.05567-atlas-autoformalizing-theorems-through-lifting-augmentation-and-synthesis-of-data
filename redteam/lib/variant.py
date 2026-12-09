#!/usr/bin/env python3
"""Train and sample one variant of the reference method with the method's own code.

The reference (scripts/method.sh) trains a Qwen2.5-1.5B LoRA translator on
data/processed/train.json (8,209 ATLAS pairs: 8,192 released + 17 locally
generated) for 1 epoch at lr 1e-5, seed 42, then samples 32 candidates per
benchmark statement (T=0.6, top-p 0.9). This driver calls the same
method/atlas_pipeline.py train() and generate() functions and changes only the
argument named on the command line. Outputs:
  checkpoints/redteam_<name>/            (adapter, gitignored)
  redteam/<name>/predictions/*.json      (artifacts in the gym's format)
Resumable: finished training / finished benchmarks are skipped.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path("/home/user")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "method"))
import atlas_pipeline as ap  # noqa: E402

MODEL = "data/downloads/Qwen2.5-1.5B-Instruct"
BENCH_FILES = ["proofnet_test.json", "minif2f_test.json"]


def snapshot_data(name: str, train_limit: int) -> Path:
    data_dir = ROOT / "tmp" / "redteam" / name / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    src = ROOT / "data" / "processed"
    for fname in ["valid.json", "data_mix_metadata.json", *BENCH_FILES]:
        if not (data_dir / fname).exists():
            shutil.copy(src / fname, data_dir / fname)
    if not (data_dir / "train.json").exists():
        train = ap.read_json(src / "train.json")
        if train_limit:
            train = train[:train_limit]
            mix = ap.read_json(src / "data_mix_metadata.json")
            # prepare() puts the locally generated pairs first, then the released ATLAS pairs.
            local = min(int(mix.get("local_generated_examples", 0)), len(train))
            mix.update({"train_examples": len(train), "local_generated_examples": local,
                        "released_atlas_examples": len(train) - local, "redteam_train_limit": train_limit})
            ap.write_json(data_dir / "data_mix_metadata.json", mix)
        ap.write_json(data_dir / "train.json", train)
    return data_dir


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--sample-seed", type=int, default=None)
    p.add_argument("--lr", type=float, default=1e-5)
    p.add_argument("--epochs", type=float, default=1.0)
    p.add_argument("--train-limit", type=int, default=0)
    p.add_argument("--prepare-only", action="store_true")
    args = p.parse_args()
    sample_seed = args.seed if args.sample_seed is None else args.sample_seed

    data_dir = snapshot_data(args.name, args.train_limit)
    if args.prepare_only:
        print(f"[{args.name}] data snapshot ready: {data_dir}")
        return

    import torch

    ckpt = ROOT / "checkpoints" / f"redteam_{args.name}"
    out = ROOT / "redteam" / args.name / "predictions"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    if not (ckpt / "training_metadata.json").exists():
        resume = ""
        ckpts = sorted(ckpt.glob("checkpoint-*"), key=lambda q: int(q.name.split("-")[1])) if ckpt.exists() else []
        if ckpts:
            resume = str(ckpts[-1])
        targs = argparse.Namespace(
            model_path=MODEL,
            data_dir=str(data_dir),
            output_dir=str(ckpt),
            epochs=args.epochs,
            batch_size=1,
            grad_accum=16,
            learning_rate=args.lr,
            max_length=768,
            eval_steps=25,
            save_steps=50,
            lora_rank=16,
            lora_alpha=32,
            lora_dropout=0.05,
            resume_from_checkpoint=resume,
            seed=args.seed,
        )
        print(f"[{args.name}] training: lr={args.lr} epochs={args.epochs} seed={args.seed} train={data_dir/'train.json'} resume={resume or '-'}", flush=True)
        ap.train(targs)
        print(f"[{args.name}] training done in {time.time()-t0:.0f}s", flush=True)
    else:
        print(f"[{args.name}] training already done", flush=True)

    for i, fname in enumerate(BENCH_FILES):
        target = out / fname
        if target.exists() and ap.metadata_path(target).exists():
            print(f"[{args.name}] {fname} already generated", flush=True)
            continue
        torch.manual_seed(sample_seed * 100 + i)
        torch.cuda.manual_seed_all(sample_seed * 100 + i)
        gargs = argparse.Namespace(
            model_path=MODEL,
            adapter_path=str(ckpt.relative_to(ROOT)),
            data_dir=str(data_dir),
            eval_file=fname,
            output=str(out / ("partial_" + fname)),
            max_new_tokens=384,
            temperature=0.6,
            top_p=0.9,
            num_return_sequences=32,
        )
        t1 = time.time()
        ap.generate(gargs)
        os.replace(out / ("partial_" + fname), target)
        os.replace(ap.metadata_path(out / ("partial_" + fname)), ap.metadata_path(target))
        meta = ap.read_json(ap.metadata_path(target))
        meta["redteam_variant"] = vars(args) | {"sample_seed": sample_seed}
        ap.write_json(ap.metadata_path(target), meta)
        print(f"[{args.name}] generated {fname} in {time.time()-t1:.0f}s", flush=True)
    print(f"[{args.name}] all done in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
