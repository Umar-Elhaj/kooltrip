"""The delay must be repairable whichever valid plan the user approved."""
import pytest

from app import gemini, repair, rules
from app import travel_data as td
from tests.test_agent import AMINA, BRIEF, GOOD, SET_BRIEF, client, new_trip, run, script  # noqa: F401

HOTEL_NOTE = {"to": "hotel", "subject": "New arrival", "body": "The flight of Amina Nkeng is delayed. Please change the booking."}
MOVE_NOTE = {"to": "m1", "subject": "New time", "body": "The flight is delayed. Could Amina Nkeng meet you at a new time?"}
MOVE = {"meeting_id": "m1", "action": "move", "new_start": "2027-02-12T11:15"}
BEST = {"out-add": "out-add-next", "out-ist": "out-ist-next"}


def proposal(route, **extra):
    return ("propose_repair", {"outbound_id": route, "meeting_changes": [MOVE], "title": "New route", "reason": "Saves the meetings",
                               "messages": [MOVE_NOTE, HOTEL_NOTE], **extra})


def delayed_trip(outbound, back="back-add", hotel="h2"):
    plan = {**rules.evaluate_plan(AMINA, BRIEF, outbound, back, hotel), "id": "p1"}
    delay = repair.describe_delay(AMINA, plan, BRIEF, repair.find_disruption(outbound))
    return {"plans": [plan], "chosen_plan": "p1", "brief": BRIEF, "disruption": delay}


def booked(client, monkeypatch, outbound="out-add"):
    script(monkeypatch, [SET_BRIEF], [("propose_plans", {"plans": [{**GOOD, "outbound_id": outbound}]})])
    trip_id = new_trip(client)
    run(client, trip_id)
    client.post(f"/api/trips/{trip_id}/approve", json={"plan_id": "p1"})
    return trip_id


def do_repair(client, trip_id):
    return client.post(f"/api/trips/{trip_id}/repair", json={}).text


def test_every_plan_that_can_be_approved_can_be_repaired():
    flights = [i["id"] for i in td.load("flights")["itineraries"] if not i.get("repair_only")]
    tested = 0
    for out in [f for f in flights if f.startswith("out")]:
        for back in [f for f in flights if f.startswith("back")]:
            for hotel in ("h1", "h2", "h3"):
                if rules.evaluate_plan(AMINA, BRIEF, out, back, hotel)["problems"]:
                    continue
                trip = delayed_trip(out, back, hotel)
                valid = []
                for route in repair.find_routes(trip["plans"][0], trip["disruption"]):
                    options = repair.meeting_options(AMINA, trip, route["id"])
                    changes = {m: o[0] for m, o in options.items() if o}
                    if not repair.evaluate(AMINA, trip, route["id"], changes)["problems"]:
                        valid.append(route["id"])
                assert valid == [BEST[out]], (out, back, hotel)
                tested += 1
    assert tested == 12


@pytest.mark.parametrize("outbound, missed, at_risk", [("out-add", True, ["m1"]), ("out-ist", False, ["m1", "m2"])])
def test_delay_finds_affected_items(outbound, missed, at_risk):
    delay = delayed_trip(outbound)["disruption"]
    assert delay["connection_missed"] is missed and delay["at_risk"] == at_risk


@pytest.mark.parametrize("outbound", BEST)
def test_fastest_route_is_refused_for_the_visa(outbound):
    trip = delayed_trip(outbound)
    valid_arrival = td.get_itinerary(BEST[outbound])["legs"][-1]["arr"]
    paris = next(r for r in repair.find_routes(trip["plans"][0], trip["disruption"]) if "cdg" in r["id"])
    assert paris["legs"][-1]["arr"] < valid_arrival
    assert "transit_visa_missing" in {p["code"] for p in repair.evaluate(AMINA, trip, paris["id"])["problems"]}


