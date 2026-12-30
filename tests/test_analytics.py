# test_api is imported first: it points the app at test.db and logs in
from test_api import ROW, URL, clean_db, client  # noqa: F401

BASE = "/api/v1/analytics"


def add(ref, **changes):
    res = client.post(URL, json={**ROW, "booking_reference": ref, **changes})
    assert res.status_code == 201


def test_dashboard_skips_cancelled_and_refunded():
    add("A1")
    add("A2", destination="goa", payment_status="PENDING")
    add("A3", booking_status="CANCELLED")
    add("A4", payment_status="REFUNDED")
    data = client.get(f"{BASE}/dashboard").json()
    assert data["total_bookings"] == 4
    assert data["cancelled_bookings"] == 1
    assert data["total_revenue"] == 200
    assert data["gross_profit"] == 50
    assert data["refunded_amount"] == 100
    assert data["average_booking_value"] == 100


def test_empty_database():
    data = client.get(f"{BASE}/dashboard").json()
    assert data["average_booking_value"] == 0
    assert data["top_destination"] is None


def test_reports_and_date_filter():
    add("B1", agent_name="Priya")
    add("B2", booking_date="2026-11-10", destination="Dubai", booking_amount="500")
    months = client.get(f"{BASE}/monthly").json()
    assert [m["month"] for m in months] == ["2026-11", "2026-12"]
    top = client.get(f"{BASE}/destinations").json()["top_by_revenue"]
    assert top[0]["destination"] == "Dubai"
    agents = client.get(f"{BASE}/agents", params={"date_from": "2026-12-01"}).json()
    assert [a["agent_name"] for a in agents] == ["Priya"]


def test_bad_date_range():
    params = {"date_from": "2026-12-31", "date_to": "2026-01-01"}
    assert client.get(f"{BASE}/dashboard", params=params).status_code == 400
