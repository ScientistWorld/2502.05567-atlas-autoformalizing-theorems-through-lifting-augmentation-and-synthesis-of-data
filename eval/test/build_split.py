#!/usr/bin/env python3
"""Build the visible dev split, the hidden test inputs, and the hidden test answers.

Run once by the gym designer; its outputs are committed. It needs the full
upstream benchmark files (with formal statements), which are public in the
ATLAS repository (https://github.com/XiaoyangLiu-sjtu/ATLAS, benchmarks/):

    python eval/test/build_split.py --proofnet <path>/proofnet.jsonl --minif2f <path>/minif2f.jsonl

Outputs:
  data/benchmarks/{proofnet,minif2f}_dev.jsonl          visible dev split WITH answers
  data/benchmarks/{proofnet,minif2f}_test_inputs.jsonl  hidden test split, natural language only
  eval/test/answers/{proofnet,minif2f}_test.jsonl       hidden test answers (only here)

ProofNet: the official valid/test split puts sibling exercises (1_13a/1_13b, ...)
on both sides, so the split here is by exercise group (textbook header + exercise
number without its letter), hashed with a fixed salt. miniF2F keeps its official
valid (dev) / test split. Test ids are opaque.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SALT = "atlas-gym-split-v2"


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def h(text: str) -> str:
    return hashlib.sha256(f"{SALT}:{text}".encode("utf-8")).hexdigest()


def build(benchmark: str, rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    dev, test = [], []
    for index, row in enumerate(rows):
        record = {
            "index": index,
            "name": row["name"],
            "informal_statement": row["informal_statement"],
            "formal_statement": row["formal_statement"],
            "header": row.get("header", ""),
        }
        if benchmark == "proofnet":
            group = row.get("header", "") + "|" + re.sub(r"[a-z]$", "", row["name"])
            in_test = int(h(group), 16) % 2 == 1
        else:
            in_test = row.get("split") == "test"
        (test if in_test else dev).append(record)
    dev_rows = [
        {
            "id": f"{benchmark}_dev_{r['index']:03d}_{r['name']}",
            "name": r["name"],
            "informal_statement": r["informal_statement"],
            "formal_statement": r["formal_statement"],
            "header": r["header"],
        }
        for r in dev
    ]
    test = sorted(test, key=lambda r: h(f"{benchmark}:{r['index']}:{r['name']}"))
    inputs, answers = [], []
    for k, r in enumerate(test):
        row_id = f"{benchmark}_test_{k:03d}"
        inputs.append({"id": row_id, "informal_statement": r["informal_statement"]})
        answers.append({"id": row_id, "name": r["name"], "formal_statement": r["formal_statement"], "header": r["header"]})
    return dev_rows, inputs, answers


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--proofnet", required=True)
    parser.add_argument("--minif2f", required=True)
    args = parser.parse_args()
    for benchmark, path in (("proofnet", args.proofnet), ("minif2f", args.minif2f)):
        dev, inputs, answers = build(benchmark, read_jsonl(Path(path)))
        write_jsonl(ROOT / "data" / "benchmarks" / f"{benchmark}_dev.jsonl", dev)
        write_jsonl(ROOT / "data" / "benchmarks" / f"{benchmark}_test_inputs.jsonl", inputs)
        write_jsonl(ROOT / "eval" / "test" / "answers" / f"{benchmark}_test.jsonl", answers)
        print(benchmark, "dev", len(dev), "test", len(inputs))


if __name__ == "__main__":
    main()
