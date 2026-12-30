"""Calling agent: the opening line and the 1 / 2 / 3 menu. It needs no LLM."""
from copy import deepcopy

from agent import postgres
from agent.messages import add_line, say, slot_name

MAX_WRONG_KEYS = 3
MAX_NO_ANSWERS = 2


def request(state, action, reason=None, closing=None, release=None, urgency="normal"):
    """Ask the Decision agent to act. The other agents never change a booking themselves.
    closing: the last message to the customer, or None to say nothing.
    release: the visit status to set if the place should be freed, or None to keep the place."""
    state["request"] = {"action": action, "reason": reason, "closing": closing,
                        "release": release, "urgency": urgency}


def hold(state, reason, closing="human_hold"):
    """Keep the place, but let a human settle the visit."""
    request(state, "hold", reason, closing)


def calling(state):
    """Graph node."""
    state = deepcopy(state)
    event = state["event"]

    if state["not_understood"]:  # the Detail agent could not understand words typed at the menu
        state["not_understood"] = False
        wrong_choice(state, None, "not_understood")
    elif event is None:
        start(state)
    elif event["type"] == "no_answer":
        no_answer(state)
    elif event["type"] == "hang_up":
        save(state, None, "hang_up")
        add_line(state, "system", "Customer hung up")
        hold(state, "Customer hung up before choosing.", closing=None)
    elif len(event["text"].strip()) == 1:
        key_pressed(state, event["text"].strip())
    else:  # words instead of a key: the Detail agent reads them, so the event is kept
        save(state, None, "typed_words")
        state["stage"] = "menu_words"
        return state

    state["event"] = None
    return state


def start(state):
    if state["visit"]["do_not_call"]:
        add_line(state, "system", "Call blocked: this customer asked not to be called")
        request(state, "blocked", "Do not phone. The customer asked not to be called.")
    else:
        speak_opening(state)


def speak_opening(state):
    visit = state["visit"]
    say(state, "opening_waiting_list" if visit["waiting_list_id"] else "opening",
        name=visit["name"], appliance=visit["appliance"], slot=slot_name(visit["slot"], state["lang"]))


def key_pressed(state, key):
    add_line(state, "customer", f"[pressed {key}]")
    if key == "1":
        save(state, key, "confirm")
        say(state, "confirm_noted")
        state["stage"] = "detail"
    elif key == "2":
        save(state, key, "cancel")
        request(state, "cancel", "Customer cancelled.", release="cancelled")
    elif key == "3":
        save(state, key, "reschedule")
        say(state, "reschedule_noted")
        state["stage"] = "detail"
        state["rescheduling"] = True
    else:
        save(state, key, "wrong_key")
        wrong_choice(state, key, "wrong_key")


def wrong_choice(state, key, message):
    state["wrong_keys"] += 1
    if state["wrong_keys"] >= MAX_WRONG_KEYS:
        hold(state, f"No valid choice after {MAX_WRONG_KEYS} tries.", closing="human_wrong_keys")
    else:
        say(state, message, key=key)


def no_answer(state):
    save(state, None, "no_answer")
    state["no_answers"] += 1
    add_line(state, "system", f"No answer (attempt {state['no_answers']})")
    if state["no_answers"] >= MAX_NO_ANSWERS:
        request(state, "no_answer", f"No answer after {MAX_NO_ANSWERS} attempts.")
    else:
        speak_opening(state)


def save(state, key, outcome):
    """Every response goes to Postgres, including no answer and wrong keys."""
    state["attempt"] += 1
    postgres.save_response(state["call_id"], state["visit"]["id"], state["attempt"], key, outcome)
