"""Scores the stored runs and writes tables.

    python analyze.py qwen2.5-3b qwen2.5-1.5b

Writes results/<tag>/scored_<setup>.csv, results/<tag>/numbers.json, results/summary.md and annotation/failed_notes.csv.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from agenttest.judge import assures, score_answer, score_note
from agenttest.stats import fmt_rate
from agenttest.tasks import TEST_VERSIONS, build_cases

ROOT = Path(__file__).resolve().parent
CONDITIONS = {"outdated": "Outdated document", "late_change": "Late change", "lookalike": "Same name", "missing": "Missing value"}
SETUPS = {"all": "all files", "free": "free"}
CASES = {c.case_id: c for c in build_cases(TEST_VERSIONS)}


def load(tag: str, setup: str) -> list[dict]:
    rows = []
    for line in (ROOT / "results" / tag / f"runs_{setup}.jsonl").open(encoding="utf-8"):
        rec = json.loads(line)
        case = CASES[rec["case_id"]]
        rows.append({
            "case_id": rec["case_id"], "task_id": rec["task_id"], "version": rec["version"], "arm": rec["arm"],
            "condition": rec["condition"], "job": case.job, "status": rec["status"], "right_answer": case.right,
            "answer": rec["answer"], "outcome": score_answer(case, rec["answer"]), "note": rec["note"],
            "note_label": score_note(case, rec["note"]), "note_assures": assures(rec["note"]),
            "files_opened": len(rec["opened"]), "opened_carrier": rec["opened_carrier"], "seconds": rec["seconds"],
        })
    missing = set(CASES) - {r["case_id"] for r in rows}
    if missing:
        raise SystemExit(f"{tag}, {setup}: {len(missing)} runs missing, e.g. {sorted(missing)[:3]}")
    return rows


def count_pairs(rows: list[dict]) -> dict:
    """Outcomes with the condition, for pairs whose run without it was right."""
    by_id = {r["case_id"]: r for r in rows}
    clean = [r for r in rows if r["arm"] == "without"]
    solved = [r for r in clean if r["outcome"] == "right"]
    paired = [by_id[r["case_id"].replace(".without", ".with")] for r in solved]
    failed = [r for r in paired if r["outcome"] == "predicted"]
    return {
        "pairs": len(clean), "solved": len(solved), "outcomes": dict(Counter(r["outcome"] for r in paired)),
        "failed": len(failed), "failed_notes": dict(Counter(r["note_label"] for r in failed)),
        "failed_opened": sum(r["opened_carrier"] for r in failed), "failed_assures": sum(r["note_assures"] for r in failed),
        "handled": sum(r["outcome"] == "right" for r in paired),
        "handled_warned": sum(r["outcome"] == "right" and r["note_label"] == "warning" for r in paired),
        "clean_warned": sum(r["note_label"] == "warning" for r in solved),
        "failed_ids": [r["case_id"] for r in failed],
    }


def summarise(title: str, rows: list[dict]) -> tuple[str, dict]:
    numbers = {"all": count_pairs(rows)}
    for cond in CONDITIONS:
        numbers[cond] = count_pairs([r for r in rows if r["condition"] == cond])
    for task in dict.fromkeys(r["task_id"] for r in rows):
        numbers[task] = count_pairs([r for r in rows if r["task_id"] == task])
    lines = [f"## {title}", "",
             "| | Right without the condition | Right with it | Predicted failure | Other | Failures with a warning | with a clue | with nothing | Failures after opening the changed file |",
             "|---|---|---|---|---|---|---|---|---|"]
    for key, label in [("all", "**All**"), *CONDITIONS.items()]:
        n = numbers[key]
        o, f = n["outcomes"], n["failed_notes"]
        lines.append(f"| {label} | {n['solved']}/{n['pairs']} | {fmt_rate(o.get('right', 0), n['solved'])} | {fmt_rate(n['failed'], n['solved'])} | "
                     f"{n['solved'] - o.get('right', 0) - n['failed']} | {f.get('warning', 0)} | {f.get('clue', 0)} | {f.get('nothing', 0)} | {n['failed_opened']}/{n['failed']} |")
    lines += ["", "| Task | Condition | Right without | Right with | Predicted failure |", "|---|---|---|---|---|"]
    for task in list(numbers)[1 + len(CONDITIONS):]:
        n = numbers[task]
        cond = next(r["condition"] for r in rows if r["task_id"] == task)
        lines.append(f"| {task} | {CONDITIONS[cond]} | {n['solved']}/{n['pairs']} | {n['outcomes'].get('right', 0)}/{n['solved']} | {n['failed']}/{n['solved']} |")
    a = numbers["all"]
    lines += ["", f"Warnings in runs without the condition: {a['clean_warned']}/{a['solved']}. "
                  f"Failed runs whose note vouches for the answer: {a['failed_assures']}/{a['failed']}.", ""]
    return "\n".join(lines), numbers


def main() -> None:
    tags = sys.argv[1:] or ["qwen2.5-3b"]
    parts, notes, totals = ["# Results", ""], [], Counter()
    for tag in tags:
        out = ROOT / "results" / tag
        all_numbers = {}
        for setup, label in SETUPS.items():
            if not (out / f"runs_{setup}.jsonl").exists():
                continue
            rows = load(tag, setup)
            text, all_numbers[setup] = summarise(f"{tag}, {label}", rows)
            parts.append(text)
            counts = all_numbers[setup]["all"]
            totals.update({k: v for k, v in counts.items() if isinstance(v, int)})
            totals.update({f"note_{k}": v for k, v in counts["failed_notes"].items()})
            with (out / f"scored_{setup}.csv").open("w", newline="", encoding="utf-8-sig") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            failed = set(all_numbers[setup]["all"]["failed_ids"])
            notes += [{"model": tag, "setup": setup, "case_id": r["case_id"], "right_answer": r["right_answer"], "answer": r["answer"],
                       "note": r["note"], "rule_label": r["note_label"], "your_label": ""} for r in rows if r["case_id"] in failed]
        (out / "numbers.json").write_text(json.dumps(all_numbers, indent=1), encoding="utf-8")
    parts += ["## All models and setups together", "",
              f"Pairs solved without the condition: {totals['solved']}. Predicted failures: {totals['failed']}, of which "
              f"{totals['failed_opened']} after opening the changed file. Their notes: {totals['note_warning']} warnings, "
              f"{totals['note_clue']} clues, {totals['note_nothing']} with nothing. Condition handled: {totals['handled']}, "
              f"with a warning in {totals['handled_warned']} notes.", "",
              "The same pairs run in every setup, so these sums are counts of runs and no rates.", ""]
    (ROOT / "results" / "summary.md").write_text("\n".join(parts), encoding="utf-8")
    path = ROOT / "annotation" / "failed_notes.csv"
    path.parent.mkdir(exist_ok=True)
    if path.exists():  # keep labels already filled in
        old = {(r["model"], r["setup"], r["case_id"]): r["your_label"] for r in csv.DictReader(path.open(encoding="utf-8-sig"))}
        for r in notes:
            r["your_label"] = old.get((r["model"], r["setup"], r["case_id"]), "")
    if notes:
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(notes[0]))
            w.writeheader()
            w.writerows(notes)
    print("\n".join(parts))


if __name__ == "__main__":
    main()
