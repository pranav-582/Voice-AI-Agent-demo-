"""RAG: answers a customer's question from data/faq.md, or says it does not know."""
from copy import deepcopy
from functools import lru_cache

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from pydantic import BaseModel

from agent import config, llm
from agent.messages import add_line, say
from agent.prompts import FAQ_PROMPT


class FaqAnswer(BaseModel):
    found: bool
    answer: str
    entries: list[str]
    about_price: bool


def load_entries():
    """Each '## name' section of the file becomes one document."""
    text = (config.ROOT / "data/faq.md").read_text(encoding="utf-8")
    documents = []
    for section in text.split("## ")[1:]:
        name, body = section.split("\n", 1)
        documents.append(Document(page_content=body.strip(), metadata={"name": name.strip()}))
    return documents


@lru_cache
def vector_store():
    """The FAQ is embedded once per app start, not once per question."""
    store = InMemoryVectorStore(llm.embedding_model())
    store.add_documents(load_entries())
    return store


def look_up(question, lang):
    closest = vector_store().similarity_search(question, k=3)
    names = {document.metadata["name"] for document in closest}
    chain = FAQ_PROMPT | llm.structured_model(FaqAnswer)
    result = chain.invoke({
        "language": "Hindi, in Devanagari script" if lang == "hi" else "English",
        "entries": "\n".join(f"[{d.metadata['name']}] {d.page_content}" for d in closest),
        "question": question})
    # An answer that names no entry, or one we did not provide, is not trusted.
    if not result.entries or not set(result.entries) <= names:
        result.found = False
    return result


def faq(state):
    """Graph node. The call always carries on afterwards."""
    state = deepcopy(state)
    question, state["question"] = state["question"], None
    try:
        result = look_up(question, state["lang"])
    except Exception as error:  # the AI service is down: treat the question as unanswered
        state["errors"].append(f"FAQ: {type(error).__name__}: {error}")
        result = FaqAnswer(found=False, answer="", entries=[], about_price=False)

    if result.found and result.answer:
        add_line(state, "agent", result.answer)
    else:
        say(state, "faq_unknown_price" if result.about_price else "faq_unknown")
        state["flags"].append("Asked for the repair cost, which we do not know." if result.about_price
                              else f'Asked "{question}", which is not in the FAQ.')
    return state
