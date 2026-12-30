"""Detail agent: turns free text into JSON, then asks for whatever is still missing."""
import re
from copy import deepcopy
from datetime import date
from typing import Literal

from pydantic import BaseModel

from agent import llm, postgres
from agent.calling import hold, request, save
from agent.config import SLOTS
from agent.messages import add_line, last_agent_line, say, slot_list, slot_name
from agent.prompts import DETAIL_PROMPT

MAX_REPLIES = 12  # a very long call goes to a human

Slot = Literal["9-11", "11-1", "2-4", "4-6"]


class Reply(BaseModel):
    """One customer reply as JSON. Every field is required, but may be null or empty."""
    language: Literal["en", "hi"]
    intents: list[Literal["cancel", "not_available", "do_not_call", "wants_human"]]
    slot_ok: bool | None
    appliance_problem: str | None
    address_landmark: str | None
    possible_slots: list[Slot]
    other_date: str | None
    question: str | None
    safety_risk: Literal["none", "electrical", "gas_leak"]


# ---------- word check: works even when the AI is down ----------

NOT_REAL = r"(?<!no )(?<!not )(?<!without )"               # "no burning smell"
NOT_REAL_HI = r"(?! (nahi|nahin|nai) (hai|aa|ho))"          # "gas leak nahi hai"
GAS_LEAK = re.compile(
    NOT_REAL + r"\b(gas (is )?leak(ing|age)?|leaking gas|gas smell|smell(s|ing)?( of| like)? gas|"
    r"gas ki (smell|badbu|badboo|boo))\b" + NOT_REAL_HI +
    r"|गैस (लीक|रिस)|गैस की (बदबू|गंध|स्मेल|बू)")
ELECTRICAL = re.compile(
    NOT_REAL + r"\b(burning smell|burnt smell|smell(s|ing)?( of| like)?( something)? (burning|burnt)|"
    r"smoke (is )?(coming|rising)|smoking|spark(s|ing)|electric(al)? shock|(on|caught) fire|"
    r"jal(ne|i) ki (smell|badbu|badboo|boo|mehak)|dhu(a|an|aan) (nikal|aa) rah[aie]|"
    r"(current|shock|karant) (lag|maar)\w*|chingari\w*|aag lag\w*)\b" + NOT_REAL_HI +
    r"|जलने की (बदबू|गंध|स्मेल|बू|महक)|धु(आं|आँ|ंआ|आ) (निकल|आ) रह|(करंट|शॉक) (लग|मार)|चिंगारी|आग लग")
# Must end the phrase, so "don't call before 5" and "don't call off the visit" do not match.
DO_NOT_CALL = re.compile(
    r"\b(do not|don't|dont|never|stop) (ever )?(call|phone|ring|contact)(ing)?"
    r"( (me|us|here|again|anymore|any more|ever|this number|back))*(?= ?($|[.,!?;]| and\b| or\b))|"
    r"\bno more calls\b|"
    r"\b(dobara|dubara|phir|aage) (se )?(mujhe )?(call|phone|fone) (mat|na)\b|"
    r"^(mujhe )?(call|phone|fone) mat (karna|karo|kariye|kijiye)\b|"
    r"(दोबारा|दुबारा|फिर|आगे) (से )?(मुझे )?(कॉल|फोन|फ़ोन) (मत|न)|^(मुझे )?(कॉल|फोन|फ़ोन) मत (कर|की)")


def check_phrases(text):
    """Returns (danger, do_not_call), where danger is 'gas_leak', 'electrical' or None."""
    text = " ".join(text.lower().replace("’", "'").split())
    danger = "gas_leak" if GAS_LEAK.search(text) else "electrical" if ELECTRICAL.search(text) else None
    return danger, bool(DO_NOT_CALL.search(text))


# ---------- LLM ----------

def prompt_values(state, text):
    """Without this context, "yes", "the second one" or "kal" cannot be understood."""
    visit = state["visit"]
    return {"lang": state["lang"],
            "visit_day": date.fromisoformat(visit["visit_date"]).strftime("%A %d %B %Y"),
            "appliance": visit["appliance"], "current_slot": visit["slot"],
            "offered": ", ".join(state["offered"]) or "none",
            "last_question": last_agent_line(state), "reply": text}


