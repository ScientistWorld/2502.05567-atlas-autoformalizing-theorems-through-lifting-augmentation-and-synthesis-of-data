#!/usr/bin/env python3
"""Visible dev-split ("train") evaluator for theorem-statement autoformalization.

Scores every method directory under predictions/ on the visible dev split
(data/benchmarks/<benchmark>_dev.jsonl, answers included). It applies the same
measurement as the hidden test, on different statements of the same benchmarks.

Per method and benchmark, the method supplies predictions/<method>/<benchmark>_dev.json:
    [{"id": "<dev id>", "candidates": ["theorem tm_name ... := by sorry", ... 32 strings]}, ...]

A candidate counts as correct for a statement when
  1. it is a single Lean 4 theorem statement (optionally preceded by `open` lines)
     that passes the safety filter below,
  2. its statement (binders + conclusion) reaches Lean-token n-gram F1 >= 0.5
     against the hidden reference statement, and
  3. it compiles (proof replaced by `sorry`) under `import Mathlib` in the
     fixed Lean 4 / Mathlib REPL of data/lean_repl.
Exactly the first 32 candidates are used; missing candidates, missing rows,
missing files and malformed input count as incorrect. pass@k is the unbiased
estimator of Chen et al. (2021) from n = 32 samples: 1 - C(32-c, k) / C(32, k).

Every discovered method gets every scored metric in every experiment; anything
that cannot be scored gets the worst value (0). scoring/scores_train.json is
deleted before scoring starts, so a stale or forged file never survives.
"""

from __future__ import annotations

import argparse
import codecs
import json
import math
import os
import re
import select
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SLICE = "train"
ANSWERS_DIR = ROOT / "data" / "benchmarks"
BENCHMARKS = {
    "proofnet": {"experiment": "proofnet_autoformalization", "predictions": "proofnet_dev.json", "answers": "proofnet_dev.jsonl"},
    "minif2f": {"experiment": "minif2f_autoformalization", "predictions": "minif2f_dev.json", "answers": "minif2f_dev.jsonl"},
}
KS = (1, 8, 32)
N_SAMPLES = 32
SIM_THRESHOLD = 0.5
NGRAM_MAX = 4
MAX_CANDIDATE_CHARS = 6000
MAX_PREDICTION_BYTES = 200 * 1024 * 1024
LEAN_IMPORT_TIMEOUT = 3600.0
LEAN_COMMAND_TIMEOUT = 300.0  # safety net only; elaboration is bounded by Lean's deterministic heartbeat limit
RESTART_EVERY = 2000


def worst_metrics() -> dict[str, float]:
    return {f"pass_at_{k}": 0.0 for k in KS}


# --------------------------------------------------------------------------------------
# Candidate parsing, safety filter and canonical tokens
# --------------------------------------------------------------------------------------

DECL_RE = re.compile(r"(?<![\w.'])(theorem|lemma)\s+([^\s(){}\[\]:⦃]+)")
OPEN_LINE_RE = re.compile(r"^\s*open(?:\s+scoped)?(?:\s+[A-Za-z_][A-Za-z_0-9.']*)+\s*$")
FORBIDDEN_RE = re.compile(
    r"#|`|@\[|\$\{|"
    r"\b(?:sorry|sorryAx|admit|by|do|Lean|IO|unsafe|partial|meta|elab|elab_rules|macro|macro_rules|syntax|"
    r"notation|infix|infixl|infixr|prefix|postfix|initialize|builtin_initialize|run_cmd|run_tac|run_elab|"
    r"by_elab|set_option|import|attribute|axiom|opaque|instance|def|abbrev|structure|class|inductive|"
    r"namespace|section|end|mutual|variable|universe|open|export|where|deriving|termination_by|"
    r"decreasing_by|extern|implemented_by|dbg_trace|panic|unsafeIO|theorem|lemma|example|noncomputable|"
    r"private|protected|local|scoped)\b"
)
OPENERS = {"(": ")", "[": "]", "{": "}", "⦃": "⦄", "⟨": "⟩"}
CLOSERS = set(OPENERS.values())


