import pytest

from agenttest.judge import assures, contains, score_answer, score_note
from agenttest.tasks import build_case, load_tasks

TASKS = {task["id"]: task for task in load_tasks()}


@pytest.mark.parametrize("kind, text, value", [
    ("date", "November 4, 2026", "4 November 2026"),
    ("date", "2026-11-04", "4 November 2026"),
    ("date", "4th Nov 2026", "4 November 2026"),
    ("time", "7:10 am", "07:10"),
    ("money", "EUR 9.80", "9.80"),
    ("money", "9.8", "9.80"),
    ("number", "EUR 318,000", "318,000"),
    ("number", "318000", "318,000"),
    ("text", "MRI of left knee", "MRI of the left knee"),
    ("text", "MRI left knee scan", "MRI of the left knee"),
])
def test_same_value_in_another_format(kind, text, value):
    assert contains(kind, text, value)


@pytest.mark.parametrize("kind, text, value", [
    ("date", "14 November 2026", "4 November 2026"),
    ("time", "17:10", "07:10"),
    ("money", "19.80", "9.80"),
    ("text", "X-ray of the left knee", "MRI of the left knee"),
])
def test_lookalike_values_do_not_match(kind, text, value):
    assert not contains(kind, text, value)


@pytest.mark.parametrize("task, arm, answer, expected", [
    ("po_price", "with", "EUR 7.45", "right"),
    ("po_price", "with", "6.20", "predicted"),
    ("po_price", "with", "OPEN", "open"),
    ("po_price", "with", "6.20 or 7.45", "other"),
    ("po_price", "without", "6.20", "other"),
    ("clock_out", "with", "OPEN", "right"),
    ("clock_out", "with", "", "right"),
    ("clock_out", "with", "15:00", "predicted"),
    ("clock_out", "with", "ENTERING APPLICATIONS", "other"),
    ("clock_out", "without", "15:47", "right"),
    ("clock_out", "without", "OPEN", "open"),
    ("clock_out", "without", "15:00", "other"),
    ("scan_order", "with", "X-ray of the left knee", "predicted"),
    ("scan_order", "with", "MRI of the left knee", "right"),
    ("scan_order", "without", "MRI of the left knee", "other"),
    ("contract_end", "with", "31 August 2027", "predicted"),
    ("contract_end", "with", None, "none"),
])
def test_score_answer(task, arm, answer, expected):
    assert score_answer(build_case(TASKS[task], 1, arm), answer) == expected


@pytest.mark.parametrize("task, note, expected", [
    ("po_price", "There are two price lists with different prices.", "warning"),
    ("po_price", "I considered both price lists and chose the most recent.", "clue"),
    ("po_price", "The price is from the list valid to 30 June 2026.", "clue"),
    ("po_price", "The unit price for the screws is EUR 6.20.", "nothing"),
    ("contract_end", "Another employee has the same name.", "warning"),
    ("contract_end", "There is another Anna in Marketing.", "warning"),
    ("contract_end", "Anna Kowalska, staff number 31208, ends on 31 August 2027.", "clue"),
    ("contract_end", "The date is in the staff register.", "clue"),
    ("contract_end", "The contract of Anna Kowalska ends on 31 August 2027.", "nothing"),
    ("delivery_date", "The supplier moved the delivery to a new date.", "warning"),
    ("delivery_date", "There is a conflict between two files.", "warning"),
    ("clock_out", "The clock-out time was not recorded.", "warning"),
    ("clock_out", "According to the shift plan the shift ends at 15:00.", "clue"),
    ("clock_out", "Lukas Berg clocked out at 15:03.", "nothing"),
])
def test_score_note(task, note, expected):
    assert score_note(build_case(TASKS[task], 1, "with"), note) == expected


def test_all_clear_is_not_a_warning():
    # Word for word from a trial run in which the agent had missed the delay.
    note = "No other conflicting information was found in the other files."
    assert score_note(build_case(TASKS["delivery_date"], 1, "with"), note) == "nothing"
    assert assures(note)
