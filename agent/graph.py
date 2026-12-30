"""The LangGraph graph: shared state, nodes and routing. Also starts calls and passes in replies."""
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from agent import mongo, postgres
from agent.calling import calling
from agent.decision import decision, fill
from agent.detail import detail
from agent.faq import faq
from agent.messages import last_agent_line, say

CALLABLE = ("booked", "to_be_confirmed")


class State(TypedDict, total=False):
    mode: str               # "call" or "fill"
    call_id: str
    visit: dict             # the visit and its customer, from Postgres
    lang: str               # "en" or "hi"
    transcript: list        # {"role", "text"}
    event: dict | None      # what the customer just did: {"type": "text" | "no_answer" | "hang_up", "text"}
    stage: str              # "menu", "menu_words" or "detail"
    attempt: int            # responses saved in Postgres so far
    wrong_keys: int
    no_answers: int
    not_understood: bool    # words typed at the menu made no sense
    replies: int            # free-text replies so far
    # what we know
    problem: str | None
    landmark: str | None
    slot: str | None        # the agreed slot
    rescheduling: bool      # they want a different time
    withdrawn: bool         # they said they will not be home
    moved: bool
    do_not_call: bool
    # the question being asked
    asking: str             # "menu", "problem", "landmark", "slot", "new_slot", "offer", "clarify" or "options"
    offered: list           # slots just offered
    candidates: list        # slots a vague reply could mean
    next: str | None        # a special question to ask next
    unclear: dict           # how often each question got no clear answer
    refused_offers: int
    question: str | None    # a question from the customer, for the FAQ
    # results
    request: dict | None    # what the Decision agent should do
    flags: list             # things for a human that do not stop the call
    extracted: list         # the JSON from each reply
    decisions: list         # one-line reasons
    errors: list
    closing: str | None     # last message before a handoff
    handoff: dict           # {"needed", "reason", "urgency"}
    outcome: str | None     # set when the call is over


def new_state(call_id, visit):
    return State(
        mode="call", call_id=call_id, visit=visit, lang=visit["language"], transcript=[], event=None,
        stage="menu", attempt=0, wrong_keys=0, no_answers=0, not_understood=False, replies=0,
        problem=visit["problem"], landmark=visit["landmark"], slot=None, rescheduling=False, withdrawn=False,
        moved=False, do_not_call=False, asking="menu", offered=[], candidates=[], next=None, unclear={},
        refused_offers=0, question=None, request=None, flags=[], extracted=[], decisions=[], errors=[],
        closing=None, handoff={"needed": False, "reason": None, "urgency": None}, outcome=None)


# ---------- two small nodes ----------

def listen(state):
    """Pauses the graph until the customer replies. LangGraph re-runs a paused node from its
    beginning, so the pause is alone here and nothing is ever saved or said twice."""
    return {"event": interrupt(last_agent_line(state))}


def human_handoff(state):
    """Tells the customer what happens next. The case is already in the human queue in Postgres."""
    state = dict(state, transcript=list(state["transcript"]))
    if state["closing"]:
        say(state, state["closing"])
    state["transcript"].append(
        {"role": "system", "text": f"Passed to a human ({state['handoff']['urgency']}): {state['handoff']['reason']}"})
    return state


# ---------- routing ----------

def after_start(state):
    return "fill" if state["mode"] == "fill" else "calling"


def after_calling(state):
    if state["request"]:
        return "decision"
    return "listen" if state["stage"] == "menu" else "detail"


def after_listen(state):
    return "calling" if state["stage"] == "menu" else "detail"


def after_detail(state):
    if state["not_understood"]:
        return "calling"
    if state["question"]:
        return "faq"
    return "decision" if state["request"] else "listen"


def after_faq(state):
    return "decision" if state["request"] else "detail"


def after_decision(state):
    if state["handoff"]["needed"]:
        return "human_handoff"
    return END if state["outcome"] else "detail"


def build_graph():
    builder = StateGraph(State)
    for name, node in [("calling", calling), ("listen", listen), ("detail", detail), ("faq", faq),
                       ("decision", decision), ("human_handoff", human_handoff), ("fill", fill)]:
        builder.add_node(name, node)
    builder.add_conditional_edges(START, after_start, ["calling", "fill"])
    builder.add_conditional_edges("calling", after_calling, ["listen", "detail", "decision"])
    builder.add_conditional_edges("listen", after_listen, ["calling", "detail"])
    builder.add_conditional_edges("detail", after_detail, ["calling", "faq", "decision", "listen"])
    builder.add_conditional_edges("faq", after_faq, ["decision", "detail"])
    builder.add_conditional_edges("decision", after_decision, ["human_handoff", "detail", END])
    builder.add_edge("human_handoff", END)
    builder.add_edge("fill", END)
    return builder.compile(checkpointer=InMemorySaver())


graph = build_graph()


# ---------- used by the page, the case runner and the tests ----------

def run(payload, call_id):
    """Runs the graph until it pauses or ends. thread_id keeps each call separate,
    and session_id groups the turns of one call together in LangSmith."""
    config = {"configurable": {"thread_id": call_id}, "metadata": {"session_id": call_id}, "run_name": "call turn"}
    graph.invoke(payload, config)
    return graph.get_state(config).values


def start_call(visit_id):
    visit = postgres.get_visit(visit_id)
    if visit["status"] not in CALLABLE:
        raise ValueError(f"V{visit_id} is {visit['status']}, so there is nothing to call about.")
    call_id = f"V{visit_id}-{uuid.uuid4().hex[:8]}"
    return save(run(new_state(call_id, visit), call_id))


def send(state, kind, text=""):
    """The customer did something. kind is "text" (words or a key), "no_answer" or "hang_up"."""
    return save(run(Command(resume={"type": kind, "text": text}), state["call_id"]))


def save(state):
    """Logs the call in MongoDB. If MongoDB is down the booking is still valid, so only warn."""
    try:
        mongo.save_call(state)
    except Exception as error:
        state["errors"].append(f"MongoDB: this call was not logged ({type(error).__name__}).")
    return state


def fill_free_places():
    return run({"mode": "fill"}, f"fill-{uuid.uuid4().hex[:8]}")["decisions"]