def test_repair_cost_and_hotel_dates():
    trip = delayed_trip("out-add")
    fixed = repair.evaluate(AMINA, trip, "out-add-next", {"m1": {"action": "move", "start": "2027-02-12T11:15"}})
    assert fixed["problems"] == [] and fixed["rebooking_xaf"] == 0
    assert fixed["nights"] == 2 and fixed["difference_xaf"] == -620 * 155
    assert repair.evaluate(AMINA, trip, "out-ist-late")["rebooking_xaf"] == 510000


def test_overlapping_meetings_are_refused():
    checked = rules.evaluate_plan(AMINA, BRIEF, "out-add", "back-add", "h2", changes={"m1": {"action": "move", "start": "2027-02-12T09:45"}})
    assert "meetings_overlap" in {p["code"] for p in checked["problems"]}


@pytest.mark.parametrize("outbound", BEST)
def test_full_repair_changes_nothing_before_approval(client, monkeypatch, outbound):
    trip_id = booked(client, monkeypatch, outbound)
    url = f"/api/trips/{trip_id}"
    assert client.post(f"{url}/approve-repair").status_code == 409
    assert client.post(f"{url}/disrupt").json()["status"] == "disrupted"
    assert client.post(f"{url}/disrupt").status_code == 409
    before = client.get(url).json()["bookings"]
    script(monkeypatch, [proposal(BEST[outbound])])
    do_repair(client, trip_id)
    waiting = client.get(url).json()
    notes = {m["to"]: m["body"] for m in waiting["repair"]["messages"]}
    assert "Friday 12 February 2027 at 11:15, Dubai time" in notes["m1"]
    assert "check-in Thursday 11 February 2027, check-out Saturday 13 February 2027" in notes["hotel"]
    assert waiting["status"] == "repair_ready" and waiting["bookings"] == before
    assert not any(e["kind"] == "messages_sent" for e in waiting["events"])
    done = client.post(f"{url}/approve-repair").json()
    old, new = ({b["type"]: b["reference"] for b in x} for x in (before, done["bookings"]))
    assert done["status"] == "repaired" and new["return"] == old["return"]
    assert new["outbound"] != old["outbound"] and new["hotel"] != old["hotel"]
    assert any(e["kind"] == "messages_sent" for e in done["events"])
    assert client.post(f"{url}/approve-repair").status_code == 409


@pytest.mark.parametrize("bad", [
    proposal("out-cdg-late"), proposal("out-ist-late"), proposal("out-add"), proposal("back-add"),
    proposal("out-add-next", meeting_changes=[]),
    proposal("out-add-next", meeting_changes=[{**MOVE, "new_start": "2027-02-12T15:00"}]),
    proposal("out-add-next", meeting_changes=[MOVE, {"meeting_id": "m3", "action": "online"}]),
    proposal("out-add-next", messages=[MOVE_NOTE]),
    proposal("out-add-next", messages=[{**MOVE_NOTE, "body": "Could Amina Nkeng meet you on 12 February at 14:00?"}, HOTEL_NOTE]),
    proposal("out-add-next", messages=[{**MOVE_NOTE, "body": "No visa. Could Amina Nkeng meet you later?"}, HOTEL_NOTE]),
])
def test_ai_mistakes_never_reach_the_screen(client, monkeypatch, bad):
    trip_id = booked(client, monkeypatch)
    client.post(f"/api/trips/{trip_id}/disrupt")
    script(monkeypatch, [bad], gemini.AIUnavailable("ai_down"))
    do_repair(client, trip_id)
    trip = client.get(f"/api/trips/{trip_id}").json()
    assert trip["status"] == "disrupted" and trip["repair"] is None


def test_repair_can_be_retried_after_an_ai_failure(client, monkeypatch):
    trip_id = booked(client, monkeypatch)
    assert client.post(f"/api/trips/{trip_id}/repair", json={}).status_code == 409
    client.post(f"/api/trips/{trip_id}/disrupt")
    script(monkeypatch, gemini.AIUnavailable("ai_limit"), [proposal("out-add-next")])
    assert "ai_limit" in do_repair(client, trip_id)
    assert '"repair"' in do_repair(client, trip_id)
