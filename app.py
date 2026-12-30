"""The Streamlit page: make calls, see the schedule, handle the human queue, run the tests.

    streamlit run app.py
"""
from collections import Counter

import psycopg
import streamlit as st

import run_cases
from agent import config, mongo, postgres
from agent.graph import CALLABLE, fill_free_places, send, start_call

st.set_page_config(page_title="Repair visit calls", page_icon="🔧", layout="wide")

STATUS_NAMES = {"booked": "Not called yet", "to_be_confirmed": "New, to be confirmed", "confirmed": "Confirmed",
                "unconfirmed": "Held, not confirmed", "cancelled": "Cancelled", "needs_new_date": "Needs a new date"}
ROLES = {"agent": "assistant", "customer": "user"}


def reply(kind, text=""):
    with st.spinner("Listening..."):
        st.session_state.call = send(st.session_state.call, kind, text)


def call_tab(visits):
    left, right = st.columns([1, 2], gap="large")
    call = st.session_state.get("call")
    in_progress = call is not None and not call["outcome"]

    with left:
        waiting = {v["id"]: v for v in visits if v["status"] in CALLABLE}
        if waiting:
            visit_id = st.selectbox("Customer to call", list(waiting), disabled=in_progress, format_func=lambda i:
                                    f"V{i} · {waiting[i]['name']} · {waiting[i]['appliance']} · {waiting[i]['slot']}")
            if st.button("Call", type="primary", disabled=in_progress, width="stretch"):
                st.session_state.call = start_call(visit_id)
                st.rerun()
        else:
            st.success("Every customer has been called.")

        if in_progress:
            at_menu = call["stage"] == "menu"
            st.caption("The customer's phone")
            for column, key in zip(st.columns(3), "123"):
                column.button(key, on_click=reply, args=("text", key), disabled=not at_menu, width="stretch")
            other = st.selectbox("Other key", list("4567890*#"), index=3, disabled=not at_menu)
            st.button(f"Press {other}", on_click=reply, args=("text", other), disabled=not at_menu, width="stretch")
            st.button("No answer", on_click=reply, args=("no_answer",), width="stretch",
                      disabled=not at_menu or any(line["role"] == "customer" for line in call["transcript"]))
            st.button("Hang up", on_click=reply, args=("hang_up",), width="stretch")

    with right:
        if call is None:
            st.info("Choose a customer and press Call. You play the customer.")
            return
        st.subheader(f"V{call['visit']['id']} · {call['visit']['name']}")
        for line in call["transcript"]:
            if line["role"] == "system":
                st.caption(f"— {line['text']} —")
            else:
                st.chat_message(ROLES[line["role"]]).write(line["text"])
        if in_progress:
            text = st.chat_input("Reply as the customer, in Hindi or English")
            if text:
                reply("text", text)
                st.rerun()
        else:
            st.success(f"Call finished: {STATUS_NAMES.get(call['outcome'], call['outcome'])}")
        for reason in call["decisions"]:
            st.write(f"**Decision:** {reason}")
        for error in call["errors"]:
            st.warning(error)
        with st.expander("Extracted JSON"):
            st.json(call["extracted"])


def schedule_tab(visits):
    st.subheader(f"Schedule for {visits[0]['visit_date']}")
    placed = {(v["technician_id"], v["slot"]): v for v in visits if v["slot"]}
    rows = []
    for person in postgres.technicians():
        row = {"Technician": person["name"]}
        for slot in config.SLOTS:
            visit = placed.get((person["id"], slot))
            row[slot] = (f"V{visit['id']} {visit['name']}: {STATUS_NAMES[visit['status']]}" if visit else "Free")
        rows.append(row)
    st.dataframe(rows, hide_index=True, width="stretch")

    counts = Counter(v["status"] for v in visits)
    st.caption(" · ".join(f"{STATUS_NAMES[status]}: {number}" for status, number in counts.items()))

    st.subheader("Details for the technicians")
    st.dataframe(postgres.schedule_query(), hide_index=True, width="stretch")

    st.subheader("Waiting list")
    waiting = postgres.waiting_list()
    st.dataframe([{"Name": w["name"], "Appliance": w["appliance"], "Wants": w["preferred_slot"] or "any",
                   "Waiting since": f"{w['added_at']:%d %b}", "Status": w["status"]} for w in waiting],
                 hide_index=True, width="stretch")
    calls_left = counts["booked"]
    if st.button("Fill free places", type="primary", disabled=calls_left > 0,
                 help=f"{calls_left} customers still to call" if calls_left else None):
        st.session_state.fill_reasons = fill_free_places()
        st.rerun()
    for reason in st.session_state.get("fill_reasons", []):
        st.write(f"- {reason}")


def human_tab():
    cases = postgres.human_queue()
    if not cases:
        st.info("No cases are waiting for a person.")
    for case in cases:
        with st.container(border=True):
            urgent = "🔴 **Urgent** · " if case["urgency"] == "urgent" else ""
            st.write(f"{urgent}**V{case['id']} {case['name']}** · {case['appliance']} · {case['slot'] or 'no place'}")
            st.write(case["human_reason"])
            st.caption("Do not phone this customer" if case["do_not_call"] else case["phone"])
            options = {"close": "Close the case only"}
            if case["slot"]:
                options |= {"send": "Settled, send the technician", "release": "Cancel the visit and free the place"}
            choice = st.selectbox("Result", list(options), format_func=options.get, key=f"result{case['id']}")
            if st.button("Close", key=f"close{case['id']}"):
                postgres.close_case(case["id"], choice)
                st.rerun()


def tests_tab():
    st.write("This erases the saved calls and bookings, then loads fresh mock data.")
    sure = st.checkbox("Yes, erase the current results")
    left, right = st.columns(2)
    if left.button("Reset the mock data", disabled=not sure, width="stretch"):
        postgres.reset()
        mongo.reset()
        st.session_state.clear()
        st.rerun()
    if right.button("Reset and run all 10 customers", type="primary", disabled=not sure, width="stretch"):
        st.session_state.clear()
        with st.status("Calling all customers. This takes a few minutes.", expanded=True) as status:
            results, reasons = run_cases.run_everything(progress=st.write)
            ok = run_cases.write_results(results, reasons)
            status.update(label="Everything passed" if ok else "Something failed. See docs/results.md",
                          state="complete" if ok else "error")


def main():
    st.title("🔧 Repair visit calls")
    try:
        visits = postgres.all_visits()
    except psycopg.errors.UndefinedTable:
        st.info("The database is empty.")
        if st.button("Load the mock data", type="primary"):
            postgres.reset()
            st.rerun()
        return
    if visits[0]["visit_date"] != config.tomorrow().isoformat():
        st.warning(f"The mock data is for {visits[0]['visit_date']}, which is not tomorrow. Reset it in the Tests tab.")

    call, schedule, human, tests = st.tabs(["Call", "Schedule", "Human queue", "Tests"])
    with call:
        call_tab(visits)
    with schedule:
        schedule_tab(visits)
    with human:
        human_tab()
    with tests:
        tests_tab()


try:
    main()
except psycopg.OperationalError as error:  # never tell a customer "confirmed" if it was not saved
    st.session_state.pop("call", None)
    st.error(f"Sorry, the booking database cannot be reached, so nothing was confirmed. Please try again.\n\n{error}")
