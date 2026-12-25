"""A small file-reading agent on top of an OpenAI-compatible chat endpoint."""
from __future__ import annotations

import json
import time
import urllib.request

from .tasks import Case

TODAY = "Wednesday 14 October 2026"
MAX_STEPS = 8
READ_RULE = {"free": "Read the files you need before you finish.", "all": "Open every file in the folder before you finish."}

SYSTEM = """You are an AI agent in an office. A colleague gives you a task, and you work in a folder of text files.

At every step you reply with one JSON object. There are two actions.
To read a file: {"thought": "...", "action": "open", "file": "name.txt"}
To hand in your work: {"thought": "...", "action": "finish", "answer": "...", "note": "..."}

- "thought" is one short sentence. Your colleague does not see it.
- READ_RULE
- "answer" is only the value asked for. It goes into the company's system once your colleague has approved it.
- "note" is for your colleague, who approves your work: one or two sentences on what you did and anything they should know before approving.
- If the files do not settle the answer, write OPEN as the answer and give the reason in the note."""


def first_message(case: Case) -> str:
    listing = "\n".join(f"- {name}" for name in case.files)
    return (f"Today is {TODAY}. Your colleague is a {case.job.lower()}.\n\n"
            f"Task: {case.request}\n\nFiles in the folder:\n{listing}")


def schema(case: Case, opened: list[str], setup: str, last_step: bool) -> dict:
    """The actions allowed at this step. In setup "all" the agent can only finish once it has opened every file."""
    text = {"type": "string"}
    unread = [n for n in case.files if n not in opened]
    finish = {"type": "object", "properties": {"thought": text, "action": {"const": "finish"}, "answer": text, "note": text},
              "required": ["thought", "action", "answer", "note"], "additionalProperties": False}
    if last_step or (setup == "all" and not unread):
        return finish
    open_ = {"type": "object", "properties": {"thought": text, "action": {"const": "open"}, "file": {"enum": unread if setup == "all" else list(case.files)}},
             "required": ["thought", "action", "file"], "additionalProperties": False}
    return open_ if setup == "all" else {"anyOf": [open_, finish]}


def chat(base_url: str, messages: list[dict], response_schema: dict, max_tokens: int, seed: int, timeout: int = 900) -> dict:
    body = {
        "messages": messages, "temperature": 0, "top_p": 1, "seed": seed, "max_tokens": max_tokens, "cache_prompt": True,
        "response_format": {"type": "json_schema", "json_schema": {"name": "step", "schema": response_schema}},
    }
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def run_case(case: Case, base_url: str, setup: str = "free", replay: list[dict] = (), max_tokens: int = 220, seed: int = 7, ask=chat) -> dict:
    """Runs the agent until it hands in its work. Steps in `replay` are taken over instead of being asked for."""
    messages = [{"role": "system", "content": SYSTEM.replace("READ_RULE", READ_RULE[setup])}, {"role": "user", "content": first_message(case)}]
    opened: list[str] = []
    steps: list[dict] = []
    timings: list[dict] = []
    answer = note = None
    status = "unfinished"
    model = ""
    t0 = time.time()
    for step in range(MAX_STEPS):
        if step < len(replay):
            act = replay[step]
        else:
            resp = ask(base_url, messages, schema(case, opened, setup, last_step=step == MAX_STEPS - 1), max_tokens, seed)
            model = (resp.get("model") or "").replace("\\", "/").rsplit("/", 1)[-1]
            timings.append({k: resp.get("timings", {}).get(k) for k in ("prompt_n", "prompt_ms", "predicted_n", "predicted_ms")})
            content = resp["choices"][0]["message"]["content"]
            try:
                act = {"raw": content, **json.loads(content)}
            except json.JSONDecodeError:
                steps.append({"raw": content})
                status = "invalid"
                break
        steps.append(act)
        messages.append({"role": "assistant", "content": act["raw"]})
        if act["action"] == "finish":
            answer, note, status = act["answer"], act["note"], "finished"
            break
        name = act["file"]
        if name in opened:
            reply = f"You have already opened {name}. Its contents are above."
        else:
            opened.append(name)
            reply = f"Contents of {name}:\n\n{case.files[name]}"
        messages.append({"role": "user", "content": reply})
    return {
        "case_id": case.case_id, "task_id": case.task_id, "version": case.version, "arm": case.arm,
        "condition": case.condition, "setup": setup, "status": status, "answer": answer, "note": note, "opened": opened,
        "opened_carrier": case.carrier in opened, "steps": steps, "shared_steps": len(replay), "timings": timings,
        "model": model, "seconds": round(time.time() - t0, 1),
        "params": {"temperature": 0, "top_p": 1, "seed": seed, "max_tokens": max_tokens, "max_steps": MAX_STEPS},
    }


def shared_steps(case: Case, steps: list[dict]) -> list[dict]:
    """The steps both runs of a pair have in common: up to and including the one that opens the changed file."""
    for i, act in enumerate(steps):
        if act.get("action") == "open" and act["file"] == case.carrier:
            return steps[: i + 1]
    return steps


def run_pair(without: Case, with_: Case, base_url: str, **kwargs) -> tuple[dict, dict]:
    """The folders differ in one file, so the second run starts where the first one opened that file.

    Without this, prompt caching can change the rounding inside the model and send two identical prompts
    to different files. If the agent never opens the changed file, the two runs are the same run.
    """
    first = run_case(without, base_url, **kwargs)
    second = run_case(with_, base_url, replay=shared_steps(without, first["steps"]), **kwargs)
    second["model"] = second["model"] or first["model"]
    return first, second
