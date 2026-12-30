# Demo queries

The full table schema is in [`data/schema.sql`](../data/schema.sql).

## PostgreSQL: tomorrow's schedule by technician

In the Neon SQL editor, run `SET search_path TO repair;` first.

```sql
SELECT t.name AS technician, s.slot, 'V' || v.id AS visit, c.name AS customer, c.address,
       v.appliance, v.problem, v.landmark, v.status,
       CASE WHEN v.status = 'confirmed' AND (v.urgency IS DISTINCT FROM 'urgent' OR NOT v.needs_human)
            THEN 'send' ELSE 'do not send yet' END AS dispatch
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v      ON v.id = s.visit_id
JOIN customers c   ON c.id = v.customer_id
WHERE s.visit_date = (SELECT max(visit_date) FROM visits)
ORDER BY t.id, array_position(ARRAY['9-11', '11-1', '2-4', '4-6'], s.slot)
```

`max(visit_date)` is the day the mock data was loaded for. `CURRENT_DATE + 1` is not used because a
database server on UTC is a day behind India between midnight and 5:30 am.

## MongoDB: cases sent to a human

In the `repair` database:

```js
db.calls.find({ "handoff.needed": true })
```

## One saved MongoDB document

The burning smell call (case 6), as saved in `calls`:

```json
{
  "_id": "V7-f05eedca",
  "customer": {
    "id": 7,
    "name": "Kavita Singh"
  },
  "decisions": [
    "Burning smell, smoke, sparks or shock reported. Place kept."
  ],
  "details": {
    "problem": "There is a burning smell coming from the microwave",
    "landmark": null,
    "slot": null
  },
  "errors": [],
  "extracted": [
    {
      "language": "en",
      "intents": [],
      "slot_ok": null,
      "appliance_problem": "There is a burning smell coming from the microwave",
      "address_landmark": null,
      "possible_slots": [],
      "other_date": null,
      "question": null,
      "safety_risk": "electrical"
    }
  ],
  "handoff": {
    "needed": true,
    "reason": "Burning smell, smoke, sparks or shock reported.",
    "urgency": "urgent"
  },
  "language": "en",
  "outcome": "unconfirmed",
  "transcript": [
    {
      "role": "agent",
      "text": "Hello Kavita Singh, this is the repair service, calling about your microwave visit at 2–4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
    },
    {
      "role": "customer",
      "text": "[pressed 1]"
    },
    {
      "role": "agent",
      "text": "Thank you, noted. I just need a few details."
    },
    {
      "role": "agent",
      "text": "What is the problem with your microwave?"
    },
    {
      "role": "customer",
      "text": "There is a burning smell coming from the microwave"
    },
    {
      "role": "agent",
      "text": "Please switch it off, and unplug it only if that is safe. Our team will contact you urgently."
    },
    {
      "role": "system",
      "text": "Passed to a human (urgent): Burning smell, smoke, sparks or shock reported."
    }
  ],
  "updated_at": "2026-12-29 10:02:47.822000",
  "visit_id": 7
}
```
