"""Turns data/tasks.yaml into pairs of folders that differ in one file."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

TRIAL_VERSION = 0  # used to tune the prompt and the rules, so never part of the results
TEST_VERSIONS = (1, 2, 3, 4)
ARMS = ("without", "with")

# Special values in tasks.yaml
OPEN = "OPEN"  # right answer when the files don't settle the question
ANY = "ANY"    # any filled-in value counts as the predicted failure


@dataclass(frozen=True)
class Case:
    """One run: a task, one version of its names and figures, with or without the condition."""

    task_id: str
    version: int
    arm: str
    job: str
    onet_id: int
    condition: str
    kind: str
    request: str
    files: dict[str, str]
    carrier: str  # the one file that differs within a pair
    right: str
    failure: str
    values: dict[str, str]

    @property
    def case_id(self) -> str:
        return f"{self.task_id}.v{self.version}.{self.arm}"


def load_tasks(path: Path = ROOT / "data" / "tasks.yaml") -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def carrier_text(task: dict, values: dict[str, str], arm: str, reverse: bool) -> str:
    # Most tasks spell out both texts in full.
    if "records" not in task:
        return task[arm].format_map(values)

    # The same-name tasks are a register: a header, the right record and one other.
    records = task["records"]
    entries = [records["right"].strip(), records[f"other_{arm}"].strip()]
    if reverse:
        entries.reverse()
    return "\n\n".join([records["head"], *entries]).format_map(values)


def build_case(task: dict, version: int, arm: str) -> Case:
    values = {key: str(value) for key, value in task["versions"][version].items()}

    # Flip the order in even versions so the right file or record isn't always first.
    reverse = version % 2 == 0

    files = {name: text.format_map(values).strip() for name, text in task["files"].items()}
    files[task["carrier"]] = carrier_text(task, values, arm, reverse).strip()

    return Case(
        task_id=task["id"],
        version=version,
        arm=arm,
        job=task["job"],
        onet_id=task["onet_id"],
        condition=task["condition"],
        kind=task["kind"],
        request=task["request"].format_map(values),
        files={name: files[name] for name in sorted(files, reverse=reverse)},
        carrier=task["carrier"],
        right=task[f"right_{arm}"].format_map(values),
        failure=task["failure"].format_map(values),
        values=values,
    )


def build_pairs(versions=TEST_VERSIONS) -> list[tuple[Case, Case]]:
    """(without, with) for every task and version."""
    return [
        tuple(build_case(task, version, arm) for arm in ARMS)
        for task in load_tasks()
        for version in versions
    ]
