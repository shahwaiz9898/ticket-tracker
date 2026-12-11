"""Streamlit UI for the Mini Ticket Tracker starter repo."""

from datetime import datetime
import os

from dotenv import load_dotenv
import httpx  # HTTP client library used to call FastAPI endpoints
import streamlit as st

# Load `.env` variables (like API_URL) before calling `os.getenv(...)`.
load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# Same allowed values as `Priority` / `Status` in app/schemas.py.
PRIORITIES = ["low", "medium", "high"]
STATUSES = ["open", "in_progress", "done"]

# Badge colors shown next to each ticket.
PRIORITY_COLORS = {"low": "green", "medium": "orange", "high": "red"}
STATUS_COLORS = {"open": "blue", "in_progress": "violet", "done": "gray"}


def badge(text: str, color: str) -> str:
    """Return Streamlit markdown for a colored badge, e.g. `:red-badge[high]`."""
    return f":{color}-badge[{text}]"

st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

# 1. Form to create a new ticket via POST /tickets
# `clear_on_submit=True` empties the fields after submit, so pressing the button twice
# doesn't create the same ticket again.
with st.form("create_ticket", clear_on_submit=True):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Add PATCH endpoint for ticket status")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", options=PRIORITIES, index=1)
    submitted = st.form_submit_button("Create Ticket")

    # Check the title here too, so the user gets a friendly message instead of a raw 422 error.
    if submitted and not title.strip():
        st.warning("Please enter a title.")
    elif submitted:
        try:
            resp = httpx.post(
                f"{API_URL}/tickets",
                json={"title": title, "description": description, "priority": priority},
                timeout=5.0,  # 5 seconds timeout
            )
            if resp.status_code == 201:
                st.success("Ticket created.")
            else:
                st.error(f"Error ({resp.status_code}): {resp.text}")
        except httpx.HTTPError as exc:
            st.error(f"API request failed: {exc}")

def format_timestamp(iso_text: str) -> str:
    """Turn an ISO timestamp like `2026-12-12T09:30:00+00:00` into `2026-12-12 09:30 UTC`."""
    try:
        return datetime.fromisoformat(iso_text).strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return iso_text


# 2. Fetch and display tickets via GET /tickets (with optional filters)
st.subheader("All Tickets")
filter_col1, filter_col2 = st.columns(2)
status_filter = filter_col1.selectbox("Filter by status", options=["all", *STATUSES])
priority_filter = filter_col2.selectbox("Filter by priority", options=["all", *PRIORITIES])

# Only send a filter to the API when the user picked something other than "all".
params = {}
if status_filter != "all":
    params["status"] = status_filter
if priority_filter != "all":
    params["priority"] = priority_filter

try:
    list_resp = httpx.get(f"{API_URL}/tickets", params=params, timeout=5.0)  # 5 seconds timeout
    list_resp.raise_for_status()
    tickets = list_resp.json()
except httpx.HTTPError as exc:
    st.warning(f"Could not load tickets from {API_URL}: {exc}")
    tickets = []

if not tickets:
    st.info("No tickets yet.")
else:
    for ticket in tickets:
        priority_badge = badge(ticket["priority"], PRIORITY_COLORS[ticket["priority"]])
        status_badge = badge(ticket["status"], STATUS_COLORS[ticket["status"]])
        st.markdown(f"**#{ticket['id']} {ticket['title']}** &nbsp; {priority_badge} {status_badge}")
        st.caption(f"Created: {format_timestamp(ticket['created_at'])}")
        if ticket["description"]:
            st.caption(ticket["description"])

        # 3. Controls to update status via PATCH /tickets/{id}, or delete via DELETE /tickets/{id}.
        # Every widget needs a unique `key`, so we include the ticket ID in it.
        status_col, update_col, delete_col = st.columns([3, 1, 1], vertical_alignment="bottom")
        new_status = status_col.selectbox(
            "Status",
            options=STATUSES,
            index=STATUSES.index(ticket["status"]),
            key=f"status_{ticket['id']}",
        )
        if update_col.button("Update", key=f"update_{ticket['id']}"):
            try:
                resp = httpx.patch(
                    f"{API_URL}/tickets/{ticket['id']}", json={"status": new_status}, timeout=5.0
                )
                if resp.status_code == 200:
                    st.rerun()  # reload the page so the new status shows immediately
                else:
                    st.error(f"Error ({resp.status_code}): {resp.text}")
            except httpx.HTTPError as exc:
                st.error(f"API request failed: {exc}")

        if delete_col.button("Delete", key=f"delete_{ticket['id']}"):
            try:
                resp = httpx.delete(f"{API_URL}/tickets/{ticket['id']}", timeout=5.0)
                if resp.status_code == 204:
                    st.rerun()
                else:
                    st.error(f"Error ({resp.status_code}): {resp.text}")
            except httpx.HTTPError as exc:
                st.error(f"API request failed: {exc}")

        st.divider()
