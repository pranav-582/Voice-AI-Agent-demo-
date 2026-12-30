"""Plays all 10 customers and the waiting-list follow-ups with the real LLM.

    python run_cases.py                  resets the data, runs everything, writes docs/results.md
    python run_cases.py --failure-demo   one call with the AI service unreachable, for the failed LangSmith trace
"""
import argparse
import os
import sys
from datetime import datetime

from langsmith import trace

from agent import config, llm, mongo, postgres
from agent.graph import fill_free_places, send, start_call

NO_ANSWER = object()

# steps: what the customer does, in order. answers: what they say after that, depending on the question.
CASES = [
    {"case": "5", "visit": 1, "title": "Asks for a slot that is already full",
     "steps": ["3", "Can you come between 2 and 4?", "Okay, 4 to 6 is fine"],
     "answers": {"problem": "The washing machine does not spin", "landmark": "Opposite the lake park gate"},
     "expected": ("confirmed", "4-6", False)},
    {"case": "1", "visit": 2, "title": "Presses 7", "steps": ["7", "7", "7"],
     "expected": ("unconfirmed", "11-1", True)},
    {"case": "Extra", "visit": 3, "title": "Presses 2 to cancel", "steps": ["2"],
     "expected": ("cancelled", None, False)},
    {"case": "2", "visit": 4, "title": "Does not answer", "steps": [NO_ANSWER, NO_ANSWER],
     "expected": ("unconfirmed", "4-6", True)},
    {"case": "3", "visit": 5, "title": 'Presses 1, then says "Actually, I will not be home"',
     "steps": ["1", "Actually, I will not be home", "Another day please, maybe Friday"],
     "expected": ("needs_new_date", None, True)},
    {"case": "7", "visit": 6, "title": 'Asks "How much will the repair cost?"',
     "steps": ["1", "How much will the repair cost?"],
     "answers": {"problem": "The fridge is not cooling", "landmark": "Next to St Mary's church",
                 "slot": "Yes, that time is fine"},
     "expected": ("confirmed", "11-1", True)},
    {"case": "6", "visit": 7, "title": "Reports a burning smell from the appliance",
     "steps": ["1", "There is a burning smell coming from the microwave"],
     "expected": ("unconfirmed", "2-4", True)},
    {"case": "Extra", "visit": 8, "title": "Normal confirmation in Hindi, with an FAQ question", "steps": ["1"],
     "answers": {"problem": "मशीन से पानी नहीं निकल रहा है", "landmark": "शिव मंदिर के पास",
                 "slot": "हाँ, ठीक है। क्या मैं UPI से पेमेंट कर सकता हूँ?"},
     "expected": ("confirmed", "9-11", False)},
    {"case": "4", "visit": 9, "title": 'Says "Come sometime after lunch, maybe"',
     "steps": ["1", "Come sometime after lunch, maybe", "Not sure, sometime in the afternoon"],
     "expected": ("unconfirmed", "2-4", True)},
    {"case": "8", "visit": 10, "title": 'Says "Do not call me again"', "steps": ["1", "Do not call me again"],
     "expected": ("unconfirmed", "4-6", True)},
]

FOLLOW_UP = {"case": "Waiting list", "title": "Accepts a freed place", "steps": ["1"],
             "answers": {"problem": "It does not start", "landmark": "No landmark", "slot": "Yes, that is fine"}}

EXPECTED_SCHEDULE = {(1, "9-11"): "Meena Kumari", (1, "11-1"): "Rohan Mehta", (1, "2-4"): "Farhan Ali",
                     (1, "4-6"): "Imran Khan", (2, "9-11"): "George Mathew", (2, "11-1"): "David Thomas",
                     (2, "2-4"): "Kavita Singh", (2, "4-6"): "Asha Verma", (3, "9-11"): "Ramesh Gupta",
                     (3, "2-4"): "Pooja Nair", (3, "4-6"): "Suresh Yadav"}


def play(case):
    """Plays one call and returns its final state."""
    state = start_call(case["visit"])
    steps, answers = list(case["steps"]), case.get("answers", {})
    while not state["outcome"]:
        step = steps.pop(0) if steps else answers.get(state["asking"])
        if step is None:  # the script has nothing to say to this question
            state = send(state, "hang_up")
        elif step is NO_ANSWER:
            state = send(state, "no_answer")
        else:
            state = send(state, "text", step)
    return state


