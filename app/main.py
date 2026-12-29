import hmac
import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import agent, db, repair, rules, travel_data

ROOT = Path(__file__).parent.parent
load_dotenv(ROOT / ".env")


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(title="Kooltrip", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def check_access(x_access_code: str = Header(default="")):
    """Online, judges need the code. Locally, no code is set and access is open."""
    expected = os.getenv("ACCESS_CODE", "")
    if expected and not hmac.compare_digest(unquote(x_access_code).encode(), expected.encode()):
        raise HTTPException(401, "access_code")


class TripRequest(BaseModel):
    traveller_id: str = Field(max_length=40)
    request: str = Field(min_length=10, max_length=1000)


class PlanRequest(BaseModel):
    lang: Literal["en", "fr"] = "en"
    reply: str | None = Field(default=None, max_length=500)


class Approval(BaseModel):
    plan_id: str = Field(max_length=10)


class RepairRequest(BaseModel):
    lang: Literal["en", "fr"] = "en"


def check_daily_limit() -> None:
    if db.planning_runs_today() >= int(os.getenv("DAILY_PLAN_LIMIT", "40")):
        raise HTTPException(429, "daily_limit")


def stream_agent(trip_id: str, events, finish) -> StreamingResponse:
    """Send each step as it happens and always save how the work ended."""
    def stream():
        outcome = None
        try:
            for event in events:
                if event["type"] == "step":
                    db.log_step(trip_id, event["code"], event["data"])
                else:
                    outcome = event
                    finish(trip_id, outcome)
                yield json.dumps(event, ensure_ascii=False) + "\n"
        finally:
            if outcome is None:
                finish(trip_id, None)

    return StreamingResponse(stream(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


def new_reference() -> str:
    return f"SIM-{secrets.token_hex(3).upper()}"


def find_trip(trip_id: str) -> dict:
    trip = db.get_trip(trip_id)
    if trip is None:
        raise HTTPException(404, "trip_not_found")
    return trip


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("GEMINI_API_KEY"))}


@app.get("/api/demo", dependencies=[Depends(check_access)])
def demo():
    """What the first screen needs: who travels, which meetings, what is simulated."""
    traveller = travel_data.get_traveller("amina")
    return {
        "simulated": True,
        "traveller": {k: traveller[k] for k in ("id", "name", "role", "company")},
        "meetings": travel_data.get_meetings("amina"),
        "calendar_notes": travel_data.load("places")["calendar_notes"],
    }


@app.post("/api/trips", status_code=201, dependencies=[Depends(check_access)])
def create_trip(body: TripRequest):
    if travel_data.get_traveller(body.traveller_id) is None:
        raise HTTPException(404, "unknown_traveller")
    return db.create_trip(body.traveller_id, body.request.strip())


@app.get("/api/trips/{trip_id}", dependencies=[Depends(check_access)])
def read_trip(trip_id: str):
    return find_trip(trip_id)


@app.delete("/api/trips/{trip_id}", status_code=204, dependencies=[Depends(check_access)])
def delete_trip(trip_id: str):
    if not db.delete_trip(trip_id):
        raise HTTPException(404, "trip_not_found")


@app.post("/api/trips/{trip_id}/plan", dependencies=[Depends(check_access)])
def plan_trip(trip_id: str, body: PlanRequest):
    """Stream the agent's work, one JSON object per line."""
    find_trip(trip_id)
    check_daily_limit()
    if not db.start_planning(trip_id, (body.reply or "").strip() or None):
        raise HTTPException(409, "not_plannable")
    db.count_planning_run()
    trip = find_trip(trip_id)
    traveller = travel_data.get_traveller(trip["traveller_id"])

    return stream_agent(trip_id, agent.plan_trip(traveller, trip["request"], body.lang), db.finish_planning)


@app.post("/api/trips/{trip_id}/approve", dependencies=[Depends(check_access)])
def approve(trip_id: str, body: Approval):
    """Bookings are made here, and only after a person clicks Approve."""
    trip = find_trip(trip_id)
    plan = next((p for p in trip["plans"] or [] if p["id"] == body.plan_id), None)
    if trip["status"] != "plans_ready" or plan is None:
        raise HTTPException(409, "nothing_to_approve")
    traveller = travel_data.get_traveller(trip["traveller_id"])
    checked = rules.evaluate_plan(traveller, trip["brief"], plan["outbound"]["id"], plan["return"]["id"], plan["hotel"]["id"])
    if checked["problems"] or checked["total_xaf"] != plan["total_xaf"]:
        raise HTTPException(409, "plan_changed")
    bookings = [{"type": kind, "item": plan[kind]["id"], "reference": new_reference()}
                for kind in ("outbound", "return", "hotel")]
    if not db.approve_plan(trip_id, plan["id"], bookings):
        raise HTTPException(409, "nothing_to_approve")
    return find_trip(trip_id)


@app.post("/api/trips/{trip_id}/disrupt", dependencies=[Depends(check_access)])
def disrupt(trip_id: str):
    """Demo button: delay a flight of the booked trip and show what it breaks."""
    trip = find_trip(trip_id)
    if trip["status"] != "booked":
        raise HTTPException(409, "not_booked")
    plan = repair.chosen_plan(trip)
    disruption = repair.find_disruption(plan["outbound"]["id"])
    if disruption is None:
        raise HTTPException(409, "no_disruption")
    traveller = travel_data.get_traveller(trip["traveller_id"])
    if not db.report_delay(trip_id, repair.describe_delay(traveller, plan, trip["brief"], disruption)):
        raise HTTPException(409, "not_booked")
    return find_trip(trip_id)


@app.post("/api/trips/{trip_id}/repair", dependencies=[Depends(check_access)])
def repair_trip(trip_id: str, body: RepairRequest):
    """Stream the agent's repair work, one JSON object per line. Nothing is changed yet."""
    find_trip(trip_id)
    check_daily_limit()
    if not db.start_repair(trip_id):
        raise HTTPException(409, "not_repairable")
    db.count_planning_run()
    trip = find_trip(trip_id)
    traveller = travel_data.get_traveller(trip["traveller_id"])
    return stream_agent(trip_id, agent.repair_trip(traveller, trip, body.lang), db.finish_repair)


@app.post("/api/trips/{trip_id}/approve-repair", dependencies=[Depends(check_access)])
def approve_repair(trip_id: str):
    """Bookings change and messages leave (simulated) only here, after a person approves."""
    trip = find_trip(trip_id)
    proposal = trip["repair"]
    if trip["status"] != "repair_ready" or proposal is None:
        raise HTTPException(409, "nothing_to_approve")
    traveller = travel_data.get_traveller(trip["traveller_id"])
    checked = repair.evaluate(traveller, trip, proposal["outbound"]["id"], proposal["changes"])
    if checked["problems"] or checked["total_xaf"] != proposal["total_xaf"]:
        raise HTTPException(409, "plan_changed")
    changed = {"outbound"} | ({"hotel"} if checked["hotel_changed"] else set())
    bookings = [{"type": b["type"], "item": proposal[b["type"]]["id"],
                 "reference": new_reference() if b["type"] in changed else b["reference"]} for b in trip["bookings"]]
    if not db.approve_repair(trip_id, bookings, len(proposal["messages"])):
        raise HTTPException(409, "nothing_to_approve")
    return find_trip(trip_id)


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="static")
