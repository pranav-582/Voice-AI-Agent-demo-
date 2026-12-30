"""Checks how well the real LLM reads single replies: the 10 JSONL samples plus some tricky ones.

    python check_extraction.py
"""
import json
import sys

from agent import config, llm
from agent.detail import Reply
from agent.messages import MESSAGES
from agent.prompts import DETAIL_PROMPT

ASK_SLOT = "Your visit is tomorrow, 11 am–1 pm. Does that time still suit you?"
OFFER = "These times are free tomorrow: 11 am–1 pm or 4–6 pm. Which one suits you?"
PROBLEM = "What is the problem with your refrigerator?"
OPTIONS = MESSAGES["ask_options"]["en"]

# (last question, slots offered, reply, the fields that must match)
TRICKY = [
    (ASK_SLOT, "none", "yes", {"slot_ok": True, "possible_slots": []}),
    (ASK_SLOT, "none", "nahi, us time nahi ho payega", {"language": "hi"}),
    (OFFER, "11-1, 4-6", "doosra wala theek hai", {"language": "hi", "possible_slots": ["4-6"]}),
    (OFFER, "11-1, 4-6", "3 baje aa sakte ho?", {"possible_slots": ["2-4"]}),
    (OPTIONS, "none", "another time tomorrow", {"slot_ok": False, "other_date": None, "possible_slots": []}),
    (OPTIONS, "none", "kisi aur din", {"slot_ok": None}),
    (PROBLEM, "none", "Actually, I will not be home", {"intents": ["not_available"], "possible_slots": []}),
    (PROBLEM, "none", "How much will the repair cost?", {"appliance_problem": None, "intents": []}),
    (PROBLEM, "none", "AC needs gas refill", {"safety_risk": "none"}),
    (PROBLEM, "none", "mujhe kisi insaan se baat karni hai", {"intents": ["wants_human"]}),
    (PROBLEM, "none", "Don't call me before 5, I am at work", {"safety_risk": "none"}),
    (PROBLEM, "none", "asdf qwer", {"appliance_problem": None, "intents": [], "question": None}),
]
# Free text may be worded differently, so for these fields only "given or not given" is compared.
FREE_TEXT = ("appliance_problem", "address_landmark", "other_date", "question")


def main():
    chain = llm.structured_model(Reply)
    samples = []
    for line in (config.ROOT / "data/finetune.jsonl").read_text(encoding="utf-8").splitlines():
        system, user, answer = (message["content"] for message in json.loads(line)["messages"])
        samples.append(([("system", system), ("human", user)], json.loads(answer)))
    for question, offered, reply, expected in TRICKY:
        messages = DETAIL_PROMPT.format_messages(
            lang="en", visit_day="Wednesday 30 December 2026", appliance="refrigerator", current_slot="11-1",
            offered=offered, last_question=question, reply=reply)
        samples.append((messages, expected))

    right = 0
    # Several at once. The rate limiter in agent/llm.py still keeps them under the free limit.
    replies = chain.batch([messages for messages, _ in samples], {"max_concurrency": 4}, return_exceptions=True)
    for (messages, expected), reply in zip(samples, replies):
        if isinstance(reply, Exception):
            print("ERROR", type(reply).__name__, reply)
            continue
        got = reply.model_dump()
        wrong = {name: got[name] for name, value in expected.items()
                 if (bool(got[name]) != bool(value) if name in FREE_TEXT else got[name] != value)}
        right += not wrong
        content = messages[1][1] if isinstance(messages[1], tuple) else messages[1].content
        print("ok   " if not wrong else "WRONG", content.split("Customer's reply: ")[1], wrong or "", flush=True)
    print(f"{right} of {len(samples)} right")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
