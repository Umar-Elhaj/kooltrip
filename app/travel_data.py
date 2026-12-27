"""Simulated travel data. Every screen and tool reads it through this module,
so real travel services can replace the JSON files later."""
import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

DATA_DIR = Path(__file__).parent / "data"


@lru_cache
def load(name: str):
    return json.loads((DATA_DIR / f"{name}.json").read_text(encoding="utf-8"))


def local_time(value: str, airport: str) -> datetime:
    """Times are stored as local time at the airport; this makes them comparable."""
    zone = load("places")["airports"][airport]["tz"]
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo(zone))


def get_traveller(traveller_id: str) -> dict | None:
    return next((t for t in load("travellers") if t["id"] == traveller_id), None)


def get_meetings(traveller_id: str) -> list[dict]:
    found = [m for m in load("meetings") if m["traveller_id"] == traveller_id]
    return sorted(found, key=lambda m: m["start"])


def get_entry_rule(nationality: str, country: str) -> dict | None:
    rules = load("entry_rules")["rules"]
    return next((r for r in rules if r["nationality"] == nationality and r["country"] == country), None)


def get_itinerary(itinerary_id: str) -> dict | None:
    flights = load("flights")
    found = next((i for i in flights["itineraries"] if i["id"] == itinerary_id), None)
    if found is None:
        return None
    return {**found, "legs": [{"id": leg, **flights["legs"][leg]} for leg in found["legs"]]}


def to_xaf(amount: float, currency: str) -> int:
    return round(amount * load("places")["xaf_per_unit"][currency])
