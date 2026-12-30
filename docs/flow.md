# Flow diagram

One LangGraph graph, with one thread per call. The code is in [`agent/graph.py`](../agent/graph.py).

```mermaid
flowchart TD
    START([Start]) -->|call a customer| CALL["<b>Calling agent</b><br/>1 confirm, 2 cancel, 3 reschedule"]
    START -->|all calls finished| FILL["<b>Decision agent</b><br/>fill free places from the waiting list"]

    CALL -->|"opening line, wrong key (up to 2),<br/>no answer (retry once)"| LISTEN{{"Listen<br/>interrupt: wait for the customer"}}
    CALL -->|1, 3, or words instead of a key| DETAIL["<b>Detail agent</b><br/>problem, landmark, time slot"]
    CALL -->|"2, 3rd wrong key, 2nd no answer,<br/>hang-up, customer is marked do not call"| DECIDE["<b>Decision agent</b><br/>confirm, move, free or hand off"]

    LISTEN -->|at the menu| CALL
    LISTEN -->|giving details| DETAIL

    DETAIL -->|something missing or vague| LISTEN
    DETAIL -->|words at the menu made no sense| CALL
    DETAIL -->|customer asks a question| RAG["<b>FAQ answer</b><br/>RAG"]
    DETAIL -->|"details complete, wants to move, cancelled,<br/>danger, do not call, still unclear, hang-up, AI down"| DECIDE

    RAG -->|"answered, or not known<br/>and flagged for a human"| DETAIL
    RAG -->|the same reply also cancelled| DECIDE

    DECIDE -->|moved, or slot is full: offer others| DETAIL
    DECIDE -->|needs a human| HUMAN["<b>Human handoff</b><br/>reason and urgency"]
    DECIDE -->|done| END([End])
    HUMAN --> END
    FILL --> END
```

**Why "Listen" is a separate node.** When LangGraph resumes a paused graph, it runs the paused node again from
its beginning. The pause is alone in its own small node, so nothing is ever saved or said twice.

**What is saved, and when**

| Moment | Saved in |
|---|---|
| Every key, wrong key, no answer and hang-up | Postgres `call_responses`, straight away |
| Every booking change and handoff | Postgres, by the Decision agent, in one transaction |
| Transcript, extracted JSON, decisions | MongoDB `calls`, after every turn |
