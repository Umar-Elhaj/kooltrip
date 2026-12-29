from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import travel_data as td


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KOOLTRIP_DB", str(tmp_path / "test.db"))
    from app.main import app
    with TestClient(app) as c:
        yield c


def ready_at(arrival, district):
    places = td.load("places")
    return arrival + timedelta(minutes=places["arrival_buffer_minutes"] + places["transfer_minutes"]["DXB"][district])


def arrival(itinerary_id):
    leg = td.get_itinerary(itinerary_id)["legs"][-1]
    return td.local_time(leg["arr"], leg["to"])


def test_trip_is_saved_then_fully_deleted(client):
    trip = client.post("/api/trips", json={"traveller_id": "amina", "request": "Three meetings in Dubai"}).json()
    assert client.get(f"/api/trips/{trip['id']}").json()["events"][0]["kind"] == "request_received"
    assert client.delete(f"/api/trips/{trip['id']}").status_code == 204
    assert client.get(f"/api/trips/{trip['id']}").status_code == 404
    from app import db
    with db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0


def test_bad_requests_are_refused(client):
    assert client.post("/api/trips", json={"traveller_id": "amina", "request": "hi"}).status_code == 422
    assert client.post("/api/trips", json={"traveller_id": "nobody", "request": "Three meetings in Dubai"}).status_code == 404


def test_secrets_and_private_files_are_not_served(client):
    for path in ("/.env", "/../.env", "/%2e%2e/.env", "/app/main.py", "/kooltrip.db"):
        assert client.get(path).status_code == 404
    assert "passport" not in client.get("/api/demo").text


def test_page_is_served(client):
    assert "Kooltrip" in client.get("/").text


def test_flight_times_are_realistic():
    for leg_id, leg in td.load("flights")["legs"].items():
        duration = td.local_time(leg["arr"], leg["to"]) - td.local_time(leg["dep"], leg["from"])
        assert timedelta(hours=3) < duration < timedelta(hours=9), leg_id


def test_connections_are_possible():
    minimum = timedelta(minutes=td.load("places")["min_connection_minutes"])
    for item in td.load("flights")["itineraries"]:
        legs = td.get_itinerary(item["id"])["legs"]
        for first, second in zip(legs, legs[1:]):
            assert first["to"] == second["from"]
            assert td.local_time(second["dep"], second["from"]) - td.local_time(first["arr"], first["to"]) >= minimum, item["id"]


def test_demo_story_holds():
    """Delay breaks the plan; Paris is fastest but needs a visa; Addis saves meeting 2."""
    m1, m2, _ = td.get_meetings("amina")
    m1_start, m2_start = (td.local_time(m["start"], "DXB") for m in (m1, m2))
    assert ready_at(arrival("out-add"), m1["district"]) < m1_start

    first, second = td.get_itinerary("out-add")["legs"]
    delay = timedelta(minutes=td.load("flights")["disruptions"][0]["delay_minutes"])
    late = td.local_time(first["arr"], first["to"]) + delay
    assert late > td.local_time(second["dep"], second["from"])

    assert arrival("out-cdg-late") < arrival("out-add-next") < arrival("out-ist-late")
    assert td.get_entry_rule("CM", "FR")["transit_visa_required"]
    assert "FR" not in [v["country"] for v in td.get_traveller("amina")["visas"]]
    assert not td.get_entry_rule("CM", "ET")["transit_visa_required"]

    next_leg = td.get_itinerary("out-add-next")["legs"][1]
    assert td.local_time(next_leg["dep"], "ADD") - late >= timedelta(minutes=60)
    assert ready_at(arrival("out-add-next"), m2["district"]) < m2_start
    assert ready_at(arrival("out-add-next"), m1["district"]) > m1_start
    assert m1["alternative_starts"]


def test_basic_trip_fits_the_budget():
    hotel = td.load("hotels")[1]
    total = 412000 + 398000 + 3 * td.to_xaf(hotel["price_per_night"], hotel["currency"])
    assert total < 2_000_000