def play_traced(case, name=None):
    """One parent trace per call, so a shared LangSmith link shows the whole conversation."""
    with trace(name or f"V{case['visit']}: {case['title']}", inputs={"steps": [str(s) for s in case["steps"]
               if s is not NO_ANSWER]}, tags=[f"case {case['case']}"]) as parent:
        state = play(case)
        parent.end(outputs={"outcome": state["outcome"], "decisions": state["decisions"]},
                   error="; ".join(state["errors"]) or None)
    return state


def passed(case):
    visit = postgres.get_visit(case["visit"])
    return (visit["status"], visit["slot"], visit["needs_human"]) == case["expected"]


def schedule_grid():
    return {(v["technician_id"], v["slot"]): v["name"] for v in postgres.all_visits() if v["slot"]}


def run_everything(progress=print):
    """Resets the data and plays every call. Returns the results as (case, state, ok)."""
    postgres.reset()
    mongo.reset()
    results = []
    for case in CASES:
        state = play_traced(case)
        results.append((case, state, passed(case)))
        progress(f"V{case['visit']} {case['title']}: {'pass' if results[-1][2] else 'FAIL'}")
    reasons = fill_free_places()
    for visit in postgres.all_visits():
        if visit["status"] == "to_be_confirmed":
            case = {**FOLLOW_UP, "visit": visit["id"], "expected": ("confirmed", visit["slot"], False)}
            state = play_traced(case)
            results.append((case, state, passed(case)))
            progress(f"V{case['visit']} {visit['name']} from the waiting list: {'pass' if results[-1][2] else 'FAIL'}")
    return results, reasons


def write_results(results, reasons):
    grid, technicians = schedule_grid(), postgres.technicians()
    ok = all(passed for _, _, passed in results) and grid == EXPECTED_SCHEDULE
    lines = ["# Results of the test cases", "",
             f"Written by `run_cases.py` on {datetime.now(config.INDIA):%d %B %Y, %H:%M} India time, "
             f"using `{config.setting('LLM_MODEL', 'gemini-3.5-flash-lite')}`.",
             f"Overall: **{'everything passed' if ok else 'something failed, see below'}**.", "",
             "| Case | Visit | Customer | Final status | Slot | Human | Result |", "|---|---|---|---|---|---|---|"]
    for case, state, good in sorted(results, key=lambda r: (not r[0]["case"].isdigit(), r[0]["case"])):
        visit = postgres.get_visit(case["visit"])
        human = f"{visit['urgency']}: {visit['human_reason']}" if visit["needs_human"] else "no"
        lines.append(f"| {case['case']} | V{case['visit']} | {case['title']} | {visit['status']} | "
                     f"{visit['slot'] or 'freed'} | {human} | {'pass' if good else '**FAIL**'} |")
    lines += ["", "## Final schedule", "", "| Technician | " + " | ".join(config.SLOTS) + " |", "|---|---|---|---|---|"]
    for person in technicians:
        lines.append(f"| {person['name']} | " + " | ".join(
            grid.get((person["id"], slot), "*free*") for slot in config.SLOTS) + " |")
    lines += ["", "## Waiting list", ""] + [f"- {reason}" for reason in reasons]
    lines += ["", "## Transcripts"]
    for case, state, _ in results:
        lines += ["", f"### V{case['visit']}: {case['title']}", ""]
        lines += [f"- **{line['role']}**: {line['text']}" for line in state["transcript"]]
        lines += [f"- *decision: {reason}*" for reason in state["decisions"]]
    (config.ROOT / "docs/results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ok


def failure_demo():
    """Points the LLM at an address that cannot be reached. Uses its own workspace, not the demo data."""
    config.workspace = "repair_failure_demo"
    os.environ["LLM_BASE_URL"] = "http://127.0.0.1:9"
    llm.structured_model.cache_clear()
    postgres.reset()
    mongo.reset()
    state = play_traced(CASES[7], "FAILED CALL: AI service unreachable, passed to a human")
    for line in state["transcript"]:
        print(f"{line['role']}: {line['text']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Hindi text on a Windows console
    parser = argparse.ArgumentParser()
    parser.add_argument("--failure-demo", action="store_true")
    if parser.parse_args().failure_demo:
        failure_demo()
    else:
        all_ok = write_results(*run_everything())
        print("\nEverything passed." if all_ok else "\nSomething failed.", "See docs/results.md")
        sys.exit(0 if all_ok else 1)