def extract(state, text):
    chain = DETAIL_PROMPT | llm.structured_model(Reply)
    reply = chain.invoke(prompt_values(state, text))
    if reply is None:
        raise ValueError("The LLM returned no JSON")
    return reply


# ---------- the agent ----------

def detail(state):
    """Graph node. Reads the reply if there is one, then asks the next question."""
    state = deepcopy(state)
    event, state["event"] = state["event"], None
    if event is not None:
        if event["type"] != "text":
            save(state, None, "hang_up")
            add_line(state, "system", "Customer hung up")
            hold(state, "Customer hung up before finishing.", closing=None)
        else:
            read_reply(state, event["text"])
    if not (state["request"] or state["question"] or state["not_understood"]):
        ask_next(state)
    return state


def read_reply(state, text):
    """Acts on everything in the reply, in this order:
    danger, do not call, cancel / not home, question, details."""
    danger, do_not_call = check_phrases(text)
    try:
        reply = extract(state, text)
    except Exception as error:  # down, too slow, over the limit, or invalid JSON
        state["errors"].append(f"LLM: {type(error).__name__}: {error}")
        reply = None
    add_line(state, "customer", text)
    state["replies"] += 1

    release = None
    if reply:
        state["extracted"].append(reply.model_dump())
        state["lang"] = reply.language
        state["problem"] = reply.appliance_problem or state["problem"]
        state["landmark"] = reply.address_landmark or state["landmark"]
        if reply.safety_risk != "none":
            danger = danger or reply.safety_risk
        do_not_call = do_not_call or "do_not_call" in reply.intents
        if "cancel" in reply.intents:
            release = "cancelled"
        elif reply.other_date or ("not_available" in reply.intents and not reply.possible_slots):
            release = "needs_new_date"

    state["do_not_call"] = do_not_call
    if danger:
        what = "Gas leak" if danger == "gas_leak" else "Burning smell, smoke, sparks or shock"
        request(state, "danger", f"{what} reported.", f"danger_{danger}", release, "urgent")
    elif do_not_call:
        request(state, "do_not_call", "Asked not to be called. Check without phoning.",
                "do_not_call_released" if release else "do_not_call", release)
    elif reply is None:
        hold(state, "The AI service was unavailable.", closing="human_ai_down")
    elif state["stage"] == "menu_words" and is_empty(reply):
        state.update(stage="menu", not_understood=True)
    else:
        state["stage"] = "detail"
        state["question"] = reply.question
        if "cancel" in reply.intents:
            request(state, "cancel", "Customer cancelled.", release="cancelled")
        elif "wants_human" in reply.intents:
            hold(state, "Asked to speak to a person.")
        elif reply.other_date:
            request(state, "new_date", f"Customer asked for another day: {reply.other_date}.",
                    "human_new_date", "needs_new_date")
        elif state["replies"] >= MAX_REPLIES:
            hold(state, "The call went on too long without agreeing the details.")
        else:
            read_time(state, reply)


def is_empty(reply):
    return not (reply.intents or reply.possible_slots or reply.appliance_problem or reply.address_landmark
                or reply.other_date or reply.question or reply.slot_ok is not None)


