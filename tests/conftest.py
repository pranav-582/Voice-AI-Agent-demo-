"""The tests use real Postgres in their own schema, and never call the LLM or touch the demo data."""
import os
import sys
from pathlib import Path

os.environ["LANGSMITH_TRACING"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from agent import config, detail, faq, mongo, postgres

config.workspace = "repair_test"

EMPTY = dict(language="en", intents=[], slot_ok=None, appliance_problem=None, address_landmark=None,
             possible_slots=[], other_date=None, question=None, safety_risk="none")

# What a correct LLM would return for each sentence used in the tests.
SCRIPT = {
    "Can you come between 2 and 4?": dict(possible_slots=["2-4"]),
    "Okay, 4 to 6 is fine": dict(possible_slots=["4-6"], slot_ok=True),
    "The washing machine does not spin": dict(appliance_problem="does not spin"),
    "Opposite the lake park gate": dict(address_landmark="Opposite the lake park gate"),
    "Actually, I will not be home": dict(intents=["not_available"]),
    "Another day please, maybe Friday": dict(other_date="Friday"),
    "How much will the repair cost?": dict(question="How much will the repair cost?"),
    "The fridge is not cooling": dict(appliance_problem="not cooling"),
    "Next to St Mary's church": dict(address_landmark="Next to St Mary's church"),
    "Yes, that time is fine": dict(slot_ok=True),
    "There is a burning smell coming from the microwave": dict(safety_risk="electrical"),
    "मशीन से पानी नहीं निकल रहा है": dict(language="hi", appliance_problem="पानी नहीं निकल रहा"),
    "शिव मंदिर के पास": dict(language="hi", address_landmark="शिव मंदिर के पास"),
    "हाँ, ठीक है। क्या मैं UPI से पेमेंट कर सकता हूँ?": dict(language="hi", slot_ok=True, question="क्या UPI चलेगा?"),
    "Come sometime after lunch, maybe": dict(possible_slots=["2-4", "4-6"]),
    "Not sure, sometime in the afternoon": dict(possible_slots=["2-4", "4-6"]),
    "Do not call me again": dict(intents=["do_not_call"]),
    "It does not start": dict(appliance_problem="does not start"),
    "No landmark": dict(address_landmark="none"),
    "Yes, that is fine": dict(slot_ok=True),
    "Cancel it and don't call me again": dict(intents=["cancel", "do_not_call"]),
    "Any time is fine": dict(possible_slots=["9-11", "11-1", "2-4", "4-6"]),
    "Cancel it. Is there a fee?": dict(intents=["cancel"], question="Is there a fee?"),
    "No": dict(slot_ok=False),
    "Yes, I will be there": dict(slot_ok=True),
    "blah": dict(),
}


def fake_extract(state, text):
    return detail.Reply(**{**EMPTY, **SCRIPT[text]})


def fake_look_up(question, lang):
    price = "cost" in question
    return faq.FaqAnswer(found=not price, answer="" if price else "FAQ answer", entries=["x"], about_price=price)


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    postgres.reset()
    mongo.reset()
    monkeypatch.setattr(detail, "extract", fake_extract)
    monkeypatch.setattr(faq, "look_up", fake_look_up)