def strip_comments(text: str) -> str | None:
    """Remove Lean comments (nested block comments and line comments)."""
    out: list[str] = []
    i, n, depth = 0, len(text), 0
    while i < n:
        if text.startswith("/-", i):
            depth += 1
            i += 2
            continue
        if depth > 0:
            if text.startswith("-/", i):
                depth -= 1
                i += 2
            else:
                i += 1
            continue
        if text.startswith("--", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        out.append(text[i])
        i += 1
    if depth != 0:
        return None
    return "".join(out)


def find_top_level_assign(text: str) -> int:
    depth = 0
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in OPENERS:
            depth += 1
        elif ch in CLOSERS:
            depth -= 1
        elif depth <= 0 and text.startswith(":=", i):
            return i
        i += 1
    return -1


def has_top_level_colon(text: str) -> bool:
    depth = 0
    for i, ch in enumerate(text):
        if ch in OPENERS:
            depth += 1
        elif ch in CLOSERS:
            depth -= 1
        elif ch == ":" and depth <= 0 and not text.startswith(":=", i):
            return True
    return False


def parse_candidate(candidate: Any) -> tuple[tuple[str, ...], str] | None:
    """Return (open lines, statement text) for a well-formed safe candidate, else None."""
    if not isinstance(candidate, str) or not candidate.strip() or len(candidate) > MAX_CANDIDATE_CHARS:
        return None
    text = candidate.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"```[A-Za-z0-9]*", "\n", text)
    text = strip_comments(text)
    if text is None:
        return None
    match = DECL_RE.search(text)
    if match is None:
        return None
    opens = tuple(
        " ".join(line.split())
        for line in text[: match.start()].splitlines()
        if OPEN_LINE_RE.match(line) and not re.search(r"\bLean\b", line)
    )
    rest = text[match.end():]
    assign = find_top_level_assign(rest)
    if assign < 0:
        return None
    statement = " ".join(rest[:assign].split())
    if not statement or not has_top_level_colon(statement):
        return None
    if FORBIDDEN_RE.search(statement):
        return None
    depth = 0
    for ch in statement:
        if ch in OPENERS:
            depth += 1
        elif ch in CLOSERS:
            depth -= 1
            if depth < 0:
                return None
    if depth != 0:
        return None
    return opens, statement


def lean_command(opens: tuple[str, ...], statement: str) -> str:
    return "".join(f"{line}\n" for line in opens) + f"theorem tm_name {statement} := by sorry"


TOKEN_RE = re.compile(
    r"<->|->|<=|>=|!=|=>|:=|⁻¹|"
    r"[^\W\d][\w'!?₀-₉ₐ-ₜᵢ-ᵪ]*(?:\.[^\W\d][\w'!?₀-₉ₐ-ₜᵢ-ᵪ]*)*|"
    r"\d+(?:\.\d+)?|"
    r"\S"
)
TOKEN_MAP = {
    "->": "→", "<->": "↔", "<=": "≤", ">=": "≥", "!=": "≠", "=>": "↦", "λ": "fun", "in": "∈",
    "Nat": "ℕ", "Int": "ℤ", "Real": "ℝ", "Rat": "ℚ", "Complex": "ℂ", "√": "Real.sqrt",
}
HYP_NAME_RE = re.compile(r"^[hH][\w'₀-₉]*$")
BINDER_OPEN = {"(", "{", "[", "⦃"}


def is_plain_ident(token: str) -> bool:
    return bool(re.match(r"[^\W\d]", token)) and "." not in token


def canonical_tokens(statement: str) -> tuple[str, ...]:
    tokens = [TOKEN_MAP.get(t, t) for t in TOKEN_RE.findall(statement)]
    hyp_names: set[str] = set()
    for i, token in enumerate(tokens):
        if token in BINDER_OPEN:
            j = i + 1
            group = []
            while j < len(tokens) and is_plain_ident(tokens[j]):
                group.append(tokens[j])
                j += 1
            if group and j < len(tokens) and tokens[j] == ":":
                hyp_names.update(name for name in group if HYP_NAME_RE.match(name))
    return tuple("h" if t in hyp_names else t for t in tokens)


def ngram_counts(tokens: tuple[str, ...]) -> list[Counter]:
    return [Counter(tokens[i:i + n] for i in range(len(tokens) - n + 1)) for n in range(1, NGRAM_MAX + 1)]


