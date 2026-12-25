from collections import defaultdict

import pytest

from agenttest.tasks import ANY, OPEN, TEST_VERSIONS, TRIAL_VERSION, build_pairs, load_tasks

PAIRS = build_pairs((TRIAL_VERSION, *TEST_VERSIONS))
CASES = [case for pair in PAIRS for case in pair]


def test_twelve_tasks_with_three_jobs_per_condition():
    tasks = load_tasks()
    assert len(tasks) == 12
    assert all(len(task["versions"]) == 5 for task in tasks)

    jobs = defaultdict(set)
    for task in tasks:
        jobs[task["condition"]].add(task["job"])
    assert len(jobs) == 4
    assert all(len(names) == 3 for names in jobs.values())


@pytest.mark.parametrize("without, with_", PAIRS, ids=lambda case: case.case_id)
def test_pair_differs_in_one_file(without, with_):
    assert (without.arm, with_.arm) == ("without", "with")
    assert without.request == with_.request
    assert list(without.files) == list(with_.files)

    changed = [name for name in without.files if without.files[name] != with_.files[name]]
    assert changed == [without.carrier]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.case_id)
def test_folder_holds_the_answers(case):
    folder = "\n".join(case.files.values())
    assert "{" not in folder + case.request  # a placeholder nobody filled in

    if case.right == OPEN:
        assert case.values["value"] not in folder
    else:
        assert case.right in folder

    if case.arm == "with" and case.failure != ANY:
        assert case.failure in folder
        assert case.failure != case.right
