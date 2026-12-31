import os
from pathlib import Path

os.environ["SECRET_KEY"] = "test-only-key-" + "x" * 32
os.environ["DATABASE_URL"] = "sqlite:///./test.db"  # never touch the real database

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)
URL = "/api/v1/transactions"
ROW = {
    "booking_reference": "T1", "booking_date": "2026-12-01", "customer_name": "A",
    "destination": "Goa", "booking_amount": "100.00", "supplier_cost": "70.00",
    "agent_commission": "5.00", "payment_status": "PAID", "booking_status": "CONFIRMED",
}


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    user = {"username": "tester", "password": "Test@12345"}
    client.post("/api/v1/auth/register", json=user)
    token = client.post("/api/v1/auth/login", data=user).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"


def test_create_get_update_filter():
    res = client.post(URL, json=ROW)
    assert res.status_code == 201
    tid = res.json()["transaction_id"]
    assert client.get(f"{URL}/{tid}").status_code == 200
    res = client.put(f"{URL}/{tid}", json={**ROW, "destination": "Delhi"})
    assert res.json()["destination"] == "Delhi"
    assert len(client.get(URL, params={"destination": "delhi"}).json()) == 1


def test_errors():
    client.post(URL, json=ROW)
    assert client.post(URL, json=ROW).status_code == 409
    assert client.post(URL, json={**ROW, "booking_amount": -1}).status_code == 422
    assert client.get(f"{URL}/nope").status_code == 404


def test_import():
    data = Path("sample.csv").read_bytes()
    res = client.post(f"{URL}/import", files={"file": ("sample.csv", data, "text/csv")})
    assert res.json()["imported"] == 3
    assert res.json()["failed"] == 2


def test_login_required():
    del client.headers["Authorization"]
    assert client.get(URL).status_code == 401
    bad = {"username": "tester", "password": "wrong-pass"}
    assert client.post("/api/v1/auth/login", data=bad).status_code == 401

def test_csv_too_large():
    big = b"x" * (5 * 1024 * 1024 + 1)
    res = client.post(f"{URL}/import", files={"file": ("big.csv", big)})
    assert res.status_code == 413


def test_weak_password_rejected():
    weak = {"username": "weakuser", "password": "12345678"}
    assert client.post("/api/v1/auth/register", json=weak).status_code == 422