def read_time(state, reply):
    """Works out what the reply means for the time slot. Sets either an agreed slot,
    a request to move, or the next question."""
    own = state["visit"]["slot"]
    asking, offered = state["asking"], state["offered"]
    slots = list(dict.fromkeys(reply.possible_slots))
    if "not_available" in reply.intents:  # "Actually, I will not be home": withdraw the confirmation
        state.update(slot=None, rescheduling=True, withdrawn=True)

    if len(slots) == len(SLOTS):  # "any time is fine"
        free = [slot for slot in postgres.free_slots() if slot != own]
        slots = free[:1] if state["rescheduling"] else [own]
        if not slots:
            return state.update(asking="options", offered=[], next="nothing_free")
    if reply.slot_ok and not slots:
        if len(offered) == 1:
            slots = offered
        elif asking in ("slot", "menu") and not offered:
            slots = [own]

    if len(slots) == 1:
        agree(state, slots[0])
    elif len(slots) > 1:
        clarify(state, slots)
    elif "not_available" in reply.intents:
        state["next"] = "options"
    elif reply.slot_ok is False:
        refuse(state)
    elif asking in ("slot", "new_slot", "offer", "clarify") and not reply.question and is_unanswered(reply):
        clarify(state, SLOTS)
    elif is_empty(reply):
        no_clear_answer(state)


def is_unanswered(reply):
    return not (reply.appliance_problem or reply.address_landmark)


def agree(state, slot):
    if slot == state["visit"]["slot"]:
        state.update(slot=slot, rescheduling=False, withdrawn=False, offered=[], next=None)
    else:
        request(state, "move")
        state["request"]["slot"] = slot


def refuse(state):
    """The customer said no to a time without naming another."""
    if state["asking"] in ("offer", "clarify"):
        state["refused_offers"] += 1
        if state["refused_offers"] >= 2:
            return hold(state, "Refused every time offered, twice.")
        state["next"] = "options"
    else:
        state["next"] = "offer"
    state.update(slot=None, rescheduling=True)


def clarify(state, slots):
    """A vague time is asked about once. The second time, a human takes over."""
    state["slot"] = None
    if state["unclear"].get("slot"):
        return give_up(state, "The time was still unclear after asking again.")
    state["unclear"]["slot"] = 1
    state.update(next="clarify", candidates=slots)


def no_clear_answer(state):
    field = state["asking"]
    state["unclear"][field] = state["unclear"].get(field, 0) + 1
    if field == "landmark":
        state["landmark"] = "none"  # no landmark is accepted after one ask
    elif field == "options" or state["unclear"][field] >= 2:
        give_up(state, "No clear answer about the visit.")


def give_up(state, reason):
    if state["withdrawn"]:  # they will not be home, so the place is no use to them
        request(state, "new_date", f"Will not be home. {reason}", "human_new_date", "needs_new_date")
    else:
        hold(state, reason)


def ask_next(state):
    """Asks one question, for the first thing still missing."""
    todo, state["next"] = state["next"], None
    lang, own = state["lang"], state["visit"]["slot"]

    if todo in ("options", "nothing_free"):
        if todo == "nothing_free":
            say(state, "nothing_free")
        state.update(asking="options", offered=[])
        say(state, "ask_options")
    elif todo in ("offer", "clarify"):
        ask_slot_from_list(state, todo)
    elif state["rescheduling"] and not state["slot"]:
        state.update(asking="new_slot", offered=[])
        say(state, "ask_new_slot")
    elif not state["problem"]:
        state.update(asking="problem", offered=[])
        say(state, "ask_problem", appliance=state["visit"]["appliance"])
    elif not state["landmark"]:
        state.update(asking="landmark", offered=[])
        say(state, "ask_landmark")
    elif not state["slot"]:
        state.update(asking="slot", offered=[])
        say(state, "ask_slot", slot=slot_name(own, lang))
    else:
        request(state, "confirm")


def ask_slot_from_list(state, kind):
    """Only offers times that are free now, plus the customer's own if they have not given it up."""
    own = state["visit"]["slot"]
    can_offer = postgres.free_slots()
    if state["rescheduling"]:
        can_offer = [slot for slot in can_offer if slot != own]
    else:
        can_offer = [slot for slot in SLOTS if slot in can_offer or slot == own]
    if kind == "clarify":
        can_offer = [slot for slot in can_offer if slot in state["candidates"]] or can_offer
    if not can_offer:
        state["next"] = "nothing_free"
        return ask_next(state)
    state.update(asking=kind, offered=can_offer)
    say(state, f"{kind}_one" if len(can_offer) == 1 else kind, slots=slot_list(can_offer, state["lang"]))
