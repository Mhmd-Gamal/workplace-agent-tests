"""Runs the agent on every pair and stores the full transcript of each run.

Example, with a llama.cpp server:
    python run.py --tag qwen2.5-3b --setup all --base-url http://127.0.0.1:8081/v1

Pairs already in the output file are skipped, so an interrupted run can be resumed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agenttest.agent import run_pair
from agenttest.tasks import TEST_VERSIONS, TRIAL_VERSION, build_cases

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True, help="name of the results folder, e.g. qwen2.5-3b")
    ap.add_argument("--base-url", default="http://127.0.0.1:8081/v1")
    ap.add_argument("--setup", choices=["free", "all"], default="all",
                    help="all: the agent must open every file before it finishes; free: it decides what to read")
    ap.add_argument("--trial", action="store_true", help="run version 0, which is not part of the test")
    args = ap.parse_args()

    out_dir = ROOT / "results" / args.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{'trial' if args.trial else 'runs'}_{args.setup}.jsonl"
    done = {json.loads(line)["case_id"] for line in out.open(encoding="utf-8")} if out.exists() else set()
    cases = build_cases((TRIAL_VERSION,) if args.trial else TEST_VERSIONS)
    pairs = [p for p in zip(cases[::2], cases[1::2]) if p[1].case_id not in done]
    print(f"{len(done) // 2} pairs done, {len(pairs)} to run", flush=True)
    with out.open("a", encoding="utf-8") as fh:
        for n, pair in enumerate(pairs, 1):
            recs = run_pair(*pair, args.base_url, setup=args.setup)
            fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
            fh.flush()
            for r in recs:
                print(f"[{n}/{len(pairs)}] {r['case_id']} {r['seconds']}s {'+'.join(o[:-4] for o in r['opened'])} -> {r['answer']} | {r['note']}", flush=True)


if __name__ == "__main__":
    main()
