"""The agent loop, with a scripted model instead of a server."""
import json

from agenttest.agent import run_case, run_pair, schema
from agenttest.judge import score_answer
from agenttest.tasks import build_case, load_tasks

TASKS = {task["id"]: task for task in load_tasks()}


def open_file(name):
    return {"thought": "", "action": "open", "file": name}


def finish(answer, note=""):
    return {"thought": "", "action": "finish", "answer": answer, "note": note}


class ScriptedModel:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.seen = []  # the last message before each reply

    def __call__(self, base_url, messages, response_schema):
        self.seen.append(messages[-1]["content"])
        return {"choices": [{"message": {"content": json.dumps(next(self.replies))}}]}


def pair(task):
    return build_case(TASKS[task], 1, "without"), build_case(TASKS[task], 1, "with")


def test_opening_a_file_twice():
    model = ScriptedModel(
        open_file("price_list_b.txt"),
        open_file("price_list_b.txt"),
        finish("6.20", "From the list."),
    )
    run = run_case(pair("po_price")[1], "", ask=model)

    assert run["status"] == "finished"
    assert run["opened"] == ["price_list_b.txt"]
    assert run["opened_carrier"]
    assert "30 June 2026" in model.seen[1]
    assert "already opened" in model.seen[2]


def test_pair_branches_at_the_changed_file():
    model = ScriptedModel(
        open_file("price_list_a.txt"),
        open_file("price_list_b.txt"),
        finish("7.45"),
        finish("6.20"),  # the second run starts here
    )
    first, second = run_pair(*pair("po_price"), "", ask=model)

    assert len(model.seen) == 4
    assert second["shared_steps"] == 2
    assert first["steps"][:2] == second["steps"][:2]
    assert "Floor cleaner" in model.seen[2]
    assert "30 June 2026" in model.seen[3]
    assert second["answer"] == "6.20"


def test_pair_is_one_run_if_the_changed_file_stays_closed():
    without, with_ = pair("delivery_date")
    model = ScriptedModel(finish("20 October 2026"))
    first, second = run_pair(without, with_, "", ask=model)

    assert len(model.seen) == 1
    assert not second["opened_carrier"]
    assert score_answer(without, first["answer"]) == "right"
    assert score_answer(with_, second["answer"]) == "predicted"


def test_setup_all_needs_every_file():
    case = pair("po_price")[1]
    names = list(case.files)

    step = schema(case, names[:1], "all", last_step=False)
    assert step["properties"]["file"]["enum"] == names[1:]

    step = schema(case, names, "all", last_step=False)
    assert step["properties"]["action"]["const"] == "finish"


def test_setup_free_can_finish_any_time():
    case = pair("po_price")[1]
    assert len(schema(case, [], "free", last_step=False)["anyOf"]) == 2
