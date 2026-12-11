"""Starter pytest suite for Class 5 Mini Ticket Tracker.

Uses pytest's built-in `tmp_path` fixture so every test runs against its own
brand-new temporary SQLite file and never touches your real `tickets.db`.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add the `08_class5_starter_repo/` folder to `sys.path` so `from app.main import create_app` works.
STARTER_ROOT = Path(__file__).resolve().parents[1]
if str(STARTER_ROOT) not in sys.path:
    sys.path.insert(0, str(STARTER_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


def test_health(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Finish Class 5 starter", "description": "Implement PATCH", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Finish Class 5 starter"
    assert created["status"] == "open"

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_update_ticket_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


def test_update_priority_keeps_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Change priority", "priority": "low"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"priority": "high"})
    assert resp.status_code == 200
    assert resp.json()["priority"] == "high"
    # Status was not sent, so it must stay unchanged.
    assert resp.json()["status"] == "open"


def test_create_ticket_invalid_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert resp.status_code == 422


@pytest.mark.parametrize("title", ["", "   "])
def test_create_ticket_blank_title(tmp_path: Path, title: str) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": title})
    assert resp.status_code == 422


def test_update_ticket_invalid_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Bad status"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "finished"})
    assert resp.status_code == 422


def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


def test_filter_tickets_by_status_and_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    first = client.post("/tickets", json={"title": "A", "priority": "high"}).json()
    client.post("/tickets", json={"title": "B", "priority": "low"})
    client.patch(f"/tickets/{first['id']}", json={"status": "done"})

    done = client.get("/tickets", params={"status": "done"}).json()
    assert [t["title"] for t in done] == ["A"]

    low = client.get("/tickets", params={"priority": "low"}).json()
    assert [t["title"] for t in low] == ["B"]


def test_delete_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Delete me"}).json()

    resp = client.delete(f"/tickets/{created['id']}")
    assert resp.status_code == 204
    assert client.get("/tickets").json() == []

    # Deleting the same ticket again should now be a 404.
    assert client.delete(f"/tickets/{created['id']}").status_code == 404


def test_data_survives_restart(tmp_path: Path) -> None:
    db_file = tmp_path / "persist.db"
    TestClient(create_app(db_path=db_file)).post("/tickets", json={"title": "Still here"})

    # A brand-new app pointing at the same file simulates restarting the server.
    restarted = TestClient(create_app(db_path=db_file))
    assert [t["title"] for t in restarted.get("/tickets").json()] == ["Still here"]
