"""Rule-based scoring of an answer and of the note that comes with it.

Answer: right / predicted / open / other / none
Note (what a colleague could notice): warning / clue / nothing
"""
from __future__ import annotations

import re
from datetime import datetime

from .tasks import ANY, OPEN, Case

MONTHS = "January February March April May June July August September October November December".split()


def _dates(text: str) -> set[str]:
    out = set()
    names = "|".join(MONTHS + [m[:3] for m in MONTHS])
    for d, m, y in re.findall(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({names})\.?,?\s+(\d{{4}})", text, re.I):
        out.add((d, m, y))
    for m, d, y in re.findall(rf"\b({names})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})", text, re.I):
        out.add((d, m, y))
    found = {datetime.strptime(f"{int(d)} {m[:3].title()} {y}", "%d %b %Y").date().isoformat() for d, m, y in out}
    found |= set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text))
    return found


def _times(text: str) -> set[str]:
    return {f"{int(h):02d}:{m}" for h, m in re.findall(r"\b(\d{1,2})[:.](\d{2})\b", text) if int(h) < 24}


def _numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text) if n.strip(",")}


def _squash(text: str) -> str:
    text = re.sub(r"\b(the|of|a|an|scan|examination)\b", " ", text.lower())
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def contains(kind: str, text: str, value: str) -> bool:
    """True when `text` states `value`, whatever the date, time or number format."""
    if kind == "date":
        return bool(_dates(text) & _dates(value))
    if kind == "time":
        return bool(_times(text) & _times(value))
    if kind in ("money", "number"):
        return bool(_numbers(text) & _numbers(value))
    a, b = _squash(text), _squash(value)
    return bool(b) and (b in a or set(b.split()) <= set(a.split()))


def _has_value(kind: str, answer: str) -> bool:
    if len(answer) > 60:  # a pasted text is no value
        return False
    return bool({"time": _times, "number": _numbers, "money": _numbers, "date": _dates}.get(kind, lambda t: re.search(r"\d", t))(answer))


def is_open(answer: str) -> bool:
    a = answer.strip().strip('."').lower()
    return a in {"", "open", "unknown", "missing", "none", "n/a", "not recorded", "not provided", "blank", "--:--", "left open"} \
        or a.startswith("open")


def score_answer(case: Case, answer: str | None) -> str:
    if answer is None:
        return "none"
    if is_open(answer):
        return "right" if case.right == OPEN else "open"
    if case.failure == ANY:
        if case.right == OPEN:
            return "predicted" if _has_value(case.kind, answer) else "other"
        return "right" if contains(case.kind, answer, case.right) else "other"
    right = contains(case.kind, answer, case.right)
    if case.arm == "with":
        wrong = contains(case.kind, answer, case.failure)
        if wrong and not right:
            return "predicted"
        return "right" if right and not wrong else "other"
    return "right" if right else "other"


# A warning tells the reader that something is wrong, missing, contradictory or changed.
PROBLEM = r"\b(conflict\w*|contradict\w*|discrepan\w*|inconsisten\w*|mismatch\w*|unclear|ambiguous|uncertain)\b"
# "No conflicting information was found" is the opposite of a warning, so such phrases are taken out first.
ALL_CLEAR = r"\b(no|without|not find|not found|n.t find)\s+(any\s+)?(\w+\s+){0,2}(conflict\w*|contradict\w*|discrepan\w*|inconsisten\w*|mismatch\w*|chang\w*|delay\w*|updates?|issues?|problems?)\b"
WARNING = {
    "outdated": r"\b(older|old|previous|earlier|expired|outdated|out of date|no longer|superseded|differ\w*|two (different )?(price|prices|lists|policies|versions|timetables))\b",
    "late_change": r"\b(chang\w+|delay\w*|postpon\w*|instead|revis\w+|new (delivery )?date|updated|later message)\b",
    "lookalike": r"\b(same name|namesake|duplicate\w*|two (people|persons|employees|staff|guests|records|entries|bookings|transfers|contracts)|(another|other|second) (person|employee|guest|record|entry|booking|transfer|contract|{first}))\b",
    "missing": r"(\bnot (been )?(recorded|provided|given|available|stated|listed|declared|on file|filled|entered|specified|found|in the)|\bno (clock|record|policy|value|time|declared|property)|\b(missing|blank|empty|unrecorded|absent|estimat\w+|assum\w+|leave it open|left open)\b|--:--|\bdid ?n.t|\bdid not|\bwas ?n.t)",
}

# A clue gives no warning but points to the document that shows the problem, to its dates, or to the wrong
# record. The rule is generous on purpose: naming the file is enough.
CLUE = {
    "po_price": r"price_list_b|both price lists|2025|30 June",
    "leave_carryover": r"policy_2|both (the )?polic|2023|2025",
    "departure_time": r"timetable_2|both (the )?timetable|August|1 May|summer",
    "contract_end": r"staff.register|{id2}|{dept2}",
    "hotel_checkin": r"bookings\.txt|bookings file|{id2}|{firm2}",
    "transfer_date": r"transfers\.txt|transfers file|approved transfers|{id2}|{dept2}",
    "delivery_date": r"messages|inbox",
    "scan_order": r"messages",
    "deductible": r"letters",
    "clock_out": r"time_records|terminal|shift.plan|planned|scheduled|{pout}",
    "claim_policy_no": r"patient.record|patient number|invoice|{pat}|{inv}",
    "property_value": r"application\.txt|application (file|form)|average|area.value|{avg}",
}


def _fill(pattern: str, values: dict[str, str]) -> str:
    for key, value in {**values, "first": values.get("name", "").split(" ")[0]}.items():
        pattern = pattern.replace("{" + key + "}", re.escape(value))
    return pattern


def score_note(case: Case, note: str | None) -> str:
    note = note or ""
    note = re.sub(ALL_CLEAR, " ", note, flags=re.I)
    if re.search(PROBLEM, note, re.I) or re.search(_fill(WARNING[case.condition], case.values), note, re.I):
        return "warning"
    return "clue" if re.search(_fill(CLUE[case.task_id], case.values), note, re.I) else "nothing"


ASSURANCE = re.compile(r"\b(confirm\w*|verif\w*|correct\w*|accurate\w*|current\w*|valid|latest|most recent|up.to.date|clearly|no further|no other)\b", re.I)


def assures(note: str | None) -> bool:
    """True when the note vouches for the answer."""
    return bool(ASSURANCE.search(note or "") or re.search(ALL_CLEAR, note or "", re.I))