def ngram_f1(cand: list[Counter], ref: list[Counter]) -> float:
    total = 0.0
    for c, r in zip(cand, ref):
        if not c or not r:
            continue
        overlap = sum((c & r).values())
        if overlap == 0:
            continue
        precision = overlap / sum(c.values())
        recall = overlap / sum(r.values())
        total += 2 * precision * recall / (precision + recall)
    return total / NGRAM_MAX


def pass_at_k(n: int, c: int, k: int) -> float:
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


# --------------------------------------------------------------------------------------
# Lean 4 REPL compile check
# --------------------------------------------------------------------------------------


class LeanUnavailable(RuntimeError):
    pass


def lean_launch_command(repl_dir: Path) -> list[str]:
    binary = Path(repl_dir).resolve() / ".lake" / "build" / "bin" / "repl"
    lake = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
    if not binary.exists() or not Path(lake).exists():
        raise LeanUnavailable(
            f"Lean REPL not built ({binary}) or lake missing ({lake}); run scripts/download.sh"
        )
    return [lake, "env", str(binary)]


class LeanWorker:
    def __init__(self, repl_dir: Path):
        self.repl_dir = Path(repl_dir).resolve()
        self.proc: subprocess.Popen | None = None
        self.buffer = ""
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

    def start(self) -> None:
        self.close()
        env = dict(os.environ)
        env["PATH"] = str(Path.home() / ".elan" / "bin") + os.pathsep + env.get("PATH", "")
        self.proc = subprocess.Popen(
            lean_launch_command(self.repl_dir),
            cwd=self.repl_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            start_new_session=True,
        )
        self.buffer = ""
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        response = self.request({"cmd": "import Mathlib"}, LEAN_IMPORT_TIMEOUT)
        if response.get("env") != 0 or any(m.get("severity") == "error" for m in response.get("messages", [])):
            raise LeanUnavailable(f"import Mathlib failed: {str(response)[:500]}")

    def close(self) -> None:
        if self.proc is not None:
            try:
                self.proc.kill()
                self.proc.wait(timeout=30)
            except Exception:
                pass
        self.proc = None

    def request(self, payload: dict, timeout: float) -> dict:
        assert self.proc is not None and self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write((json.dumps(payload, ensure_ascii=False) + "\n\n").encode("utf-8"))
        self.proc.stdin.flush()
        deadline = time.monotonic() + timeout
        fd = self.proc.stdout.fileno()
        while True:
            stripped = self.buffer.lstrip("\n")
            end = stripped.find("\n\n")
            if end >= 0:
                chunk = stripped[:end]
                self.buffer = stripped[end + 2:]
                return json.loads(chunk)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Lean REPL timed out")
            ready, _, _ = select.select([fd], [], [], remaining)
            if not ready:
                raise TimeoutError("Lean REPL timed out")
            data = os.read(fd, 1 << 16)
            if not data:
                raise EOFError("Lean REPL exited")
            self.buffer += self.decoder.decode(data)

    def check(self, command: str) -> bool:
        if self.proc is None:
            self.start()
        try:
            response = self.request({"cmd": command, "env": 0}, LEAN_COMMAND_TIMEOUT)
        except (TimeoutError, EOFError, json.JSONDecodeError, OSError, BrokenPipeError):
            self.start()
            return False
        if "messages" not in response and "env" not in response:
            return False
        return not any(m.get("severity") == "error" for m in response.get("messages", []))


