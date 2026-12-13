"""Behavior first: core booking rules required by the assessment."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base, engine
from app.database import SessionLocal
from app.models import User


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


def user(client, email="admin@example.com", password="password123", role="admin"):
    response = client.post("/api/auth/register", json={"name": "Test User", "email": email, "password": password, "role": role})
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["role"] == "user"
    if role == "admin":
        with SessionLocal() as db:
            db.query(User).filter(User.email == email).update({"role": "admin"})
            db.commit()
    return {"Authorization": f"Bearer {data['access_token']}"}


def event(client, headers, **overrides):
    payload = {"code": "EVT-001", "name": "Midnight Jazz", "venue": "Blue Note", "category": "concert", "starts_at": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(), "price": 45.5, "seats_available": 5, "description": "An intimate night of jazz."}
    payload.update(overrides)
    result = client.post("/api/events", json=payload, headers=headers)
    assert result.status_code == 201, result.text
    return result.json()


def test_registration_login_and_admin_event_creation(client):
    headers = user(client)
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": "password123"}).status_code == 200
    created = event(client, headers)
    assert created["code"] == "EVT-001"
    member = user(client, "member@example.com", role="user")
    forbidden = client.post("/api/events", json={"code": "NOPE", "name": "Not allowed", "venue": "Hall", "category": "other", "starts_at": "2030-01-01T00:00:00Z", "price": 1, "seats_available": 2}, headers=member)
    assert forbidden.status_code == 403
    assert client.post("/api/events", json={"code": "X", "name": "X", "venue": "X", "category": "other", "starts_at": "2030-01-01T00:00:00Z", "price": 1, "seats_available": 1}, headers={}).status_code == 401


def test_unique_event_code_and_invalid_ticket_counts_do_not_change_inventory(client):
    headers = user(client)
    event(client, headers)
    duplicate = client.post("/api/events", json={"code": "EVT-001", "name": "Other", "venue": "Hall", "category": "other", "starts_at": "2030-01-01T00:00:00Z", "price": 1, "seats_available": 2}, headers=headers)
    assert duplicate.status_code == 409
    token = user(client, "guest@example.com", role="user")
    for count in (0, -1, 1.5):
        assert client.post("/api/events/1/book", json={"tickets": count}, headers=token).status_code == 422
    assert client.post("/api/events/1/book", json={"tickets": 6}, headers=token).status_code == 400
    assert client.get("/api/events").json()[0]["seats_available"] == 5


def test_booking_price_snapshot_cancel_restore_and_ownership(client):
    admin = user(client)
    event(client, admin)
    alice = user(client, "alice@example.com", role="user")
    bob = user(client, "bob@example.com", role="user")
    booking = client.post("/api/events/1/book", json={"tickets": 2}, headers=alice).json()
    assert booking["total_price"] == 91.0
    assert client.get("/api/events").json()[0]["seats_available"] == 3
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=bob).status_code == 403
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=alice).status_code == 200
    assert client.get("/api/events").json()[0]["seats_available"] == 5
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=alice).status_code == 400


def test_search_by_name_and_category(client):
    headers = user(client)
    created = event(client, headers)
    assert len(client.get("/api/events/search?q=jazz").json()) == 1
    assert len(client.get("/api/events/search?q=Blue%20Note").json()) == 1
    assert len(client.get("/api/events/search?category=theatre").json()) == 0
    assert len(client.get("/api/events/search?min_price=50").json()) == 0
    assert len(client.get(f"/api/events/search?date_from={created['starts_at']}").json()) == 1


def test_admin_can_update_event_and_add_seats(client):
    headers = user(client)
    created = event(client, headers)
    updated = {"code": created["code"], "name": "Midnight Jazz Quartet", "venue": created["venue"], "category": created["category"], "starts_at": created["starts_at"], "price": created["price"], "seats_available": created["seats_available"], "description": created["description"], "image_url": ""}
    response = client.put(f"/api/events/{created['id']}", json=updated, headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Midnight Jazz Quartet"
    seats = client.post(f"/api/events/{created['id']}/add-seats", json={"seats": 12}, headers=headers)
    assert seats.status_code == 200
    assert seats.json()["seats_available"] == 17


def test_event_with_booking_history_cannot_be_deleted(client):
    admin = user(client)
    created = event(client, admin)
    attendee = user(client, "delete-test@example.com", role="user")
    booked = client.post(f"/api/events/{created['id']}/book", json={"tickets": 1}, headers=attendee)
    assert booked.status_code == 201
    blocked = client.delete(f"/api/events/{created['id']}", headers=admin)
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "Events with booking history cannot be deleted"
    fresh = event(client, admin, code="EVT-TO-DELETE", name="Unbooked Event")
    assert client.delete(f"/api/events/{fresh['id']}", headers=admin).status_code == 204


def test_past_event_cannot_be_booked(client):
    admin = user(client)
    past = event(client, admin, code="EVT-PAST", name="Yesterday's Show", starts_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
    attendee = user(client, "attendee@example.com", role="user")
    response = client.post(f"/api/events/{past['id']}/book", json={"tickets": 1}, headers=attendee)
    assert response.status_code == 400
    assert client.get("/api/events").json() == []
