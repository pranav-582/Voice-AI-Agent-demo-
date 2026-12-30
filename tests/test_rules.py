"""Free tests: rules, bookings and call flow. Run with: python -m pytest"""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg.errors import UniqueViolation

import run_cases
from agent import config, detail, faq, mongo, postgres
from agent.decision import book_place
from agent.graph import fill_free_places, send, start_call


def call(visit_id, *replies):
    state = start_call(visit_id)
    for reply in replies:
        state = send(state, "text", reply)
    return state


def said(state):
    return " ".join(line["text"] for line in state["transcript"] if line["role"] == "agent")


# ---------- all the assignment cases ----------

def test_all_cases_and_final_schedule():
    results, reasons = run_cases.run_everything(progress=lambda text: None)
    assert [case["title"] for case, _, ok in results if not ok] == []
    assert len(results) == 13
    assert run_cases.schedule_grid() == run_cases.EXPECTED_SCHEDULE
    assert "Lata Desai: stays on the list, no free place in 2-4." in reasons
    assert postgres.human_queue()[0]["id"] == 7  # the burning smell is first
    assert len(mongo.human_cases()) == 7
    dispatch = {row["visit"]: row["dispatch"] for row in postgres.schedule_query()}
    assert dispatch["V8"] == dispatch["V6"] == "send"
    assert dispatch["V7"] == dispatch["V2"] == "do not send yet"


# ---------- keys ----------

def test_wrong_key_then_confirm():
    state = call(1, "7", "1")
    assert "I received a 7" in said(state)
    assert state["asking"] == "problem"
    assert [r["outcome"] for r in postgres.responses(1)] == ["wrong_key", "confirm"]


def test_no_answer_is_saved_twice():
    state = start_call(4)
    state = send(send(state, "no_answer"), "no_answer")
    assert [r["outcome"] for r in postgres.responses(4)] == ["no_answer", "no_answer"]
    assert state["handoff"]["needed"]


def test_words_at_the_menu():
    assert call(1, "Yes, I will be there")["slot"] == "9-11"
    state = call(2, "blah", "blah", "blah")
    assert state["outcome"] == "unconfirmed" and state["wrong_keys"] == 3


def test_hang_up_keeps_the_place():
    state = send(call(1, "1", "The washing machine does not spin"), "hang_up")
    visit = postgres.get_visit(1)
    assert state["outcome"] == "unconfirmed"
    assert visit["slot"] == "9-11" and visit["problem"] == "does not spin" and visit["needs_human"]


def test_a_finished_visit_cannot_be_called_again():
    call(3, "2")
    with pytest.raises(ValueError):
        start_call(3)


# ---------- times ----------

def test_any_time_when_rescheduling_takes_the_first_free_slot():
    assert call(1, "3", "Any time is fine")["slot"] == "11-1"


def test_two_refused_offers_go_to_a_human():
    state = call(1, "3", "Can you come between 2 and 4?", "No", "No", "No")
    assert state["outcome"] == "unconfirmed" and postgres.get_visit(1)["slot"] == "9-11"


def test_not_home_with_no_clear_answer_frees_the_place():
    state = call(5, "1", "Actually, I will not be home", "blah")
    assert state["outcome"] == "needs_new_date" and postgres.get_visit(5)["slot"] is None


# ---------- several things in one reply ----------

def test_cancel_and_do_not_call_both_happen():
    state = call(10, "1", "Cancel it and don't call me again")
    visit = postgres.get_visit(10)
    assert visit["status"] == "cancelled" and visit["do_not_call"] and visit["slot"] is None
    assert "stays booked" not in said(state)


def test_question_is_answered_before_cancelling():
    state = call(1, "1", "Cancel it. Is there a fee?")
    assert "FAQ answer" in said(state) and state["outcome"] == "cancelled"


# ---------- do not call ----------

def test_do_not_call_blocks_the_next_call():
    with postgres.transaction() as conn:
        postgres.set_do_not_call(conn, 1)
    state = start_call(1)
    assert state["outcome"] == "blocked" and said(state) == ""
    assert "Do not phone" in postgres.get_visit(1)["human_reason"]


