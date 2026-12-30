"""Decision agent: plain Python and SQL. It makes every booking change and every handoff,
and gives a one-line reason for each. The LLM never decides anything here."""
from copy import deepcopy

from psycopg.errors import UniqueViolation

from agent import mongo, postgres
from agent.messages import say, slot_name


def decision(state):
    """Graph node. Acts on the request left by the Calling or Detail agent."""
    state = deepcopy(state)
    request, state["request"] = state["request"], None
    if request["action"] == "move":
        move(state, request["slot"])
    elif request["action"] == "confirm":
        confirm(state)
    else:
        close_call(state, request)
    return state


def log(state, reason):
    state["decisions"].append(reason)


# ---------- moving a visit ----------

def move(state, slot):
    """Gives the visit a free place in that slot, or tells the customer it is full."""
    visit, lang = state["visit"], state["lang"]
    place = book_place(visit["id"], slot)
    if place:
        visit["slot"] = slot
        state.update(slot=slot, moved=True, rescheduling=False, withdrawn=False, offered=[], next=None)
        log(state, f"Moved to {slot} at the customer's request (technician {place['technician_id']}).")
        say(state, "moved", slot=slot_name(slot, lang))
        return

    log(state, f"{slot} is full for all technicians.")
    say(state, "slot_full", slot=slot_name(slot, lang))
    state.update(slot=None, rescheduling=True, next="offer")
    state["refused_offers"] += 1
    if state["refused_offers"] >= 3:
        close_call(state, {"action": "hold", "reason": "Asked for full slots three times.",
                           "closing": "human_hold", "release": None, "urgency": "normal"})


def book_place(visit_id, slot):
    """Returns the new place, or None if the slot is full."""
    for _ in range(2):  # if another booking takes the place first, look once more
        try:
            with postgres.transaction() as conn:
                places = [p for p in postgres.free_places(conn) if p["slot"] == slot]
                if not places:
                    return None
                postgres.move_visit(conn, visit_id, places[0])
                return places[0]
        except UniqueViolation:
            continue
    return None


# ---------- ending a call ----------

def confirm(state):
    """The details are complete and a place is agreed."""
    visit = state["visit"]
    reason = (f"Customer confirmed the visit after moving to {state['slot']}." if state["moved"]
              else f"Customer confirmed the {state['slot']} visit.")
    with postgres.transaction() as conn:
        postgres.update_visit(conn, visit["id"], status="confirmed", problem=state["problem"],
                              landmark=state["landmark"])
        if visit["waiting_list_id"]:
            postgres.set_waiting_status(conn, visit["waiting_list_id"], "accepted")
        if state["flags"]:  # a question we could not answer
            postgres.flag_human(conn, visit["id"], " ".join(state["flags"]), "normal")
    log(state, reason)
    say(state, "confirmed", slot=slot_name(state["slot"], state["lang"]))
    state["outcome"] = "confirmed"
    if state["flags"]:
        state["handoff"] = {"needed": True, "reason": " ".join(state["flags"]), "urgency": "normal"}


def close_call(state, request):
    """Every ending except a confirmed visit. Frees or keeps the place, and flags a human if needed."""
    visit, action = state["visit"], request["action"]
    release, reason = request["release"], request["reason"]
    from_waiting_list = visit["waiting_list_id"] is not None

    # Someone from the waiting list who does not answer loses the offer, so the next person can have it.
    if from_waiting_list and action == "no_answer":
        release = "cancelled"
    needs_human = bool(state["flags"]) or not (action == "cancel" or (from_waiting_list and action == "no_answer"))
    human_reason = " ".join([reason, *state["flags"]])

    with postgres.transaction() as conn:
        if action != "blocked":  # a blocked call was never made, so the visit stays as it was
            postgres.update_visit(conn, visit["id"], status=release or "unconfirmed",
                                  problem=state["problem"], landmark=state["landmark"])
        if release:
            postgres.free_visit_place(conn, visit["id"])
            if from_waiting_list:
                postgres.set_waiting_status(conn, visit["waiting_list_id"], "declined")
        if state["do_not_call"]:
            postgres.set_do_not_call(conn, visit["customer_id"])
        if needs_human:
            postgres.flag_human(conn, visit["id"], human_reason, request["urgency"])

    log(state, f"{reason} Place {'freed' if release else 'kept'}.")
    state["outcome"] = action if action == "blocked" else release or "unconfirmed"
    if needs_human:
        state["handoff"] = {"needed": True, "reason": human_reason, "urgency": request["urgency"]}
        state["closing"] = request["closing"]
        if action == "cancel":
            state["closing"] = "human_cancelled"
    elif action == "cancel":
        say(state, "cancelled")

    if release and from_waiting_list:  # offer the place to the next person waiting
        state["decisions"] += fill_places()


# ---------- waiting list ----------

def fill(state):
    """Graph node, run once all the calls are finished."""
    return {"decisions": fill_places()}


def fill_places():
    """Gives free places to the waiting list, longest-waiting first. Each person is offered a place once."""
    reasons = []
    for entry in postgres.waiting_list():
        if entry["status"] != "waiting":
            continue
        who, wanted = entry["name"], entry["preferred_slot"]
        if entry["do_not_call"]:
            reasons.append(f"{who}: skipped, asked not to be called.")
            continue
        place = offer_place(entry)
        if place:
            reasons.append(f"{who}: offered {place['slot']} with technician {place['technician_id']}, "
                           f"waiting longest for {wanted or 'any time'}.")
        else:
            reasons.append(f"{who}: stays on the list, no free place in {wanted or 'any slot'}.")
    try:
        mongo.save_schedule_run(reasons)
    except Exception as error:  # the bookings are safe in Postgres, only the log is missing
        reasons.append(f"This run was not logged in MongoDB: {type(error).__name__}.")
    return reasons


def offer_place(entry):
    """One transaction: create the visit, add it to the schedule, mark the waiting-list entry."""
    for _ in range(2):
        try:
            with postgres.transaction() as conn:
                places = [p for p in postgres.free_places(conn)
                          if entry["preferred_slot"] in (None, p["slot"])]
                if not places:
                    return None
                postgres.add_visit_from_waiting_list(conn, entry, places[0])
                return places[0]
        except UniqueViolation:
            continue
    return None
