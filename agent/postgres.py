"""All PostgreSQL reads and writes. Postgres has the final say on every booking."""
from contextlib import contextmanager

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from agent import config


@contextmanager
def transaction():
    """One short connection and one transaction: everything inside is saved, or nothing is."""
    # prepare_threshold=None keeps this working through Neon's connection pooler.
    with psycopg.connect(config.setting("POSTGRES_URL"), row_factory=dict_row,
                         connect_timeout=10, prepare_threshold=None) as conn:
        conn.execute("SELECT set_config('search_path', %s, true)", (config.workspace,))
        yield conn


def reset():
    """Erase everything in the workspace and load the mock data for tomorrow."""
    schema = (config.ROOT / "data/schema.sql").read_text(encoding="utf-8")
    seed = (config.ROOT / "data/seed.sql").read_text(encoding="utf-8")
    day = config.tomorrow().isoformat()
    with transaction() as conn:
        conn.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(config.workspace)))
        conn.execute(schema)
        conn.execute(seed.replace("%(day)s", f"'{day}'"))


# ---------- reading ----------

VISIT = """
    SELECT v.id, v.customer_id, v.waiting_list_id, v.visit_date::text AS visit_date, v.appliance,
           v.problem, v.landmark, v.status, v.needs_human, v.human_reason, v.urgency,
           c.name, c.phone, c.address, c.language, c.do_not_call,
           s.slot, s.technician_id, t.name AS technician
    FROM visits v
    JOIN customers c ON c.id = v.customer_id
    LEFT JOIN schedule s ON s.visit_id = v.id
    LEFT JOIN technicians t ON t.id = s.technician_id
"""


def get_visit(visit_id):
    with transaction() as conn:
        return conn.execute(VISIT + "WHERE v.id = %s", (visit_id,)).fetchone()


def all_visits():
    with transaction() as conn:
        return conn.execute(VISIT + "ORDER BY v.id").fetchall()


def human_queue():
    with transaction() as conn:
        return conn.execute(
            VISIT + "WHERE v.needs_human ORDER BY (v.urgency = 'urgent') DESC, v.flagged_at").fetchall()


def waiting_list():
    with transaction() as conn:
        return conn.execute(
            "SELECT w.*, c.name, c.do_not_call FROM waiting_list w "
            "JOIN customers c ON c.id = w.customer_id ORDER BY w.added_at").fetchall()


def technicians():
    with transaction() as conn:
        return conn.execute("SELECT id, name FROM technicians ORDER BY id").fetchall()


def responses(visit_id):
    with transaction() as conn:
        return conn.execute(
            "SELECT * FROM call_responses WHERE visit_id = %s ORDER BY id", (visit_id,)).fetchall()


def schedule_query():
    """The demo query from docs/queries.md: the day's schedule by technician."""
    text = (config.ROOT / "docs/queries.md").read_text(encoding="utf-8")
    query = text.split("```sql")[1].split("```")[0]
    with transaction() as conn:
        return conn.execute(query).fetchall()


# ---------- writing (these take the open transaction, so several can succeed or fail together) ----------

def save_response(call_id, visit_id, attempt, key, outcome):
    with transaction() as conn:
        conn.execute(
            "INSERT INTO call_responses (call_id, visit_id, attempt, key_pressed, outcome) "
            "VALUES (%s, %s, %s, %s, %s)", (call_id, visit_id, attempt, key, outcome))


def free_places(conn):
    """Every empty technician and slot on the scheduled day.
    The technician with the fewest visits comes first, and a tie goes to the lowest number."""
    return conn.execute(
        """
        SELECT t.id AS technician_id, x.slot, d.day,
               (SELECT count(*) FROM schedule s WHERE s.technician_id = t.id AND s.visit_date = d.day) AS load
        FROM technicians t
        CROSS JOIN unnest(%s::text[]) WITH ORDINALITY AS x (slot, position)
        CROSS JOIN (SELECT max(visit_date) AS day FROM visits) d
        WHERE NOT EXISTS (SELECT 1 FROM schedule s WHERE s.technician_id = t.id
                          AND s.visit_date = d.day AND s.slot = x.slot)
        ORDER BY x.position, load, t.id
        """, (config.SLOTS,)).fetchall()


def free_slots():
    with transaction() as conn:
        free = {place["slot"] for place in free_places(conn)}
    return [slot for slot in config.SLOTS if slot in free]


def move_visit(conn, visit_id, place):
    """One UPDATE. If the place was just taken, Postgres rejects it and the old place is kept."""
    conn.execute("UPDATE schedule SET technician_id = %s, slot = %s WHERE visit_id = %s",
                 (place["technician_id"], place["slot"], visit_id))


def free_visit_place(conn, visit_id):
    conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))


def update_visit(conn, visit_id, **columns):
    names = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(name)) for name in columns)
    conn.execute(sql.SQL("UPDATE visits SET {} WHERE id = %s").format(names), (*columns.values(), visit_id))


def flag_human(conn, visit_id, reason, urgency):
    conn.execute("UPDATE visits SET needs_human = TRUE, human_reason = %s, urgency = %s, flagged_at = now() "
                 "WHERE id = %s", (reason, urgency, visit_id))


def set_do_not_call(conn, customer_id):
    conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def set_waiting_status(conn, waiting_list_id, status):
    conn.execute("UPDATE waiting_list SET status = %s WHERE id = %s", (status, waiting_list_id))


def add_visit_from_waiting_list(conn, entry, place):
    visit_id = conn.execute(
        "INSERT INTO visits (customer_id, waiting_list_id, visit_date, appliance, status) "
        "VALUES (%s, %s, %s, %s, 'to_be_confirmed') RETURNING id",
        (entry["customer_id"], entry["id"], place["day"], entry["appliance"])).fetchone()["id"]
    conn.execute("INSERT INTO schedule (visit_id, technician_id, visit_date, slot) VALUES (%s, %s, %s, %s)",
                 (visit_id, place["technician_id"], place["day"], place["slot"]))
    set_waiting_status(conn, entry["id"], "offered")
    return visit_id


def close_case(visit_id, result):
    """A person has dealt with the case. result: 'send', 'release' or 'close'."""
    with transaction() as conn:
        update_visit(conn, visit_id, needs_human=False)
        if result == "send":
            update_visit(conn, visit_id, status="confirmed", urgency="normal")
        elif result == "release":
            free_visit_place(conn, visit_id)
            update_visit(conn, visit_id, status="cancelled")
