"""Run the agent on every pair and store the full transcripts.

    python run.py --tag qwen2.5-3b --setup all --base-url http://127.0.0.1:8081/v1

Safe to stop and restart: pairs already in the output file are skipped.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agenttest.agent import run_pair
from agenttest.tasks import ROOT, TEST_VERSIONS, TRIAL_VERSION, build_pairs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the agent on every pair.")
    parser.add_argument("--tag", required=True, help="results folder, e.g. qwen2.5-3b")
    parser.add_argument("--base-url", default="http://127.0.0.1:8081/v1")
    parser.add_argument("--setup", choices=["free", "all"], default="all",
                        help="all: the agent must open every file; free: it decides what to read")
    parser.add_argument("--trial", action="store_true",
                        help="run version 0, which is not part of the test")
    return parser.parse_args()


def finished_cases(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8") as f:
        return {json.loads(line)["case_id"] for line in f}


def main() -> None:
    args = parse_args()

    prefix = "trial" if args.trial else "runs"
    out = ROOT / "results" / args.tag / f"{prefix}_{args.setup}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    done = finished_cases(out)
    pairs = build_pairs((TRIAL_VERSION,) if args.trial else TEST_VERSIONS)
    todo = [pair for pair in pairs if pair[1].case_id not in done]
    print(f"{len(pairs) - len(todo)} pairs done, {len(todo)} to run", flush=True)

    with out.open("a", encoding="utf-8") as f:
        for i, (without, with_) in enumerate(todo, 1):
            records = run_pair(without, with_, args.base_url, setup=args.setup)

            # Write both runs at once, so stopping halfway never leaves half a pair behind.
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
            f.flush()

            for r in records:
                opened = "+".join(name.removesuffix(".txt") for name in r["opened"])
                print(f"[{i}/{len(todo)}] {r['case_id']} {r['seconds']}s {opened}"
                      f" -> {r['answer']} | {r['note']}", flush=True)


if __name__ == "__main__":
    main()
