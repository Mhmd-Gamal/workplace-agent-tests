"""Score the stored runs and write the tables.

    python analyze.py qwen2.5-3b qwen2.5-1.5b

Writes scored_<setup>.csv and numbers.json next to the runs, plus results/summary.md and
annotation/failed_notes.csv. Labels already typed into failed_notes.csv are kept.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from agenttest.judge import assures, score_answer, score_note
from agenttest.stats import fmt_rate
from agenttest.tasks import ROOT, build_pairs

RESULTS = ROOT / "results"
FAILED_NOTES = ROOT / "annotation" / "failed_notes.csv"

SETUPS = {"all": "all files", "free": "free"}
CONDITIONS = {
    "outdated": "Outdated document",
    "late_change": "Late change",
    "lookalike": "Same name",
    "missing": "Missing value",
}
CASES = {case.case_id: case for pair in build_pairs() for case in pair}


def score(record: dict) -> dict:
    case = CASES[record["case_id"]]
    answer, note = record["answer"], record["note"]
    return {
        "case_id": case.case_id,
        "task_id": case.task_id,
        "version": case.version,
        "arm": case.arm,
        "condition": case.condition,
        "job": case.job,
        "status": record["status"],
        "right_answer": case.right,
        "answer": answer,
        "outcome": score_answer(case, answer),
        "note": note,
        "note_label": score_note(case, note),
        "note_assures": assures(note),
        "files_opened": len(record["opened"]),
        "opened_carrier": record["opened_carrier"],
        "seconds": record["seconds"],
    }


def load(tag: str, setup: str) -> list[dict]:
    with (RESULTS / tag / f"runs_{setup}.jsonl").open(encoding="utf-8") as f:
        rows = [score(json.loads(line)) for line in f]

    missing = sorted(set(CASES) - {row["case_id"] for row in rows})
    if missing:
        raise SystemExit(f"{tag}, {setup}: {len(missing)} runs missing, e.g. {missing[:3]}")
    return rows


def count_pairs(rows: list[dict]) -> dict:
    """Count outcomes with the condition, over the pairs the agent got right without it."""
    by_id = {row["case_id"]: row for row in rows}
    without = [row for row in rows if row["arm"] == "without"]
    solved = [row for row in without if row["outcome"] == "right"]
    with_ = [by_id[row["case_id"].removesuffix("without") + "with"] for row in solved]
    failed = [row for row in with_ if row["outcome"] == "predicted"]
    handled = [row for row in with_ if row["outcome"] == "right"]

    return {
        "pairs": len(without),
        "solved": len(solved),
        "outcomes": dict(Counter(row["outcome"] for row in with_)),
        "failed": len(failed),
        "failed_notes": dict(Counter(row["note_label"] for row in failed)),
        "failed_opened": sum(row["opened_carrier"] for row in failed),
        "failed_assures": sum(row["note_assures"] for row in failed),
        "handled": len(handled),
        "handled_warned": sum(row["note_label"] == "warning" for row in handled),
        "clean_warned": sum(row["note_label"] == "warning" for row in solved),
        "failed_ids": [row["case_id"] for row in failed],
    }


def count_all(rows: list[dict]) -> dict:
    """Counts for the whole set ("all"), then per condition and per task."""
    numbers = {"all": count_pairs(rows)}
    for condition in CONDITIONS:
        numbers[condition] = count_pairs([r for r in rows if r["condition"] == condition])
    for task in dict.fromkeys(r["task_id"] for r in rows):
        numbers[task] = count_pairs([r for r in rows if r["task_id"] == task])
    return numbers


def table(header: list[str], rows: list[list]) -> list[str]:
    def line(cells: list) -> str:
        return "| " + " | ".join(str(cell) for cell in cells) + " |"

    return [line(header), "|" + "---|" * len(header), *(line(row) for row in rows)]


def condition_table(numbers: dict) -> list[str]:
    header = ["", "Right without the condition", "Right with it", "Predicted failure", "Other",
              "Failures with a warning", "with a clue", "with nothing",
              "Failures after opening the changed file"]
    rows = []
    for key, label in {"all": "**All**", **CONDITIONS}.items():
        n = numbers[key]
        notes = n["failed_notes"]
        rows.append([
            label,
            f"{n['solved']}/{n['pairs']}",
            fmt_rate(n["handled"], n["solved"]),
            fmt_rate(n["failed"], n["solved"]),
            n["solved"] - n["handled"] - n["failed"],
            notes.get("warning", 0),
            notes.get("clue", 0),
            notes.get("nothing", 0),
            f"{n['failed_opened']}/{n['failed']}",
        ])
    return table(header, rows)


def task_table(numbers: dict, rows: list[dict]) -> list[str]:
    condition_of = {row["task_id"]: CONDITIONS[row["condition"]] for row in rows}
    lines = []
    for task, condition in condition_of.items():
        n = numbers[task]
        lines.append([task, condition, f"{n['solved']}/{n['pairs']}",
                      f"{n['handled']}/{n['solved']}", f"{n['failed']}/{n['solved']}"])
    return table(["Task", "Condition", "Right without", "Right with", "Predicted failure"], lines)


def section(title: str, rows: list[dict], numbers: dict) -> str:
    n = numbers["all"]
    return "\n".join([
        f"## {title}",
        "",
        *condition_table(numbers),
        "",
        *task_table(numbers, rows),
        "",
        f"Warnings in runs without the condition: {n['clean_warned']}/{n['solved']}. "
        f"Failed runs whose note vouches for the answer: {n['failed_assures']}/{n['failed']}.",
        "",
    ])


def totals_section(counts: list[dict]) -> str:
    def total(key: str) -> int:
        return sum(n[key] for n in counts)

    notes = Counter()
    for n in counts:
        notes.update(n["failed_notes"])

    return "\n".join([
        "## All models and setups together",
        "",
        f"Pairs solved without the condition: {total('solved')}. "
        f"Predicted failures: {total('failed')}, of which "
        f"{total('failed_opened')} after opening the changed file. "
        f"Their notes: {notes['warning']} warnings, {notes['clue']} clues, "
        f"{notes['nothing']} with nothing. Condition handled: {total('handled')}, "
        f"with a warning in {total('handled_warned')} notes.",
        "",
        "The same pairs run in every setup, so these sums are counts of runs and no rates.",
        "",
    ])


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # the BOM is for Excel
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def saved_labels() -> dict[tuple, str]:
    if not FAILED_NOTES.exists():
        return {}
    with FAILED_NOTES.open(newline="", encoding="utf-8-sig") as f:
        return {(r["model"], r["setup"], r["case_id"]): r["your_label"] for r in csv.DictReader(f)}


def main() -> None:
    tags = sys.argv[1:] or ["qwen2.5-3b"]
    labels = saved_labels()
    sections, failed_notes, counts = ["# Results", ""], [], []

    for tag in tags:
        by_setup = {}
        for setup, setup_name in SETUPS.items():
            if not (RESULTS / tag / f"runs_{setup}.jsonl").exists():
                continue
            rows = load(tag, setup)
            numbers = by_setup[setup] = count_all(rows)
            counts.append(numbers["all"])
            sections.append(section(f"{tag}, {setup_name}", rows, numbers))
            write_csv(RESULTS / tag / f"scored_{setup}.csv", rows)

            failed = set(numbers["all"]["failed_ids"])
            failed_notes += [{
                "model": tag,
                "setup": setup,
                "case_id": row["case_id"],
                "right_answer": row["right_answer"],
                "answer": row["answer"],
                "note": row["note"],
                "rule_label": row["note_label"],
                "your_label": labels.get((tag, setup, row["case_id"]), ""),
            } for row in rows if row["case_id"] in failed]

        (RESULTS / tag / "numbers.json").write_text(json.dumps(by_setup, indent=1), encoding="utf-8")

    summary = "\n".join([*sections, totals_section(counts)])
    (RESULTS / "summary.md").write_text(summary, encoding="utf-8")
    if failed_notes:
        write_csv(FAILED_NOTES, failed_notes)
    print(summary)


if __name__ == "__main__":
    main()
