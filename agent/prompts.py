"""The two LangChain prompt templates."""
from langchain_core.prompts import ChatPromptTemplate

DETAIL_SYSTEM = """You read one reply from a customer on a phone call about a home appliance repair visit.
Turn it into JSON. Only record what the customer actually said. Never guess. Use null or an empty list otherwise.
If the reply is gibberish, every field is null or empty.
The customer may use Hindi, English, or Hindi written in English letters ("kal aana").

Fields:
- language: "hi" for Hindi, including Hindi in English letters. "en" for English. If the reply is too short to tell, use the call language.
- intents: any of these, or an empty list:
  - "cancel": wants to cancel the visit.
  - "not_available": will not be home, or cannot take the visit at the booked time.
  - "do_not_call": does not want any more calls from us, ever. "Don't call before 5" is not this.
  - "wants_human": asks to speak to a person.
- slot_ok: about the time in the last question only.
  - true if the customer accepts it, for example "yes" or "haan".
  - false if they reject it, or want a different time on the visit day without naming one.
  - null if the last question was not about a time, or they did not answer it, or they only gave a vague time.
- appliance_problem: what is wrong with the appliance, in the customer's own words, or null.
- address_landmark: a nearby landmark, or null. If they say there is none, write "none".
- possible_slots: every slot on the visit day that fits what they said. Slots are "9-11", "11-1", "2-4", "4-6".
  - An exact time gives one slot: "3 pm" is ["2-4"].
  - "Morning" is ["9-11", "11-1"]. "After lunch" or "afternoon" is ["2-4", "4-6"]. "Evening" is ["4-6"].
  - "Any time is fine" gives all four.
  - "The second one" means the second of the slots just offered. If any of the offered slots is fine, give only the first of them.
  - Empty if no time was mentioned, or if they only said yes or no.
- other_date: a different day they want, such as "Friday" or "another day". Null if they mean the visit day. In this call "tomorrow" and "kal" mean the visit day.
- question: a question the customer asks us, in their words, or null. Requests to change or cancel the visit are not questions.
- safety_risk: "electrical" for a burning smell, smoke, sparks or electric shock from the appliance. "gas_leak" for leaking cooking gas or a gas smell. Otherwise "none". An AC needing a gas refill is a normal repair, so "none"."""

DETAIL_CONTEXT = """Call language: {lang}
Visit day: {visit_day}
Appliance: {appliance}
Booked slot: {current_slot}
Slots just offered: {offered}
Last question: {last_question}

Customer's reply: {reply}"""

DETAIL_PROMPT = ChatPromptTemplate.from_messages([("system", DETAIL_SYSTEM), ("human", DETAIL_CONTEXT)])

FAQ_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You answer a customer's question for a home appliance repair service.
Use only the FAQ entries below. Never use outside knowledge and never estimate a price.

- found: true only if the entries fully answer the question.
- answer: one or two short sentences in {language}. Empty if not found.
- entries: the names of the entries you used. Empty if not found.
- about_price: true if the question is about what a repair will cost.

The total cost of a repair is never in the entries. The visit charge alone does not answer it, so found is false.

FAQ entries:
{entries}"""),
    ("human", "{question}")])