# ---------- word check ----------

@pytest.mark.parametrize("text, expected", [
    ("There is a gas leak in the kitchen", ("gas_leak", False)),
    ("I can smell gas", ("gas_leak", False)),
    ("गैस की बदबू आ रही है", ("gas_leak", False)),
    ("gas ki smell aa rahi hai", ("gas_leak", False)),
    ("Reports a burning smell", ("electrical", False)),
    ("fridge se jalne ki badbu aa rahi hai", ("electrical", False)),
    ("मशीन से जलने की बदबू आ रही है", ("electrical", False)),
    ("smoke is coming from it", ("electrical", False)),
    ("AC needs gas refill", (None, False)),
    ("AC me gas bharwani hai", (None, False)),
    ("The chimney doesn't clear smoke", (None, False)),
    ("there is no burning smell", (None, False)),
    ("Do not call me again", (None, True)),
    ("don’t call me", (None, True)),
    ("Please stop calling me!", (None, True)),
    ("मुझे कॉल मत करना", (None, True)),
    ("dobara call mat karna", (None, True)),
    ("don't call before 5", (None, False)),
    ("don't call off the visit", (None, False)),
])
def test_word_check(text, expected):
    assert detail.check_phrases(text) == expected


# ---------- failures ----------

def ai_down(*_):
    raise TimeoutError("no reply")


def test_ai_down_goes_to_a_human(monkeypatch):
    monkeypatch.setattr(detail, "extract", ai_down)
    state = call(1, "1", "The washing machine does not spin")
    assert state["outcome"] == "unconfirmed" and state["handoff"]["reason"] == "The AI service was unavailable."


def test_danger_is_caught_while_the_ai_is_down(monkeypatch):
    monkeypatch.setattr(detail, "extract", ai_down)
    assert call(7, "1", "burning smell")["handoff"]["urgency"] == "urgent"


def test_faq_down_carries_on(monkeypatch):
    monkeypatch.setattr(faq, "look_up", ai_down)
    state = call(6, "1", "How much will the repair cost?")
    assert state["flags"] and state["asking"] == "problem" and not state["outcome"]


def test_mongodb_down_keeps_the_booking(monkeypatch):
    monkeypatch.setattr(mongo, "save_call", ai_down)
    state = call(3, "2")
    assert state["outcome"] == "cancelled" and "not logged" in state["errors"][0]


# ---------- bookings ----------

def test_postgres_rejects_a_double_booking():
    with pytest.raises(UniqueViolation):
        with postgres.transaction() as conn:
            postgres.move_visit(conn, 1, {"technician_id": 1, "slot": "11-1"})
    assert postgres.get_visit(1)["slot"] == "9-11"


def test_two_customers_want_the_last_place():
    with ThreadPoolExecutor() as pool:  # 4-6 has one free place
        places = list(pool.map(lambda visit: book_place(visit, "4-6"), [1, 5]))
    assert places.count(None) == 1


def test_waiting_list_decline_passes_the_place_on():
    call(3, "2")  # frees 2-4
    assert "Farhan Ali: offered 2-4" in " ".join(fill_free_places())
    offered = [v for v in postgres.all_visits() if v["status"] == "to_be_confirmed"]
    state = call(offered[0]["id"], "2")
    assert "Lata Desai: offered 2-4" in " ".join(state["decisions"])
    assert [w["status"] for w in postgres.waiting_list()] == ["waiting", "declined", "offered", "waiting"]


# ---------- fine-tuning samples ----------

def test_jsonl_samples_match_the_format():
    lines = (config.ROOT / "data/finetune.jsonl").read_text(encoding="utf-8").splitlines()
    replies = [detail.Reply.model_validate(json.loads(json.loads(line)["messages"][-1]["content"])) for line in lines]
    assert len(replies) == 10
    assert [reply.language for reply in replies].count("hi") == 5
