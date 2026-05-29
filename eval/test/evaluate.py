#!/usr/bin/env python3
"""Held-out test-slice evaluator for autoformalization prediction artifacts.

This evaluator uses the same prediction files as eval/train, but scores the
held-out half of each artifact. It never imports from method/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


SLICE_NAME = "test"
SLICE_RANK = 1
SPLIT_SALT = "atlas-autoformalization-eval-split-v1"
TOKEN_RE = re.compile(
    r"[A-Za-z_][A-Za-z_0-9'.]*|"
    r"[\u2200\u2203\u2192\u2194\u2264\u2265\u2260=:+*/^(){}\[\],.]|"
    r"\d+"
)

BENCHMARKS = {
    "proofnet": {
        "experiment": "proofnet_autoformalization",
        "filename": "proofnet_test.json",
        "reference_file": "proofnet_test.json",
    },
    "minif2f": {
        "experiment": "minif2f_autoformalization",
        "filename": "minif2f_test.json",
        "reference_file": "minif2f_test.json",
    },
    "putnam": {
        "experiment": "putnambench_autoformalization",
        "filename": "putnam_test.json",
        "reference_file": "putnam_test.json",
    },
    "mathqual": {
        "experiment": "mathqual_autoformalization",
        "filename": "mathqual_test.json",
        "reference_file": "mathqual_test.json",
    },
}
EXPERIMENT_TO_BENCHMARK = {str(config["experiment"]): benchmark for benchmark, config in BENCHMARKS.items()}
METHOD_ALIASES = {
    "atlas_qwen_lora": "atlas_translator",
}


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_rows(path: Path) -> list[dict[str, Any]]:
    if path.suffix == ".jsonl":
        with path.open("r", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
    else:
        rows = read_json(path)
    if not isinstance(rows, list):
        raise SystemExit(f"Reference file does not contain a row list: {path}")
    return rows


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def prediction_metadata_path(path: Path) -> Path:
    return path.with_name(f"{path.stem}.metadata.json")


def read_prediction_artifact(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data = read_json(path)
    metadata: dict[str, Any] = {}
    if isinstance(data, dict):
        rows = data.get("predictions", data.get("rows", []))
        metadata.update(data.get("metadata", {}))
    else:
        rows = data

    sidecar = prediction_metadata_path(path)
    if sidecar.exists():
        metadata.update(read_json(sidecar))
    if not isinstance(rows, list):
        raise SystemExit(f"Prediction artifact does not contain a row list: {path}")
    return rows, metadata


def normalize_formal(text: str) -> str:
    text = text.replace("```lean", "").replace("```", "")
    text = re.sub(r"^\s*import\s+Mathlib\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\b(theorem|lemma)\s+\S+", "theorem tm_name", text, count=1)
    text = re.sub(r":=\s*by\s*sorry", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokens(text: str) -> Counter[str]:
    return Counter(TOKEN_RE.findall(normalize_formal(text)))


def token_f1(candidate: str, reference: str) -> float:
    cand, ref = tokens(candidate), tokens(reference)
    if not cand or not ref:
        return 0.0
    overlap = sum((cand & ref).values())
    if overlap == 0:
        return 0.0
    precision = overlap / sum(cand.values())
    recall = overlap / sum(ref.values())
    return 2 * precision * recall / (precision + recall)


def format_success(candidate: str) -> bool:
    normalized = normalize_formal(candidate)
    return (
        normalized.startswith("theorem ")
        and ":" in normalized
        and ("by sorry" in candidate or ":=" in candidate)
        and len(tokens(normalized)) >= 5
    )


def split_hash(row: dict[str, Any], index: int) -> str:
    row_id = str(row.get("id") or row.get("name") or index)
    payload = f"{SPLIT_SALT}:{row_id}:{index}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def row_key(row: dict[str, Any], index: int) -> str:
    return str(row.get("id") or row.get("name") or index)


def load_references(data_dir: Path, benchmark: str) -> dict[str, dict[str, Any]]:
    reference_name = str(BENCHMARKS[benchmark]["reference_file"])
    candidates = [data_dir / reference_name, Path("data/benchmarks") / reference_name.replace("_test.json", ".jsonl")]
    for path in candidates:
        if path.exists():
            rows = read_rows(path)
            references: dict[str, dict[str, Any]] = {}
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    continue
                references[row_key(row, index)] = row
            return references
    raise SystemExit(
        f"Trusted reference file is missing for {benchmark}; expected one of: "
        + ", ".join(str(path) for path in candidates)
    )


def select_slice(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered = sorted((split_hash(row, index), index, row) for index, row in enumerate(rows))
    midpoint = (len(ordered) + 1) // 2
    selected = ordered[:midpoint] if SLICE_RANK == 0 else ordered[midpoint:]
    return [row for _, _, row in sorted(selected, key=lambda item: item[1])]


def evaluate_rows(
    rows: list[dict[str, Any]],
    references: dict[str, dict[str, Any]],
    metadata: dict[str, Any],
    similarity_threshold: float,
    ks: list[int],
) -> dict[str, Any]:
    slice_rows = select_slice(rows)
    solved = {k: 0 for k in ks}
    format_ok = 0
    best_scores = []
    reference_rows = 0
    candidate_count = 0
    min_candidates = None

    for row_index, row in enumerate(slice_rows):
        key = row_key(row, row_index)
        reference_row = references.get(key)
        if reference_row is None:
            raise SystemExit(f"Prediction row has no trusted reference: {key}")
        reference = reference_row.get("formal_statement", "")
        if isinstance(reference, str) and reference.strip():
            reference_rows += 1
        candidates = row.get("candidates", [])
        if not isinstance(candidates, list):
            candidates = []
        min_candidates = len(candidates) if min_candidates is None else min(min_candidates, len(candidates))
        candidate_count += len(candidates)
        candidate_scores = []
        for candidate in candidates:
            candidate_text = str(candidate)
            ok = format_success(candidate_text)
            if ok:
                format_ok += 1
            candidate_scores.append(token_f1(candidate_text, str(reference)) if ok else 0.0)
        best_scores.append(max(candidate_scores, default=0.0))
        for k in ks:
            if max(candidate_scores[:k], default=0.0) >= similarity_threshold:
                solved[k] += 1

    total = max(len(slice_rows), 1)
    metrics: dict[str, Any] = {
        "slice": SLICE_NAME,
        "examples_total": len(rows),
        "examples": len(slice_rows),
        "candidates": candidate_count,
        "min_candidates_per_example": min_candidates or 0,
        "reference_available": reference_rows == len(slice_rows) and len(slice_rows) > 0,
        "pass_at_1": round(100.0 * solved.get(1, 0) / total, 2),
        "pass_at_8": round(100.0 * solved.get(8, solved.get(1, 0)) / total, 2),
        "pass_at_32": round(100.0 * solved.get(32, solved.get(8, solved.get(1, 0))) / total, 2),
        "format_success_rate": round(100.0 * format_ok / max(candidate_count, 1), 2),
        "mean_reference_token_f1": round(100.0 * sum(best_scores) / total, 2),
    }
    if "training_parallel_statements_k" in metadata:
        metrics["artifact_training_parallel_statements_k"] = metadata["training_parallel_statements_k"]
    elif "train_examples" in metadata:
        metrics["artifact_training_parallel_statements_k"] = round(metadata["train_examples"] / 1000.0, 3)
    return metrics


def infer_training_k(data_dir: Path) -> float:
    train_path = data_dir / "train.json"
    if not train_path.exists():
        return 0.0
    return len(read_json(train_path)) / 1000.0


def training_k_from_metadata(metadata: dict[str, Any], default_training_k: float) -> float:
    if "training_parallel_statements_k" in metadata:
        return float(metadata["training_parallel_statements_k"])
    if "train_examples" in metadata:
        return float(metadata["train_examples"]) / 1000.0
    if str(metadata.get("adapter_path", "")).strip() == "":
        return 0.0
    return default_training_k


def scored_metrics(metrics: dict[str, Any], training_k: float) -> dict[str, float]:
    return {
        "pass_at_1": float(metrics["pass_at_1"]),
        "pass_at_8": float(metrics["pass_at_8"]),
        "pass_at_32": float(metrics["pass_at_32"]),
        "mean_reference_token_f1": float(metrics["mean_reference_token_f1"]),
        "format_success_rate": float(metrics["format_success_rate"]),
        "training_parallel_statements_k": round(float(training_k), 3),
    }


def add_artifact(
    specs: dict[str, dict[str, Path]],
    method_name: str,
    benchmark: str,
    path_text: str,
) -> None:
    if not path_text:
        return
    path = Path(path_text)
    if not path.exists():
        raise SystemExit(f"Prediction artifact is missing: {path}")
    specs.setdefault(canonical_method_name(method_name), {})[benchmark] = path


def canonical_method_name(name: str) -> str:
    return METHOD_ALIASES.get(name, name)


def discover_prediction_specs(predictions_dir: Path) -> dict[str, dict[str, Path]]:
    specs: dict[str, dict[str, Path]] = {}
    if not predictions_dir.exists():
        return specs
    for method_dir in sorted(path for path in predictions_dir.iterdir() if path.is_dir()):
        for benchmark, config in BENCHMARKS.items():
            path = method_dir / str(config["filename"])
            if path.exists():
                specs.setdefault(canonical_method_name(method_dir.name), {})[benchmark] = path
    return specs


def add_group(
    specs: dict[str, dict[str, Path]],
    name_hint: str,
    artifacts: dict[str, str],
) -> None:
    method_name = name_hint
    if not method_name:
        for path_text in artifacts.values():
            if path_text:
                method_name = Path(path_text).parent.name
                break
    if not method_name:
        return
    method_name = canonical_method_name(method_name)
    for benchmark, path_text in artifacts.items():
        add_artifact(specs, method_name, benchmark, path_text)


def explicit_specs(args: argparse.Namespace) -> dict[str, dict[str, Path]]:
    specs: dict[str, dict[str, Path]] = {}
    add_group(
        specs,
        args.method_name,
        {
            "proofnet": args.method,
            "minif2f": args.method_minif2f,
            "putnam": args.method_putnam,
            "mathqual": args.method_mathqual,
        },
    )
    add_group(
        specs,
        args.baseline_name,
        {
            "proofnet": args.baseline,
            "minif2f": args.baseline_minif2f,
        },
    )
    return specs


def train_methods_by_experiment(scores_train_path: Path) -> dict[str, set[str]]:
    if not scores_train_path.exists():
        return {}
    data = read_json(scores_train_path)
    experiments = data.get("experiments", data)
    requested: dict[str, set[str]] = {}
    for experiment, payload in experiments.items():
        if str(experiment).startswith("_") or not isinstance(payload, dict):
            continue
        results = payload.get("results", payload)
        if not isinstance(results, dict):
            continue
        requested[str(experiment)] = {str(method) for method in results if not str(method).startswith("_")}
    return requested


def artifact_hints_from_train_diagnostics(path: Path) -> dict[str, dict[str, Path]]:
    if not path.exists():
        return {}
    data = read_json(path)
    hints: dict[str, dict[str, Path]] = {}
    methods = data.get("methods", {})
    if isinstance(methods, dict):
        for method_name, artifacts in methods.items():
            if not isinstance(artifacts, dict):
                continue
            for benchmark, artifact_path in artifacts.items():
                if benchmark in BENCHMARKS:
                    hints.setdefault(str(method_name), {})[str(benchmark)] = Path(str(artifact_path))
    return hints


def specs_for_train_scores(
    requested: dict[str, set[str]],
    discovered: dict[str, dict[str, Path]],
    hints: dict[str, dict[str, Path]],
) -> dict[str, dict[str, Path]]:
    specs: dict[str, dict[str, Path]] = {}
    for experiment, method_names in sorted(requested.items()):
        benchmark = EXPERIMENT_TO_BENCHMARK.get(experiment)
        if benchmark is None:
            raise SystemExit(f"Train scores contain unsupported experiment: {experiment}")
        for method_name in sorted(method_names):
            path = hints.get(method_name, {}).get(benchmark) or discovered.get(method_name, {}).get(benchmark)
            if path is None:
                filename = BENCHMARKS[benchmark]["filename"]
                path = Path("predictions") / method_name / str(filename)
            if not path.exists():
                raise SystemExit(
                    f"Cannot score {method_name} on held-out {experiment}; missing artifact: {path}"
                )
            specs.setdefault(method_name, {})[benchmark] = path
    return specs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default="")
    parser.add_argument("--method", default="")
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--method-minif2f", default="")
    parser.add_argument("--baseline-minif2f", default="")
    parser.add_argument("--method-putnam", default="")
    parser.add_argument("--method-mathqual", default="")
    parser.add_argument("--score-optional-benchmarks", action="store_true")
    parser.add_argument("--method-name", default="")
    parser.add_argument("--baseline-name", default="")
    parser.add_argument("--predictions-dir", default="predictions")
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--scores-train", default="scoring/scores_train.json")
    parser.add_argument("--train-diagnostics", default="scoring/diagnostics_train.json")
    parser.add_argument("--output", default="scoring/scores_test.json")
    parser.add_argument("--diagnostics-output", default="scoring/diagnostics_test.json")
    parser.add_argument("--threshold", type=float, default=0.65)
    args = parser.parse_args()

    discovered = discover_prediction_specs(Path(args.predictions_dir))
    explicit = explicit_specs(args)
    requested = train_methods_by_experiment(Path(args.scores_train))
    if explicit:
        specs = explicit
    elif requested:
        hints = artifact_hints_from_train_diagnostics(Path(args.train_diagnostics))
        specs = specs_for_train_scores(requested, discovered, hints)
    else:
        specs = discovered
    if args.baseline_only:
        specs = {name: artifacts for name, artifacts in specs.items() if "base" in name.lower()}
    if not specs:
        raise SystemExit("No prediction artifacts found to score.")

    allowed_pairs = {
        (experiment, method_name)
        for experiment, method_names in requested.items()
        for method_name in method_names
    }

    scores: dict[str, Any] = {"experiments": {}}
    diagnostics: dict[str, Any] = {
        "slice": SLICE_NAME,
        "split_salt": SPLIT_SALT,
        "scores_train": args.scores_train,
        "methods": {},
        "experiments": {},
    }
    default_training_k = infer_training_k(Path(args.data_dir))

    for method_name, artifacts in sorted(specs.items()):
        diagnostics["methods"][method_name] = {
            benchmark: str(path) for benchmark, path in sorted(artifacts.items())
        }
        for benchmark, path in sorted(artifacts.items()):
            config = BENCHMARKS[benchmark]
            experiment = str(config["experiment"])
            if allowed_pairs and (experiment, method_name) not in allowed_pairs:
                continue
            rows, metadata = read_prediction_artifact(path)
            references = load_references(Path(args.data_dir), benchmark)
            metrics = evaluate_rows(rows, references, metadata, args.threshold, [1, 8, 32])
            if not metrics["reference_available"]:
                raise SystemExit(f"Prediction artifact has no references in {SLICE_NAME} slice: {path}")
            if metrics["min_candidates_per_example"] < 32:
                raise SystemExit(
                    f"Prediction artifact has only {metrics['min_candidates_per_example']} candidate(s) "
                    f"per {SLICE_NAME} example; pass_at_32 requires at least 32: {path}"
                )

            training_k = training_k_from_metadata(metadata, default_training_k)
            scores["experiments"].setdefault(experiment, {"results": {}})
            scores["experiments"][experiment]["results"][method_name] = scored_metrics(metrics, training_k)
            diagnostics["experiments"].setdefault(experiment, {"results": {}})
            diagnostics["experiments"][experiment]["results"][method_name] = {
                **metrics,
                "artifact": str(path),
                "benchmark": benchmark,
            }

    if requested:
        missing: list[str] = []
        for experiment, method_names in requested.items():
            actual = set(scores["experiments"].get(experiment, {}).get("results", {}))
            for method_name in method_names:
                if method_name not in actual:
                    missing.append(f"{experiment}:{method_name}")
        if missing:
            raise SystemExit("Held-out test did not score train entries: " + ", ".join(sorted(missing)))

    write_json(Path(args.output), scores)
    write_json(Path(args.diagnostics_output), diagnostics)
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
