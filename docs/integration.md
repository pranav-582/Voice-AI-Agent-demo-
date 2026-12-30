# Integration with an existing booking platform

Design only, no code. After integration **the booking platform owns the bookings**. Our Postgres keeps a working copy,
and every change is a request to the platform.

```mermaid
flowchart LR
    subgraph P[Booking platform]
        PAPI[REST API]
        PHOOK[Webhooks]
    end
    subgraph V[Voice AI agent]
        IN[Webhook receiver<br/>checks signature and event ID]
        AGENT[LangGraph agents]
        PG[(Postgres<br/>working copy + outbox)]
        MG[(MongoDB<br/>transcripts)]
        WORKER[Outbox worker<br/>retries with growing delays]
        CHECK[Nightly check]
    end
    TEL[Telephony<br/>Twilio or Exotel]
    HUMAN[Support team's tool]

    PHOOK -->|booking created, changed, cancelled| IN
    TEL -->|answered, key pressed, speech, no answer| IN
    IN --> PG
    IN --> AGENT
    AGENT <--> PG
    AGENT --> MG
    AGENT -->|start call, speak| TEL
    PG --> WORKER
    WORKER -->|update booking| PAPI
    WORKER -->|human needed, run finished| HUMAN
    CHECK <-->|compare tomorrow's bookings| PAPI
    CHECK --> PG
```

## APIs

| We call (platform) | We offer |
|---|---|
| `GET /bookings?date=` tomorrow's bookings | `POST /calling-runs` start calling for a date |
| `GET /technicians`, `GET /waiting-list` | `GET /calls/{id}` result of a call |
| `GET /slots?date=&free=true` checked again just before offering | `POST /human-cases/{id}/close` |
| `PATCH /bookings/{id}` confirm, move or cancel | |
| `PUT /customers/{id}/do-not-call` | |

```http
PATCH /bookings/BK-1042
Idempotency-Key: V1-3fa9c1d2-move
{ "expected_version": 7, "status": "confirmed", "technician_id": "T2", "date": "2026-12-30", "slot": "4-6" }

200 -> { "id": "BK-1042", "version": 8 }     409 -> { "error": "slot_taken" } or { "error": "version_changed" }
```

## Webhooks

| In | Out |
|---|---|
| `booking.created`, `booking.changed`, `booking.cancelled` | `human.needed` with reason and urgency |
| Telephony: `call.answered`, `key.pressed`, `speech.received`, `call.no_answer` | `calling_run.finished` with totals |

Booking changes go out only through the API, never also as a webhook, so they cannot be applied twice.

```http
POST /webhooks/bookings
X-Signature: sha256=<HMAC of the body with a shared secret>
{ "event_id": "evt_81f2", "type": "booking.cancelled", "booking_id": "BK-1042", "version": 9 }
```

## Database tables added

| Table | Purpose |
|---|---|
| `booking_links` | our visit ID, the platform's booking ID and the last version we saw |
| `outbox` | changes not yet accepted by the platform, saved in the same transaction as our own change |
| `webhook_events` | IDs already handled, so a repeated event is ignored |
| `failed_events` | events that failed every retry, for a person to look at |
| `calling_runs` | one row per evening: date, started, finished, totals |

## When things fail

| Failure | What happens |
|---|---|
| Platform is down or slow | The change waits in `outbox`. Retry after 1, 5, 30 minutes, then `failed_events`. The customer hears "our team will confirm", never "confirmed" |
| Slot was taken during the call (`409 slot_taken`) | Load the free slots again and offer another |
| Booking changed during the call (`409 version_changed`) | Load it again. If it was cancelled, end politely. Otherwise hand off |
| The same webhook arrives twice | `event_id` is already in `webhook_events`, so it is ignored |
| Webhooks arrive out of order | An event with an older `version` than ours is ignored |
| A webhook is lost | The nightly check compares both systems before the calls begin |
| Fake webhook | Wrong signature, rejected with 401 |
| Call drops | The place is held as unconfirmed and a human follows up |
| AI is down | Danger and do-not-call phrases still work. Everything else goes to a human |

**Order of building it:** read-only first (bookings in, our results shown to staff), then confirmations, then moves and
cancellations once the results are trusted.
