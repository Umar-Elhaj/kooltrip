import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import agent, db, gemini, rules
from app import travel_data as td

AMINA, PAUL = td.get_traveller("amina"), td.get_traveller("paul")
BRIEF = {"city": "Dubai", "airport": "DXB", "start": "2027-02-10", "end": "2027-02-13", "budget_xaf": 2_000_000}
GOOD = {"outbound_id": "out-add", "return_id": "back-add", "hotel_id": "h2", "title": "Via Addis", "reason": "Balanced"}
SET_BRIEF = ("set_trip_brief", {"city": "Dubai", "start_date": "2027-02-10", "end_date": "2027-02-13",
                                "budget_amount": 2_000_000, "budget_currency": "XAF"})


def codes(plan):
    return {p["code"] for p in plan["problems"]}


def evaluate(out="out-add", back="back-add", hotel="h2", traveller=AMINA, **brief):
    return rules.evaluate_plan(traveller, {**BRIEF, **brief}, out, back, hotel)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KOOLTRIP_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("ACCESS_CODE", raising=False)
    monkeypatch.delenv("DAILY_PLAN_LIMIT", raising=False)
    from app.main import app
    with TestClient(app) as c:
        yield c


def script(monkeypatch, *turns):
    """Replace Gemini with prepared tool calls."""
    remaining = list(turns)

    def fake(system, contents, tools):
        turn = remaining.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return {"role": "model", "parts": [{"functionCall": {"name": n, "args": a}} for n, a in turn]}
    monkeypatch.setattr(gemini, "generate", fake)


def new_trip(client):
    return client.post("/api/trips", json={"traveller_id": "amina", "request": "Three meetings in Dubai"}).json()["id"]


def run(client, trip_id, **body):
    response = client.post(f"/api/trips/{trip_id}/plan", json=body)
    return [json.loads(line) for line in response.text.splitlines()]


def test_good_plan_and_exact_cost():
    plan = evaluate()
    assert plan["problems"] == []
    assert plan["nights"] == 3
    assert plan["total_xaf"] == 412000 + 398000 + 620 * 3 * 155
    assert {"code": "short_rest"} in plan["warnings"]


def test_transit_visa_blocks_paris():
    assert "transit_visa_missing" in codes(evaluate(out="out-cdg"))


def test_late_arrival_is_rejected():
    assert codes(evaluate(out="out-add-next")) == {"misses_meeting"}


def test_over_budget_is_flagged():
    assert evaluate(budget_xaf=900_000)["warnings"][-1] == {"code": "over_budget", "amount_xaf": 412000 + 398000 + 288300 - 900_000}


def test_passport_and_entry_visa():
    assert {"passport_expires_too_soon", "entry_visa_missing"} <= codes(evaluate(traveller=PAUL))


def test_unknown_country_is_never_allowed():
    assert rules.entry_problems(AMINA, "XX", "transit", date(2027, 2, 10))[0]["code"] == "unknown_rules"


def test_wrong_route_is_rejected():
    assert codes(evaluate(out="back-add", back="out-add")) == {"wrong_route"}


def test_ai_cannot_show_an_invalid_plan(client, monkeypatch):
    bad = {**GOOD, "outbound_id": "out-cdg"}
    script(monkeypatch, [SET_BRIEF], [("propose_plans", {"plans": [bad]})], [("propose_plans", {"plans": [GOOD]})])
    events = run(client, new_trip(client))
    assert [p["outbound"]["id"] for p in events[-1]["plans"]] == ["out-add"]


