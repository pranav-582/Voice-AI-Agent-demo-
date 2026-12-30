"""All MongoDB reads and writes: transcripts, extracted JSON and decision logs."""
from datetime import datetime, timezone
from functools import lru_cache

from pymongo import MongoClient

from agent import config


@lru_cache
def client():
    return MongoClient(config.setting("MONGODB_URL"), serverSelectionTimeoutMS=5000)


def db():
    return client()[config.workspace]


def save_call(state):
    """Called after every turn, so a crash keeps what was already said."""
    visit = state["visit"]
    document = {
        "visit_id": visit["id"],
        "customer": {"id": visit["customer_id"], "name": visit["name"]},
        "language": state["lang"],
        "transcript": state["transcript"],
        "extracted": state["extracted"],
        "details": {"problem": state["problem"], "landmark": state["landmark"], "slot": state["slot"]},
        "decisions": state["decisions"],
        "handoff": state["handoff"],
        "errors": state["errors"],
        "outcome": state["outcome"],
        "updated_at": datetime.now(timezone.utc),
    }
    db().calls.update_one({"_id": state["call_id"]}, {"$set": document}, upsert=True)


def save_schedule_run(reasons):
    db().schedule_runs.insert_one({"at": datetime.now(timezone.utc), "reasons": reasons})


def get_call(call_id):
    return db().calls.find_one({"_id": call_id})


def human_cases():
    return list(db().calls.find({"handoff.needed": True}))


def reset():
    db().calls.delete_many({})
    db().schedule_runs.delete_many({})
