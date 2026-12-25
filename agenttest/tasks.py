"""Builds the paired folders from data/tasks.yaml."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TRIAL_VERSION = 0
TEST_VERSIONS = (1, 2, 3, 4)
ARMS = ("without", "with")
OPEN = "OPEN"
ANY = "ANY"


@dataclass(frozen=True)
class Case:
    task_id: str
    version: int
    arm: str
    job: str
    onet_id: int
    condition: str
    kind: str
    request: str
    files: dict[str, str]
    carrier: str
    right: str
    failure: str
    values: dict[str, str]

    @property
    def case_id(self) -> str:
        return f"{self.task_id}.v{self.version}.{self.arm}"


def load_tasks(path: Path | None = None) -> list[dict]:
    return yaml.safe_load((path or ROOT / "data" / "tasks.yaml").read_text(encoding="utf-8"))


def _carrier_text(task: dict, values: dict, arm: str, reverse: bool) -> str:
    if "records" not in task:
        return task[arm].format_map(values)
    rec = task["records"]
    blocks = [rec["right"], rec[f"other_{arm}"]]
    if reverse:
        blocks.reverse()
    return "\n\n".join([rec["head"]] + [b.strip() for b in blocks]).format_map(values) + "\n"


def build_case(task: dict, version: int, arm: str) -> Case:
    values = {k: str(v) for k, v in task["versions"][version].items()}
    reverse = version % 2 == 0
    files = {name: text.format_map(values) for name, text in task["files"].items()}
    files[task["carrier"]] = _carrier_text(task, values, arm, reverse)
    names = sorted(files, reverse=reverse)
    return Case(
        task_id=task["id"], version=version, arm=arm, job=task["job"], onet_id=task["onet_id"],
        condition=task["condition"], kind=task["kind"], request=task["request"].format_map(values),
        files={n: files[n].strip() for n in names}, carrier=task["carrier"],
        right=task[f"right_{arm}"].format_map(values), failure=task["failure"].format_map(values), values=values,
    )


def build_cases(versions=TEST_VERSIONS) -> list[Case]:
    return [build_case(t, v, a) for t in load_tasks() for v in versions for a in ARMS]
