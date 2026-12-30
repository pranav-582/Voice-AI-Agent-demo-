# Voice AI Agent for repair visit confirmation

A home appliance repair service has 10 visits booked for tomorrow, 3 technicians and 4 people on a waiting list.
This system "calls" each customer (as a text simulation), confirms the visit, collects the details, updates the
schedule and passes difficult cases to a human. It understands Hindi, English and Hindi typed in English letters.

**The main idea:** the LLM understands language, and plain Python makes the decisions. The same facts always give the
same schedule, and the LLM can never invent a time slot.

| Submission item | Where |
|---|---|
| Demo video (3 minutes) | [Watch on YouTube](https://youtu.be/zS_mGRAjSqU) |
| LangSmith trace: success (V8, a full call in Hindi) | [Open trace](https://aws.smith.langchain.com/public/5b5363f3-8035-48fc-93cb-68f1d4bfe454/r/01a2c190-8f43-750d-9153-f746d3db4151?start_time=2026-12-29T11%3A30%3A06.275695Z) ([screenshot](docs/trace_success.png)) |
| LangSmith trace: failure (AI service down, passed to a human) | [Open trace](https://aws.smith.langchain.com/public/0af0cbd1-bf27-4525-852f-368ed0c3b29d/r/01a2c193-1f86-7232-a2dd-b5693263d69d?start_time=2026-12-29T11%3A32%3A54.278973Z) ([screenshot](docs/trace_failure.png)) |
| Flow diagram | [docs/flow.md](docs/flow.md) |
| Integration design | [docs/integration.md](docs/integration.md) |
| Results of the 8 test cases | [docs/results.md](docs/results.md) |
| JSONL training samples | [data/finetune.jsonl](data/finetune.jsonl) |
| Table schema and demo queries | [data/schema.sql](data/schema.sql), [docs/queries.md](docs/queries.md) |

## How it works

| Agent | File | Uses the LLM? |
|---|---|---|
| **Calling agent** speaks the opening line and handles keys 1, 2, 3, wrong keys and no answer | `agent/calling.py` | No |
| **Detail agent** turns replies into JSON and asks for what is missing: problem, landmark, time slot | `agent/detail.py` | Yes |
| **FAQ answer (RAG)** answers from `data/faq.md`, or says it does not know and flags a human | `agent/faq.py` | Yes |
| **Decision agent** changes the schedule, fills freed places, hands cases to a human, with a one-line reason each time | `agent/decision.py` | No |

- **LangGraph** (`agent/graph.py`) connects them with shared state, conditional routing, a pause while waiting for the
  customer, and a human handoff.
- **LangChain** provides the prompt templates, model calls, structured output and the in-memory vector store.
- **LangSmith** records every run.

If one reply contains several things, all are acted on, in this order: danger, do not call, cancel or not home, question,
details. Danger and do-not-call phrases are also caught by a plain word check, so they work even when the AI is down.

## Why each kind of data is in its database

| Data | Database | Reason |
|---|---|---|
| Customers, technicians, visits | PostgreSQL | They refer to each other, and foreign keys stop a visit pointing at a missing customer |
| Schedule | PostgreSQL | It needs a strict rule: one visit per technician and slot, even if two requests arrive together |
| Waiting list | PostgreSQL | Filling a place changes three tables at once, so it must be one transaction |
| Call responses | PostgreSQL | Every row has the same few columns, and they are counted and joined to visits |
| Transcripts | MongoDB | A list of any length that is always read as a whole |
| Extracted JSON | MongoDB | Nested, one item per reply, and its shape will change as the prompt improves |
| Decision logs | MongoDB | They belong with the call they explain, so one document tells the whole story |

**The same technician slot cannot be booked twice** because of `UNIQUE (technician_id, visit_date, slot)` on `schedule`.
The database enforces it, not the Python code. A test tries to break it, and another has two customers want the last
place at the same moment.

If the main Gemini model is overloaded, a second Gemini model is tried. If that fails too, the call goes to a human.
If MongoDB is down, bookings and the human queue still work, because both are in Postgres.

## Setup

You need Python 3.11 or newer and free accounts at Google AI Studio, Neon, MongoDB Atlas and LangSmith.

```powershell
git clone https://github.com/pranav-582/Voice-AI-Agent-demo-.git
cd Voice-AI-Agent-demo-
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS or Linux: cp .env.example .env
```

Fill in `.env`:

| Name | Where to find it |
|---|---|
| `GOOGLE_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) |
| `POSTGRES_URL` | Neon: your project, **Connect**, copy the connection string |
| `MONGODB_URL` | Atlas: **Connect**, **Drivers**, copy the string and put in the database user's password. Under **Network Access**, allow your current IP address |
| `LANGSMITH_API_KEY` | LangSmith: **Settings**, **API keys** |
| `LANGSMITH_ENDPOINT` | Already set for the AWS region (`aws.smith.langchain.com`). For `smith.langchain.com`, use `https://api.smith.langchain.com` |

Then:

```powershell
python -m pytest                      # free rule tests, no LLM needed
python run_cases.py                   # resets the data, plays all the customers, writes docs/results.md
python check_extraction.py            # optional: how well the LLM reads 22 single replies
streamlit run app.py                  # the page, to play a customer yourself
python run_cases.py --failure-demo    # one call with the AI unreachable, for the failed trace
```

`run_cases.py` takes a few minutes, because the free Gemini tier allows about 15 requests a minute. The tests and the failure demo
use their own schemas and databases, so they never touch the demo data.

## Assumptions

- All homes are in one city, and any technician can repair any appliance.
- A slot is about 90 minutes of repair and 30 minutes of travel.
- "Tomorrow" is the day after the mock data was loaded, in India time. Reset the data on the day of a demo.
- Only tomorrow is scheduled automatically. Another day goes to a human.
- A visit that is not confirmed keeps its place, but the technician is not sent until a human clears it.
- A call in progress is lost if the app restarts. Saved responses, transcripts and bookings are not.

## What I would improve next

Real phone calls. Messages already go in and out as plain text, so speech and telephony can be added around the
graph without changing the agents.