def test_nothing_is_booked_before_approval_and_only_once(client, monkeypatch):
    script(monkeypatch, [SET_BRIEF], [("propose_plans", {"plans": [GOOD]})])
    trip_id = new_trip(client)
    approve = lambda plan="p1": client.post(f"/api/trips/{trip_id}/approve", json={"plan_id": plan})
    assert approve().status_code == 409
    run(client, trip_id)
    trip = client.get(f"/api/trips/{trip_id}").json()
    assert trip["status"] == "plans_ready" and trip["bookings"] is None
    assert approve("p9").status_code == 409
    booked = approve().json()
    assert booked["status"] == "booked" and len(booked["bookings"]) == 3
    assert approve().status_code == 409
    assert client.post(f"/api/trips/{trip_id}/plan", json={}).status_code == 409


def test_ai_has_no_booking_tool():
    assert not any("book" in t["name"] or "approve" in t["name"] for t in agent.TOOLS)


def test_question_then_answer(client, monkeypatch):
    script(monkeypatch, [("ask_user", {"question": "Which dates?"})], [SET_BRIEF], [("propose_plans", {"plans": [GOOD]})])
    trip_id = new_trip(client)
    assert run(client, trip_id)[-1] == {"type": "question", "question": "Which dates?"}
    assert run(client, trip_id, reply="10 to 13 February")[-1]["type"] == "plans"
    assert "Answer: 10 to 13 February" in client.get(f"/api/trips/{trip_id}").json()["request"]


def test_ai_failure_keeps_the_request(client, monkeypatch):
    script(monkeypatch, gemini.AIUnavailable("ai_down"), [SET_BRIEF], [("propose_plans", {"plans": [GOOD]})])
    trip_id = new_trip(client)
    assert run(client, trip_id) == [{"type": "error", "code": "ai_down"}]
    assert client.get(f"/api/trips/{trip_id}").json()["status"] == "received"
    assert run(client, trip_id)[-1]["type"] == "plans"


def test_bad_tool_calls_do_not_crash():
    planner = agent.Planner(AMINA)
    assert "error" in planner.call("search_flights", {})[0]
    assert "error" in planner.call("call", {"name": "x"})[0]
    assert "error" in planner.call("set_trip_brief", {"city": "Dubai", "start_date": "soon", "end_date": "later"})[0]
    assert "error" in planner.call("set_trip_brief", {"city": "London", "start_date": "2027-02-10", "end_date": "2027-02-13"})[0]
    assert "error" in planner.call("check_plan", {"wrong": 1})[0]


def test_endless_ai_is_stopped(monkeypatch):
    script(monkeypatch, *[[("get_meetings", {})]] * agent.MAX_ROUNDS)
    assert list(agent.plan_trip(AMINA, "Go", "en"))[-1] == {"type": "error", "code": "no_plan"}


def test_access_code_and_daily_limit(client, monkeypatch):
    monkeypatch.setenv("ACCESS_CODE", "été-2027")
    assert client.get("/api/demo").status_code == 401
    assert client.get("/api/demo", headers={"X-Access-Code": "%C3%A9t%C3%A9-2027"}).status_code == 200
    monkeypatch.delenv("ACCESS_CODE")
    monkeypatch.setenv("DAILY_PLAN_LIMIT", "1")
    script(monkeypatch, gemini.AIUnavailable("ai_down"))
    trip_id = new_trip(client)
    run(client, trip_id)
    client.delete(f"/api/trips/{trip_id}")
    assert client.post(f"/api/trips/{new_trip(client)}/plan", json={}).status_code == 429


def test_old_database_is_upgraded_without_losing_trips(tmp_path, monkeypatch):
    monkeypatch.setenv("KOOLTRIP_DB", str(tmp_path / "old.db"))
    with db.connect() as conn:
        conn.executescript("""CREATE TABLE trips (id TEXT PRIMARY KEY, traveller_id TEXT, request TEXT, status TEXT, created_at TEXT);
            CREATE TABLE events (id INTEGER PRIMARY KEY, trip_id TEXT, kind TEXT, message TEXT, created_at TEXT);
            INSERT INTO trips VALUES ('t1', 'amina', 'Old request', 'received', 'now');""")
    db.init()
    assert db.get_trip("t1")["request"] == "Old request"
