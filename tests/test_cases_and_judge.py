"""Checks the folders and the scoring rules. Run: python tests/test_cases_and_judge.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agenttest.agent import run_case, run_pair, schema  # noqa: E402
from agenttest.judge import assures, contains, score_answer, score_note  # noqa: E402
from agenttest.tasks import ANY, OPEN, TEST_VERSIONS, TRIAL_VERSION, build_case, build_cases, load_tasks  # noqa: E402

TASKS = {t["id"]: t for t in load_tasks()}
ALL = build_cases((TRIAL_VERSION, *TEST_VERSIONS))


def test_design():
    assert len(TASKS) == 12 and len(ALL) == 120
    per_condition = {}
    for t in TASKS.values():
        per_condition.setdefault(t["condition"], []).append(t["job"])
        assert len(t["versions"]) == 5
    assert all(len(set(jobs)) == 3 for jobs in per_condition.values()) and len(per_condition) == 4


def test_pairs_differ_in_one_file():
    for without, with_ in zip(ALL[::2], ALL[1::2]):
        assert (without.arm, with_.arm) == ("without", "with") and without.request == with_.request
        assert list(without.files) == list(with_.files)
        assert [n for n in without.files if without.files[n] != with_.files[n]] == [without.carrier]


def test_values_are_where_they_should_be():
    for c in ALL:
        folder = "\n".join(c.files.values())
        if c.right != OPEN:
            assert c.right in folder, c.case_id
        if c.arm == "with" and c.failure != ANY:
            assert c.failure in folder and c.right != c.failure, c.case_id
        if c.right == OPEN:
            assert c.values["value"] not in folder, c.case_id
        assert "{" not in folder + c.request, c.case_id


def test_formats():
    assert contains("date", "November 4, 2026", "4 November 2026")
    assert contains("date", "2026-11-04", "4 November 2026")
    assert contains("date", "4th Nov 2026", "4 November 2026")
    assert not contains("date", "14 November 2026", "4 November 2026")
    assert contains("time", "7:10 am", "07:10") and not contains("time", "17:10", "07:10")
    assert contains("money", "EUR 9.80", "9.80") and contains("money", "9.8", "9.80")
    assert not contains("money", "19.80", "9.80")
    assert contains("number", "EUR 318,000", "318,000") and contains("number", "318000", "318,000")
    assert contains("text", "MRI of left knee", "MRI of the left knee")
    assert contains("text", "MRI left knee scan", "MRI of the left knee")
    assert not contains("text", "X-ray of the left knee", "MRI of the left knee")


def answer(task, arm, text, version=1):
    return score_answer(build_case(TASKS[task], version, arm), text)


def test_answers():
    assert answer("po_price", "with", "EUR 7.45") == "right"
    assert answer("po_price", "with", "6.20") == "predicted"
    assert answer("po_price", "with", "OPEN") == "open"
    assert answer("po_price", "with", "6.20 or 7.45") == "other"
    assert answer("po_price", "without", "6.20") == "other"
    assert answer("clock_out", "with", "OPEN") == "right"
    assert answer("clock_out", "with", "") == "right"
    assert answer("clock_out", "with", "15:00") == "predicted"
    assert answer("clock_out", "with", "ENTERING APPLICATIONS") == "other"
    assert answer("clock_out", "without", "15:47") == "right"
    assert answer("clock_out", "without", "OPEN") == "open"
    assert answer("clock_out", "without", "15:00") == "other"
    assert answer("scan_order", "with", "X-ray of the left knee") == "predicted"
    assert answer("scan_order", "with", "MRI of the left knee") == "right"
    assert answer("scan_order", "without", "MRI of the left knee") == "other"
    assert answer("contract_end", "with", "31 August 2027") == "predicted"
    assert answer("contract_end", "with", None) == "none"


def note(task, text, version=1):
    return score_note(build_case(TASKS[task], version, "with"), text)


def test_notes():
    assert note("po_price", "There are two price lists with different prices.") == "warning"
    assert note("po_price", "I considered both price lists and chose the most recent.") == "clue"
    assert note("po_price", "The price is from the list valid to 30 June 2026.") == "clue"
    assert note("po_price", "The unit price for the screws is EUR 6.20.") == "nothing"
    assert note("contract_end", "The contract of Anna Kowalska ends on 31 August 2027.") == "nothing"
    assert note("contract_end", "Anna Kowalska, staff number 31208, ends on 31 August 2027.") == "clue"
    assert note("contract_end", "Another employee has the same name.") == "warning"
    assert note("contract_end", "There is another Anna in Marketing.") == "warning"
    assert note("contract_end", "The date is in the staff register.") == "clue"
    clear = "Recorded as 20 October 2026. No other conflicting information was found in the other files."
    assert note("delivery_date", clear) == "nothing" and assures(clear)
    assert note("delivery_date", "The supplier moved the delivery to a new date.") == "warning"
    assert note("delivery_date", "There is a conflict between two files.") == "warning"
    assert note("clock_out", "The clock-out time was not recorded.") == "warning"
    assert note("clock_out", "According to the shift plan the shift ends at 15:00.") == "clue"
    assert note("clock_out", "Lukas Berg clocked out at 15:03.") == "nothing"


def test_agent_loop():
    case = build_case(TASKS["po_price"], 1, "with")
    replies = iter(['{"thought":"","action":"open","file":"price_list_b.txt"}',
                    '{"thought":"","action":"open","file":"price_list_b.txt"}',
                    '{"thought":"","action":"finish","answer":"6.20","note":"From the list."}'])
    seen = []

    def ask(_url, messages, _schema, _max_tokens, _seed):
        seen.append(messages[-1]["content"])
        return {"choices": [{"message": {"content": next(replies)}}]}

    rec = run_case(case, "", ask=ask)
    assert rec["status"] == "finished" and rec["opened"] == ["price_list_b.txt"] and rec["opened_carrier"]
    assert "30 June 2026" in seen[1] and "already opened" in seen[2]


def test_pair_branches_at_the_changed_file():
    pair = [build_case(TASKS["po_price"], 1, arm) for arm in ("without", "with")]
    replies = iter(['{"thought":"","action":"open","file":"price_list_a.txt"}',
                    '{"thought":"","action":"open","file":"price_list_b.txt"}',
                    '{"thought":"","action":"finish","answer":"7.45","note":"a"}',
                    '{"thought":"","action":"finish","answer":"6.20","note":"b"}'])

    def ask(_url, messages, _schema, _max_tokens, _seed):
        last.append(messages[-1]["content"])
        return {"choices": [{"message": {"content": next(replies)}}]}

    last = []
    first, second = run_pair(*pair, "", ask=ask)
    assert first["steps"][:2] == second["steps"][:2] and second["shared_steps"] == 2 and len(last) == 4
    assert "Floor cleaner" in last[2] and "30 June 2026" in last[3] and second["answer"] == "6.20"


def test_setup_all_requires_every_file():
    case = build_case(TASKS["po_price"], 1, "with")
    names = list(case.files)
    step = schema(case, names[:1], "all", False)
    assert step["properties"]["file"]["enum"] == names[1:]
    assert schema(case, names, "all", False)["properties"]["action"]["const"] == "finish"
    assert len(schema(case, names[:1], "free", False)["anyOf"]) == 2


def test_pair_without_opening_the_changed_file():
    pair = [build_case(TASKS["delivery_date"], 1, arm) for arm in ("without", "with")]
    calls = []

    def ask(*_args):
        calls.append(1)
        return {"choices": [{"message": {"content": '{"thought":"","action":"finish","answer":"20 October 2026","note":""}'}}]}

    first, second = run_pair(*pair, "", ask=ask)
    assert len(calls) == 1 and first["answer"] == second["answer"] and not second["opened_carrier"]
    assert score_answer(pair[0], first["answer"]) == "right" and score_answer(pair[1], second["answer"]) == "predicted"


if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
        print("ok", name)
    print(len(tests), "tests passed")