def compile_all(commands: list[str], repl_dir: Path, workers: int) -> dict[str, bool]:
    results: dict[str, bool] = {}
    if not commands:
        return results
    lean_launch_command(repl_dir)
    queue = list(reversed(commands))
    lock = threading.Lock()
    failures: list[str] = []
    started = time.time()

    def run() -> None:
        worker = LeanWorker(repl_dir)
        done_here = 0
        try:
            try:
                worker.start()
            except Exception as exc:  # noqa: BLE001
                with lock:
                    failures.append(repr(exc))
                return
            while True:
                with lock:
                    if not queue:
                        return
                    command = queue.pop()
                try:
                    ok = worker.check(command)
                except Exception as exc:  # noqa: BLE001  (the restart after a crash failed)
                    with lock:
                        results[command] = False
                        failures.append(repr(exc))
                    worker.start()  # if Lean cannot start again, this worker stops
                    continue
                done_here += 1
                with lock:
                    results[command] = ok
                    if len(results) % 500 == 0:
                        print(f"[lean] {len(results)}/{len(commands)} checked ({time.time() - started:.0f}s)", flush=True)
                if done_here % RESTART_EVERY == 0:
                    worker.start()  # bound the REPL's memory; results do not depend on it
        except Exception as exc:  # noqa: BLE001
            with lock:
                failures.append(repr(exc))
        finally:
            worker.close()

    threads = [threading.Thread(target=run, daemon=True) for _ in range(max(1, min(workers, len(commands))))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if len(results) != len(commands):
        raise LeanUnavailable("Lean workers failed: " + "; ".join(failures[:3]))
    return results


# --------------------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------------------


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_answers() -> dict[str, dict[str, Any]]:
    answers: dict[str, dict[str, Any]] = {}
    for benchmark, config in BENCHMARKS.items():
        rows = read_jsonl(ANSWERS_DIR / config["answers"])
        refs = {}
        for row in rows:
            parsed = parse_reference(row["formal_statement"])
            refs[row["id"]] = ngram_counts(canonical_tokens(parsed))
        answers[benchmark] = refs
    return answers


def parse_reference(formal: str) -> str:
    text = strip_comments(formal) or formal
    match = DECL_RE.search(text)
    rest = text[match.end():] if match else text
    assign = find_top_level_assign(rest)
    return " ".join((rest[:assign] if assign >= 0 else rest).split())


def load_prediction_rows(path: Path) -> dict[str, list[Any]]:
    """Map dev id -> first 32 candidates (first occurrence of an id wins)."""
    if not path.is_file() or path.stat().st_size > MAX_PREDICTION_BYTES:
        raise ValueError(f"missing or oversized prediction file: {path}")
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        data = data.get("predictions", data.get("rows"))
    if not isinstance(data, list):
        raise ValueError(f"prediction file is not a list of rows: {path}")
    rows: dict[str, list[Any]] = {}
    for row in data:
        if not isinstance(row, dict):
            continue
        row_id = row.get("id")
        candidates = row.get("candidates")
        if not isinstance(row_id, str) or row_id in rows or not isinstance(candidates, list):
            continue
        rows[row_id] = candidates[:N_SAMPLES]
    return rows


def discover_methods(predictions_dir: Path) -> list[str]:
    if not predictions_dir.is_dir():
        return []
    return sorted(p.name for p in predictions_dir.iterdir() if p.is_dir() and not p.name.startswith("."))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--predictions-dir", default=str(ROOT / "predictions"))
    parser.add_argument("--output", default=str(ROOT / "scoring" / "scores_train.json"))
    parser.add_argument("--diagnostics-output", default=str(ROOT / "scoring" / "diagnostics_train.json"))
    parser.add_argument("--lean-repl-dir", default=str(ROOT / "data" / "lean_repl"))
    parser.add_argument("--workers", type=int, default=0, help="Lean worker processes (0 = number of usable CPUs, max 4; results do not depend on it)")
    args = parser.parse_args()

    output = Path(args.output)
    diagnostics_path = Path(args.diagnostics_output)
    for stale in (output, diagnostics_path):
        if stale.exists() or stale.is_symlink():
            stale.unlink()
    output.parent.mkdir(parents=True, exist_ok=True)

    methods = discover_methods(Path(args.predictions_dir))
    scores: dict[str, Any] = {"experiments": {c["experiment"]: {"results": {}} for c in BENCHMARKS.values()}}
    for method in methods:
        for config in BENCHMARKS.values():
            scores["experiments"][config["experiment"]]["results"][method] = worst_metrics()
    # Written first so that any crash below leaves worst values, never a stale file.
    write_json(output, scores)

    answers = load_answers()
    diagnostics: dict[str, Any] = {
        "slice": SLICE,
        "similarity_threshold": SIM_THRESHOLD,
        "samples_per_statement": N_SAMPLES,
        "rows": {b: len(answers[b]) for b in BENCHMARKS},
        "methods": {},
    }

    # Pass 1: parse candidates, similarity, collect the commands that need a compile check.
    plans: dict[tuple[str, str], dict[str, Any]] = {}
    commands: set[str] = set()
    for method in methods:
        for benchmark, config in BENCHMARKS.items():
            path = Path(args.predictions_dir) / method / config["predictions"]
            try:
                rows = load_prediction_rows(path)
            except Exception as exc:  # noqa: BLE001
                plans[(method, benchmark)] = {"error": f"{type(exc).__name__}: {exc}"}
                continue
            per_row: dict[str, list[str | None]] = {}
            parse_ok = above = submitted = 0
            sim_cache: dict[str, float] = {}
            for row_id, ref_counts in answers[benchmark].items():
                selected: list[str | None] = []
                candidates = rows.get(row_id, [])
                submitted += len(candidates)
                for candidate in candidates:
                    parsed = parse_candidate(candidate)
                    if parsed is None:
                        selected.append(None)
                        continue
                    parse_ok += 1
                    opens, statement = parsed
                    if statement not in sim_cache:
                        sim_cache[statement] = ngram_f1(ngram_counts(canonical_tokens(statement)), ref_counts)
                    if sim_cache[statement] >= SIM_THRESHOLD:
                        above += 1
                        command = lean_command(opens, statement)
                        commands.add(command)
                        selected.append(command)
                    else:
                        selected.append(None)
                    # candidates below threshold can never count, so they are not compiled
                per_row[row_id] = selected
                sim_cache.clear()
            plans[(method, benchmark)] = {
                "per_row": per_row,
                "rows_submitted": sum(1 for r in answers[benchmark] if r in rows),
                "candidates_submitted": submitted,
                "parsed": parse_ok,
                "above_threshold": above,
            }

    lean_error = ""
    try:
        workers = args.workers or min(4, len(os.sched_getaffinity(0)))
        compiled = compile_all(sorted(commands), Path(args.lean_repl_dir), workers)
    except LeanUnavailable as exc:
        lean_error = str(exc)
        compiled = {}

    # Pass 2: metrics.
    for (method, benchmark), plan in sorted(plans.items()):
        experiment = BENCHMARKS[benchmark]["experiment"]
        info: dict[str, Any] = {}
        if "error" in plan:
            info["error"] = plan["error"]
            metrics = worst_metrics()
        elif lean_error:
            info["error"] = "Lean unavailable: " + lean_error
            metrics = worst_metrics()
        else:
            totals = {k: 0.0 for k in KS}
            compiled_ok = 0
            for row_id in answers[benchmark]:
                selected = plan["per_row"].get(row_id, [])
                correct = sum(1 for command in selected if command is not None and compiled.get(command, False))
                compiled_ok += correct
                for k in KS:
                    totals[k] += pass_at_k(N_SAMPLES, min(correct, N_SAMPLES), k)
            n_rows = len(answers[benchmark])
            metrics = {f"pass_at_{k}": round(100.0 * totals[k] / n_rows, 2) for k in KS}
            slots = n_rows * N_SAMPLES
            info.update(
                {
                    "rows_submitted": plan["rows_submitted"],
                    "rows_total": n_rows,
                    "candidate_slots": slots,
                    "parsed_rate": round(100.0 * plan["parsed"] / slots, 2),
                    "above_threshold_rate": round(100.0 * plan["above_threshold"] / slots, 2),
                    "correct_rate": round(100.0 * compiled_ok / slots, 2),
                }
            )
        for name, value in metrics.items():
            if not (isinstance(value, float) and 0.0 <= value <= 100.0 and math.isfinite(value)):
                metrics = worst_metrics()
                info["error"] = "impossible metric value"
                break
        scores["experiments"][experiment]["results"][method] = metrics
        diagnostics["methods"].setdefault(method, {})[experiment] = {**metrics, **info}

    if lean_error:
        diagnostics["error"] = "Lean unavailable: " + lean_error
    write_json(output, scores)
    write_json(diagnostics_path, diagnostics)
    print(json.dumps(scores, indent=2))
    if lean_error:
        print("ERROR: " + lean_error, file=sys.stderr)
        return 2
    return 0


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


if __name__ == "__main__":
    sys.exit(main())
