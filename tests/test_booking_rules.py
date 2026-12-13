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
    event(client, headers)
    assert len(client.get("/api/events/search?q=jazz").json()) == 1
    assert len(client.get("/api/events/search?category=theatre").json()) == 0
